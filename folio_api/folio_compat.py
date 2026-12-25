"""folio-python integration helpers: compatibility fixes and startup warm-up.

folio-api now pins folio-python 0.4.1, which includes
alea-institute/folio-python@1b4fb34 ("bound query result caches"), so the
patch below is a no-op (tests/test_folio_compat.py asserts that). It is kept
as a guard while folio-python is installed from a GitHub archive pin that may
be swapped for another build; remove it once a bounded release is the floor
on PyPI.
"""

import ctypes
import logging
import time
from collections.abc import Callable
from functools import lru_cache
from typing import Iterable

from folio import FOLIO, OWLClass
from folio.kaos_search import tokenize_words

LOGGER = logging.getLogger("folio_api")

# Same bound folio-python adopted upstream (DEFAULT_SEARCH_CACHE_SIZE).
SEARCH_CACHE_SIZE = 128

# Any real word works; it only has to reach the index build.
_WARMUP_QUERY = "contract"

# Results returned, and hits ranked to choose them
_RESULTS = 10
_RANKED_HITS = 100


def _label_rank(label: str, query_words: list[str]) -> int:
    """How closely a class's own label matches, as ``FOLIO.search_by_label`` ranks ties."""
    words = tokenize_words(label)
    if words == query_words:
        return 0
    if query_words and words[: len(query_words)] == query_words:
        return 1
    if query_words and set(query_words) <= set(words):
        return 2
    return 3


def ranked_results(search: Callable[..., list], query: str) -> list:
    """Run a FOLIO label or definition search with a fixed order for equal scores.

    The BM25 index returns equal scores in random order and cuts the list there,
    so the same query returned different classes each time. Rank more hits than
    needed, and break ties by how well the class's own label matches, then by label
    and IRI. Many classes can share an alternative label, such as "Divorce", so
    ordering by label alone would put the class named "Divorce" after "Abandonment".
    """
    limit = _RANKED_HITS
    hits = search(query, limit=limit)
    # Widen the list while the tie that decides the last result runs past its end.
    while len(hits) == limit and hits[-1][1] == hits[_RESULTS - 1][1]:
        limit *= 10
        hits = search(query, limit=limit)
    query_words = tokenize_words(query)

    def order(hit):
        owl_class, score = hit
        label = owl_class.label or ""
        return -score, _label_rank(label, query_words), label, owl_class.iri

    return sorted(hits, key=order)[:_RESULTS]


def bound_folio_search_cache(maxsize: int = SEARCH_CACHE_SIZE) -> bool:
    """Bound FOLIO._basic_search's result cache if it is unbounded.

    folio-python <= 0.4.0 wraps the static method in functools.cache, keyed
    on the query plus a freshly built tuple of ~20k labels or definitions.
    Every distinct query therefore pinned ~600 KiB for the life of the
    process. Re-wrap the same underlying function in an LRU cache; a no-op
    on releases that already bound it. Returns True if it patched.
    """
    wrapper = FOLIO.__dict__["_basic_search"].__func__
    if wrapper.cache_info().maxsize is not None:
        return False
    FOLIO._basic_search = staticmethod(lru_cache(maxsize=maxsize)(wrapper.__wrapped__))
    return True


def release_source_document(folio: FOLIO) -> None:
    """Free the parsed OWL file, which FOLIO keeps but never reads after loading.

    The document takes about 90 MB, more than a quarter of the loaded ontology. The C
    library holds on to freed memory, so ask it to return the pages where it can.
    """
    folio.tree = None
    try:
        ctypes.CDLL(None).malloc_trim(0)
    except (AttributeError, OSError, TypeError):
        pass  # not glibc: the allocator reuses the memory instead


def unique_classes(classes: Iterable[OWLClass]) -> list[OWLClass]:
    """Drop repeated classes, keeping the first occurrence and the order.

    FOLIO's branch getters (``get_areas_of_law`` and friends) walk the tree by
    parent, so past the first level they return a class once per parent path.
    """
    return list({owl_class.iri: owl_class for owl_class in classes}.values())


def warm_search_indices(folio: FOLIO, logger: logging.Logger | None = None) -> float:
    """Run one throwaway label and one definition search before serving traffic.

    With folio-python's optional ``kaos`` extra installed, ``search_by_label``
    and ``search_by_definition`` build their BM25 indices lazily on first use
    (~1 s, holding the GIL). Doing that here, during app startup, keeps the
    build off the first user request and off the event loop while it serves.
    On the RapidFuzz path this is just one cheap cached search of each kind.
    Never raises: a failed warm-up only means the first real search pays the
    build cost. Returns the elapsed seconds.
    """
    log = logger or LOGGER
    start = time.perf_counter()
    try:
        folio.search_by_label(_WARMUP_QUERY)
        folio.search_by_definition(_WARMUP_QUERY)
    except Exception:  # pylint: disable=broad-except
        log.warning("FOLIO search index warm-up failed", exc_info=True)
    elapsed = time.perf_counter() - start
    log.info("FOLIO search indices warmed in %.2fs", elapsed)
    return elapsed


def classes_by_definition(folio, query: str) -> list:
    """Up to ten classes whose definitions fit the query best, best first.

    A single letter, such as the "a" in "leases a house", says nothing about
    meaning, yet it would match every definition that holds it.
    """
    words = [word for word in tokenize_words(query) if not (len(word) == 1 and word.isascii())]
    if not words:
        return []
    return [owl_class for owl_class, _ in ranked_results(folio.search_by_definition, " ".join(words))]
