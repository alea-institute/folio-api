"""Precomputed label haystacks for the substring scans in the search routes.

``/search/prefix`` and ``/taxonomy/tree/search`` scan classes (and
``/search/prefix`` also scans properties) for a case-insensitive substring
match in their label, alternative labels and preferred label. Done naively that is
~60k ``str.lower()`` calls per request on the event loop (~20 ms locally,
~100 ms on the production t4g). This module lowers each label once per
ontology instance and joins the fields, so a request costs one to three
``in`` checks per entity.

Matching is exactly the routes' original predicate, evaluated per field::

    query in field or query.lower() in field.lower() or query.title() in field

Fields are joined with ``\\x00`` (and lowered *before* joining, so
context-sensitive lowering such as Greek final sigma is unchanged). A query
containing ``\\x00`` could match across field boundaries, so those fall back
to the per-field check.
"""

from __future__ import annotations

import math
import operator
import threading
import unicodedata
import weakref
from dataclasses import dataclass
from typing import Generic, Iterable, Optional, TypeVar

from folio import FOLIO, OWLObjectProperty

from folio_api.rendering import strip_folio_prefix

T = TypeVar("T")
_SEP = "\x00"


def _fields(entity) -> list[str]:
    fields = []
    if entity.label:
        fields.append(entity.label)
    for alt in entity.alternative_labels or ():
        if alt:
            fields.append(alt)
    if entity.preferred_label:
        fields.append(entity.preferred_label)
    # A few labels hold decomposed accents (NFD). Queries arrive composed (NFC).
    fields += [
        composed
        for field in fields
        if (composed := unicodedata.normalize("NFC", field)) != field
    ]
    return fields


def field_matches(entity, query: str, query_lower: str, query_title: str) -> bool:
    """The routes' original per-field predicate (reference implementation)."""
    for field in _fields(entity):
        if query in field or query_lower in field.lower() or query_title in field:
            return True
    return False


def _lowered(names: Iterable[Optional[str]]) -> list[str]:
    return [unicodedata.normalize("NFC", name).lower() for name in names if name]


def _ranked_names(prop: OWLObjectProperty) -> list[list[str]]:
    """Lowercase names: its own, the alternative ones, then both with ``folio:``.

    The pages leave that prefix out. It counts last, or "fo" would find ``folio:or``
    before a name that a reader sees start with "fo".
    """
    own, others = [prop.label], [*prop.alternative_labels, prop.preferred_label]
    shown = [[strip_folio_prefix(n) for n in names if n] for names in (own, others)]
    return [_lowered(names) for names in (*shown, own, others)]


@dataclass(frozen=True)
class _Entry(Generic[T]):
    entity: T
    raw: str
    lowered: str


class _Haystacks(Generic[T]):
    def __init__(self, entities: Iterable[T], *, skip_empty: bool = False):
        self.entries = []
        for entity in entities:
            fields = _fields(entity)
            if skip_empty and not fields:
                continue
            self.entries.append(
                _Entry(
                    entity,
                    _SEP.join(fields),
                    _SEP.join(field.lower() for field in fields),
                )
            )

    def matches(
        self, query: str, exclude: Optional[set] = None, *, limit: Optional[int] = None
    ) -> list[T]:
        """Entities whose label fields contain ``query`` (route semantics), in index order.

        With ``exclude`` (the routes' ``seen_iris``), IRIs already in it are
        skipped and each IRI is returned at most once, as the inline loops
        did by adding to ``seen_iris`` as they went. ``exclude`` itself is not
        modified. A supplied ``limit`` counts only accepted results.
        """
        query_lower = query.lower()
        seen = None if exclude is None else set(exclude)
        query_title = query.title()
        if _SEP in query or _SEP in query_lower or _SEP in query_title:
            hits = (
                e.entity
                for e in self.entries
                if field_matches(e.entity, query, query_lower, query_title)
            )
        else:
            # A title-cased query identical to the raw one is the same check.
            check_title = query_title != query
            hits = (
                e.entity
                for e in self.entries
                if query_lower in e.lowered
                or query in e.raw
                or (check_title and query_title in e.raw)
            )
        return _collect_matches(hits, seen, limit)


def _collect_matches(
    entities: Iterable[T], seen: Optional[set], limit: Optional[int]
) -> list[T]:
    if seen is None and limit is None:
        return list(entities)
    if limit == 0:
        return []
    out = []
    for entity in entities:
        if seen is not None:
            if entity.iri in seen:
                continue
            seen.add(entity.iri)
        out.append(entity)
        if len(out) == limit:
            break
    return out


class LabelIndex:
    """Per-FOLIO-instance haystacks for classes with usable labels and properties."""

    def __init__(self, folio: FOLIO):
        self._counts, self._marks = self._describe(folio)
        self.classes = _Haystacks(folio.classes, skip_empty=True)
        self.properties = _Haystacks(folio.object_properties)
        self._property_names = [
            (prop, _ranked_names(prop)) for prop in folio.object_properties
        ]

    def properties_by_name(self, query: str) -> list[OWLObjectProperty]:
        """Properties with a name that starts with ``query``, as FOLIO ranks classes.

        A property's own name counts before its alternative names, and a shorter name
        before a longer one. The ontology's order decides the rest.

        A text such as "fo" also fits the prefix ``folio:`` that the pages leave out.
        For it, the names in which a reader sees the text come before those that have
        it in the prefix only.
        """
        text = query.lower()
        fits_the_prefix = "folio".startswith(text)
        ranked = []
        for prop, groups in self._property_names:
            starts = [
                (rank, len(name))
                for rank, names in enumerate(groups)
                for name in names
                if name.startswith(text)
            ]
            best = min(starts, default=None)
            if fits_the_prefix and (best is None or best[0] > 1):
                if any(text in name for names in groups[:2] for name in names):
                    best = (1, math.inf)
            if best:
                ranked.append((*best, prop))
        ranked.sort(key=operator.itemgetter(0, 1))
        return [prop for _, _, prop in ranked]

    @staticmethod
    def _describe(folio: FOLIO) -> tuple[list[int], list]:
        """Lengths of both lists, and the lists with the entities at their ends.

        ``FOLIO.refresh()`` refills the same list, often to the same length, but
        always with new objects.
        """
        lists = (folio.classes, folio.object_properties)
        marks = [mark for items in lists for mark in (items, *items[:1], *items[-1:])]
        return [len(items) for items in lists], marks

    def is_current(self, folio: FOLIO) -> bool:
        counts, marks = self._describe(folio)
        return counts == self._counts and all(map(operator.is_, marks, self._marks))


_indexes: "weakref.WeakKeyDictionary[FOLIO, LabelIndex]" = weakref.WeakKeyDictionary()
_lock = threading.Lock()


def get_label_index(folio: FOLIO) -> LabelIndex:
    """Return the (lazily built, cached) index for this ontology instance.

    Rebuilt if the instance's class/property lists were replaced, resized, or
    refilled in place (e.g. ``FOLIO.refresh()``).
    """
    index = _indexes.get(folio)
    if index is not None and index.is_current(folio):
        return index
    with _lock:
        index = _indexes.get(folio)
        if index is None or not index.is_current(folio):
            index = LabelIndex(folio)
            _indexes[folio] = index
        return index
