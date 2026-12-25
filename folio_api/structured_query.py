"""``FOLIO.query`` for ``/search/query``, with batched fuzzy text matching.

``FOLIO.query(match_mode="fuzzy")`` calls RapidFuzz once per text field from
Python: ~94k calls for an ``any_text`` filter that finds fewer than ``limit``
classes, all on the event loop. RapidFuzz can score a whole list in one call,
so this module lowers and scores the fields of a block of classes at a time.

The match rule is the library's own: ``partial_ratio`` of the lowercased
strings, at least 70 (tests/test_structured_query.py compares the two).
"""

import unicodedata
from collections.abc import Callable, Iterable, Iterator
from itertools import batched, islice

from folio import FOLIO, OWLClass
from rapidfuzz import fuzz, process

# FOLIO.query's threshold for a fuzzy match
MIN_SCORE = 70

# Classes scored per block. Most queries fill their limit in the first one.
BLOCK_SIZE = 512

Fields = Callable[[OWLClass], Iterable[str | None]]

# Text searched by each filter, keyed by its query parameter
TEXT_FIELDS: dict[str, Fields] = {
    "label": lambda cls: (cls.label,),
    "definition": lambda cls: (cls.definition,),
    "alt_label": lambda cls: cls.alternative_labels,
    "example": lambda cls: cls.examples,
    "any_text": lambda cls: (
        cls.label,
        cls.definition,
        *cls.alternative_labels,
        *cls.examples,
        *cls.notes,
        cls.comment,
        cls.description,
    ),
}


def _matching(classes: list[OWLClass], fields: Fields, pattern: str) -> list[OWLClass]:
    texts = []
    owners = []
    for position, owl_class in enumerate(classes):
        for text in fields(owl_class):
            if text is not None:
                texts.append(text.lower())
                owners.append(position)
    hits = process.extract(
        pattern.lower(),
        texts,
        scorer=fuzz.partial_ratio,
        score_cutoff=MIN_SCORE,
        limit=None,
    )
    return [classes[position] for position in sorted({owners[i] for _, _, i in hits})]


def fuzzy_matches(
    classes: Iterable[OWLClass], patterns: dict[str, str]
) -> Iterator[OWLClass]:
    """Yield, in order, the classes that match every pattern in ``patterns``."""
    for block in batched(classes, BLOCK_SIZE):
        matches = list(block)
        for name, pattern in patterns.items():
            matches = _matching(matches, TEXT_FIELDS[name], pattern)
        yield from matches


def query_classes(
    folio: FOLIO,
    *,
    branch: str | None,
    parent_iri: str | None,
    country: str | None,
    has_children: bool | None,
    deprecated: bool,
    match_mode: str,
    limit: int,
    **text: str | None,
) -> list[OWLClass]:
    """``FOLIO.query``, batched when a fuzzy filter scans the whole ontology.

    ``text`` holds the filters named in ``TEXT_FIELDS``.
    """
    patterns = {name: value for name, value in text.items() if value is not None}
    whole_ontology = branch is None and parent_iri is None and country is None
    if match_mode == "fuzzy" and patterns and whole_ontology:
        candidates = (
            owl_class
            for owl_class in folio.classes
            if (deprecated or not owl_class.deprecated)
            and has_children in (None, bool(owl_class.parent_class_of))
        )
        return list(islice(fuzzy_matches(candidates, patterns), limit))

    def query(filters: dict[str, str | None]) -> list[OWLClass]:
        return folio.query(
            **filters,
            branch=branch,
            parent_iri=parent_iri,
            has_children=has_children,
            deprecated=deprecated,
            country=country,
            match_mode=match_mode,
            limit=limit,
        )

    results = query(text)
    if match_mode in ("exact", "substring"):
        # Queries arrive composed (NFC), but a few texts hold decomposed accents (NFD).
        decomposed = {
            name: unicodedata.normalize("NFD", value)
            for name, value in patterns.items()
        }
        if decomposed != patterns:
            found = {
                owl_class.iri: owl_class for owl_class in results + query(decomposed)
            }
            in_order = sorted(found, key=folio.iri_to_index.__getitem__)
            return [found[iri] for iri in in_order[:limit]]
    return results
