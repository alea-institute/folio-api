"""
Search routes.
"""

# imports
import re
from collections.abc import AsyncIterator
from typing import Annotated, List, Literal

# packages
from fastapi import APIRouter, Depends, Query, Request, HTTPException, status
from fastapi.exceptions import RequestValidationError
from folio import FOLIO, OWLClass
from pydantic import BaseModel, Field

# project
from folio_api.folio_compat import ranked_results, unique_classes
from folio_api.label_index import get_label_index
from folio_api.openapi_docs import json_error
from folio_api.models import OWLClassList, OWLSearchResults, OWLObjectPropertyList
from folio_api.parameters import BranchDepth, SearchText
from folio_api.structured_query import query_classes

# API router
router = APIRouter(prefix="/search", tags=["search"])

# set min and max query length defaults
MIN_QUERY_LENGTH = 2
MAX_QUERY_LENGTH = 1024

# default depth
DEFAULT_MAX_DEPTH = 3

LLM_UNAVAILABLE_DETAIL = (
    "AI-powered search is not configured on this server. "
    "Use /search/label or /search/prefix instead."
)

LLM_FAILED_DETAIL = (
    "The AI search provider did not answer. Try again later, "
    "or use /search/label or /search/prefix instead."
)


def query_length_check(query: str) -> bool:
    """
    Check if the query string is at least 2 characters long.

    Args:
        query (str): Query string

    Returns:
        bool: True if the query string is at least 2 characters long
    """
    return MIN_QUERY_LENGTH <= len(query) <= MAX_QUERY_LENGTH


async def require_llm(request: Request, query: SearchText) -> AsyncIterator[None]:
    """
    Answer 503 when a semantic search has no LLM provider, or its provider fails.

    Queries outside the length limits still reach the route, which answers them
    with an empty list and never calls the LLM.
    """
    if query_length_check(query) and request.app.state.folio.llm is None:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail=LLM_UNAVAILABLE_DETAIL,
        )
    try:
        yield
    except RuntimeError as exc:
        # FOLIO logs the provider's error and raises only this type for it.
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail=LLM_FAILED_DETAIL,
        ) from exc


# semantic search routes that cannot answer without an LLM
llm_router = APIRouter(
    dependencies=[Depends(require_llm)],
    responses={
        status.HTTP_503_SERVICE_UNAVAILABLE: json_error(
            "No LLM provider is configured, or the provider failed",
            unavailable={"detail": LLM_UNAVAILABLE_DETAIL},
        )
    },
)


@router.get(
    "/prefix",
    tags=["search"],
    response_model=OWLClassList,
    summary="Search by Label Prefix or Substring",
    description="Find every class and property whose label starts with or contains the text, "
    "best matches first. An empty answer means that nothing matches.",
    status_code=status.HTTP_200_OK,
    responses={
        status.HTTP_200_OK: {
            "description": "Successfully retrieved matching classes",
            "content": {
                "application/json": {
                    "example": {
                        "classes": [
                            {
                                "iri": "https://folio.openlegalstandard.org/RBPQXNYlLOe2ILlrQXwUo0M",
                                "label": "Contract Formation",
                                "definition": "Contract Formation is the event when a contract is formed and fully executed, meeting all legal requirements necessary for it to be binding and enforceable. This includes the elements of offer, acceptance, consideration, mutual assent, and legality of purpose.",
                            }
                        ]
                    }
                }
            },
        },
        status.HTTP_400_BAD_REQUEST: json_error(
            "Query too short or too long",
            short={"detail": "Query must be at least 2 characters long"},
        ),
    },
)
async def search_prefix(
    request: Request,
    query: Annotated[str, Query(description="Text to find, 2 to 1,024 characters")],
    limit: int | None = Query(
        None,
        ge=1,
        description=(
            "Optional cap on the number of classes and, separately, of properties "
            "returned (ranked order is kept). Omit for every match."
        ),
    ),
) -> OWLClassList:
    """
    Search for FOLIO ontology classes whose labels start with or contain the provided search string.

    This endpoint performs a prefix-based and substring search on class labels, returning all classes
    whose labels either begin with or contain the provided query string. The search is case-insensitive.

    This is useful for:
    - Autocomplete suggestions in user interfaces
    - Finding classes with similar naming conventions
    - Exploring related concepts in the ontology

    Example queries:
    - `Contract` would match "Contract Formation", "Contract Law", "Contractor", etc.
    - `Agr` would match "Agreement", "Agricultural Land", etc.
    - `law` would match "Law", "Lawyer", but also "Criminal Law", "Contract Law", etc.

    Requirements:
    - Query must be at least 2 characters long (limited to 1024 characters)
    - An HTTP 400 error is returned if query length requirements are not met
    - A successful response with an empty array is returned if no matches are found
    - `limit` (optional) keeps only the first `limit` classes and the first `limit`
      properties; autocomplete clients should set it (a two-letter query such as
      `co` otherwise matches ~5.6k classes, a ~6 MB response)

    Example response:
    ```json
    {
      "classes": [
        {
          "iri": "https://folio.openlegalstandard.org/RBPQXNYlLOe2ILlrQXwUo0M",
          "label": "Contract Formation",
          "definition": "Contract Formation is the event when a contract is formed and fully executed, meeting all legal requirements necessary for it to be binding and enforceable. This includes the elements of offer, acceptance, consideration, mutual assent, and legality of purpose.",
          ...
        },
        {...}
      ]
    }
    ```
    """
    # check query length
    if len(query) < MIN_QUERY_LENGTH:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Query must be at least {MIN_QUERY_LENGTH} characters long",
        )
    if len(query) > MAX_QUERY_LENGTH:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Query exceeds maximum length of {MAX_QUERY_LENGTH} characters",
        )

    folio: FOLIO = request.app.state.folio

    # First, try to get results with original case
    prefix_results_original = folio.search_by_prefix(query)

    # Then try with lowercase
    query_lower = query.lower()
    prefix_results_lower = (
        [] if query == query_lower else folio.search_by_prefix(query_lower)
    )

    # Then try with uppercase first letter
    query_title = query.title()
    prefix_results_title = (
        [] if query == query_title else folio.search_by_prefix(query_title)
    )


    # Combine prefix results with deduplication
    prefix_results = []
    seen_iris = set()

    # Add results in order of priority but avoid duplicates
    for result_list in [
        prefix_results_original,
        prefix_results_lower,
        prefix_results_title,
    ]:
        for owl_class in result_list:
            if owl_class.iri not in seen_iris:
                seen_iris.add(owl_class.iri)
                prefix_results.append(owl_class)

    # Prefix matches take priority over the indexed substring matches.
    remaining = None
    if limit is not None:
        prefix_results = prefix_results[:limit]
        remaining = limit - len(prefix_results)

    label_index = get_label_index(folio)
    if remaining is None or remaining > 0:
        prefix_results.extend(
            label_index.classes.matches(query, exclude=seen_iris, limit=remaining)
        )
    property_results = label_index.properties_by_name(query)[:limit]
    if limit is None or len(property_results) < limit:
        property_results += label_index.properties.matches(
            query,
            exclude={prop.iri for prop in property_results} or None,
            limit=None if limit is None else limit - len(property_results),
        )

    # Return 200 OK with results (empty array if no matches)
    return OWLClassList(classes=prefix_results, properties=property_results)


@router.get(
    "/label",
    tags=["search"],
    response_model=OWLSearchResults,
    summary="Search by Label Content",
    description="Find the ten classes whose labels and alternative labels resemble the text "
    "most, each with a score from 0 to 100, best first. A result need not contain the "
    "text; for every label that does, use `/search/prefix`.",
)
async def search_label(request: Request, query: SearchText) -> OWLSearchResults:
    """
    Search for the ten FOLIO ontology classes whose labels resemble the query most.

    This endpoint performs a fuzzy search on labels and alternative labels, and returns each
    class with a relevance score. Unlike the prefix search, a result need not contain the query.

    This is useful for:
    - Finding classes when you know part of the label but not the beginning
    - More flexible searching when the exact term is unknown
    - Getting results ranked by relevance

    Example queries:
    - `lease` ranks "Lease" first, then "Lease Abstract" and "Resource Lease"
    - `party` ranks "Pro Se Party" high, along with classes that have a similar alternative label

    Requirements:
    - Query must be at least 2 characters long (limited to 1024 characters)
    - Returns an empty list if no matches are found or query is too short/long

    Example response:
    ```json
    {
      "results": [
        [
          {
            "iri": "https://folio.openlegalstandard.org/RBPQXNYlLOe2ILlrQXwUo0M",
            "label": "Contract Formation",
            "definition": "Contract Formation is the event when a contract is formed and fully executed, meeting all legal requirements necessary for it to be binding and enforceable. This includes the elements of offer, acceptance, consideration, mutual assent, and legality of purpose.",
            ...
          },
          95.0  // Relevance score (0-100)
        ],
        [...]
      ]
    }
    ```

    Note: The results are returned as a list of tuples, each containing an OWLClass object
    and a numeric relevance score between 0 and 100, with higher scores indicating better matches
    (results are returned best first).
    """
    # check query length
    if not query_length_check(query):
        return OWLSearchResults(results=[])

    folio: FOLIO = request.app.state.folio
    return OWLSearchResults(results=ranked_results(folio.search_by_label, query))


@router.get(
    "/definition",
    tags=["search"],
    response_model=OWLSearchResults,
    summary="Search by Definition Content",
    description="Find up to ten classes whose definitions fit the words of the text best, each "
    "with a score from 0 to 100, best first. Send whole words: a part of a word may find "
    "nothing.",
)
async def search_definition(request: Request, query: SearchText) -> OWLSearchResults:
    """
    Search for up to ten FOLIO ontology classes whose definitions fit the query best.

    This endpoint ranks class definitions by the query's words, and returns each class
    with a relevance score. This allows you to find concepts
    based on their meaning rather than just their labels.

    This is useful for:
    - Finding classes based on conceptual meaning
    - Exploring concepts related to specific terms or ideas
    - Research and discovery of related legal concepts

    Example queries:
    - `property` would match classes with definitions mentioning property concepts
    - `obligation` would match classes related to duties, requirements, or obligations

    Requirements:
    - Query must be at least 2 characters long (limited to 1024 characters)
    - Returns an empty list if no matches are found or query is too short/long

    Example response:
    ```json
    {
      "results": [
        [
          {
            "iri": "rTn1gH6J3mLpOqZxS0uW9vY",
            "label": "Real Property",
            "definition": "Land and anything fixed, immovable, or permanently attached to it.",
            ...
          },
          88.0  // Relevance score (0-100)
        ],
        [...]
      ]
    }
    ```

    Note: The results are returned as a list of tuples, each containing an OWLClass object
    and a numeric relevance score between 0 and 100, with higher scores indicating better matches
    (results are returned best first).
    """
    # check query length
    if not query_length_check(query):
        return OWLSearchResults(results=[])

    folio: FOLIO = request.app.state.folio
    return OWLSearchResults(results=ranked_results(folio.search_by_definition, query))


@llm_router.get(
    "/llm/area-of-law",
    tags=["search"],
    response_model=OWLSearchResults,
    summary="AI-Powered Area of Law Search",
    description="Use LLM-based semantic search to find areas of law related to your query",
)
async def search_llm_area_of_law(
    request: Request, query: SearchText, max_depth: BranchDepth = DEFAULT_MAX_DEPTH
) -> OWLSearchResults:
    """
    Search for areas of law in the FOLIO ontology using AI-powered semantic search.

    This endpoint uses a Large Language Model (LLM) to perform semantic search against
    the Areas of Law in the FOLIO ontology. Unlike traditional keyword search, this can
    understand the meaning and intent behind your query, even if it doesn't match the
    exact words used in class labels or definitions.

    This is useful for:
    - Finding relevant legal domains for specific legal questions
    - Exploring which areas of law might apply to a particular scenario
    - Discovering connections between legal concepts and practice areas

    Parameters:
    - query: A natural language description of what you're looking for
    - max_depth: Controls how many levels deep in the taxonomy to search (default: 3)

    Example queries:
    - "I'm having issues with my landlord not fixing things"
    - "My business partner is using company funds for personal expenses"
    - "Can I use copyrighted material in my educational presentations?"

    Requirements:
    - Query must be at least 2 characters long (limited to 1024 characters)
    - Returns an empty list if no matches are found or query is too short/long

    Example response:
    ```json
    {
      "results": [
        [
          {
            "iri": "uY5tR1zX9vB7nM3kL7jH5gF",
            "label": "Landlord-Tenant Law",
            "definition": "Body of law that governs rental properties and agreements.",
            ...
          },
          0.92  // Relevance score
        ],
        [...]
      ]
    }
    ```

    Note: LLM-based search may take slightly longer than traditional keyword search
    but provides more semantically meaningful results.
    """
    # check query length
    if not query_length_check(query):
        return OWLSearchResults(results=[])

    folio: FOLIO = request.app.state.folio
    return OWLSearchResults(
        results=await folio.search_by_llm(
            query=query, search_set=unique_classes(folio.get_areas_of_law(max_depth=max_depth))
        )
    )


@llm_router.get("/llm/asset-types", tags=["search"], response_model=OWLSearchResults)
async def search_asset_types(
    request: Request, query: SearchText, max_depth: BranchDepth = DEFAULT_MAX_DEPTH
) -> OWLSearchResults:
    """
    Get class information using the FOLIO asset types.

    Args:
        request (Request): FastAPI request object
        query (str): Query string
        max_depth (int): Maximum depth

    Returns:
        OWLClassList: Pydantic model with list of classes
    """
    # check query length
    if not query_length_check(query):
        return OWLSearchResults(results=[])

    folio: FOLIO = request.app.state.folio
    return OWLSearchResults(
        results=await folio.search_by_llm(
            query=query, search_set=unique_classes(folio.get_asset_types(max_depth=max_depth))
        )
    )


# communication modalities
@llm_router.get(
    "/llm/communication-modalities", tags=["search"], response_model=OWLSearchResults
)
async def search_communication_modalities(
    request: Request, query: SearchText, max_depth: BranchDepth = DEFAULT_MAX_DEPTH
) -> OWLSearchResults:
    """
    Get class information using the FOLIO communication modalities.

    Args:
        request (Request): FastAPI request object
        query (str): Query string
        max_depth (int): Maximum depth

    Returns:
        OWLClassList: Pydantic model with list of classes
    """
    # check query length
    if not query_length_check(query):
        return OWLSearchResults(results=[])

    folio: FOLIO = request.app.state.folio
    return OWLSearchResults(
        results=await folio.search_by_llm(
            query=query,
            search_set=unique_classes(folio.get_communication_modalities(max_depth=max_depth)),
        )
    )


# get currencies
@llm_router.get("/llm/currencies", tags=["search"], response_model=OWLSearchResults)
async def search_currencies(
    request: Request, query: SearchText, max_depth: BranchDepth = DEFAULT_MAX_DEPTH
) -> OWLSearchResults:
    """
    Get class information using the FOLIO currencies.

    Args:
        request (Request): FastAPI request object
        query (str): Query string
        max_depth (int): Maximum depth

    Returns:
        OWLClassList: Pydantic model with list of classes
    """
    # check query length
    if not query_length_check(query):
        return OWLSearchResults(results=[])

    folio: FOLIO = request.app.state.folio
    return OWLSearchResults(
        results=await folio.search_by_llm(
            query=query, search_set=unique_classes(folio.get_currencies(max_depth=max_depth))
        )
    )


# data formats
@llm_router.get("/llm/data-formats", tags=["search"], response_model=OWLSearchResults)
async def search_data_formats(
    request: Request, query: SearchText, max_depth: BranchDepth = DEFAULT_MAX_DEPTH
) -> OWLSearchResults:
    """
    Get class information using the FOLIO data formats.

    Args:
        request (Request): FastAPI request object
        query (str): Query string
        max_depth (int): Maximum depth

    Returns:
        OWLClassList: Pydantic model with list of classes
    """
    # check query length
    if not query_length_check(query):
        return OWLSearchResults(results=[])

    folio: FOLIO = request.app.state.folio
    return OWLSearchResults(
        results=await folio.search_by_llm(
            query=query, search_set=unique_classes(folio.get_data_formats(max_depth=max_depth))
        )
    )


# document artifacts
@llm_router.get("/llm/document-artifacts", tags=["search"], response_model=OWLSearchResults)
async def search_document_artifacts(
    request: Request, query: SearchText, max_depth: BranchDepth = DEFAULT_MAX_DEPTH
) -> OWLSearchResults:
    """
    Get class information using the FOLIO document artifacts.

    Args:
        request (Request): FastAPI request object
        query (str): Query string
        max_depth (int): Maximum depth

    Returns:
        OWLClassList: Pydantic model with list of classes
    """
    # check query length
    if not query_length_check(query):
        return OWLSearchResults(results=[])

    folio: FOLIO = request.app.state.folio
    return OWLSearchResults(
        results=await folio.search_by_llm(
            query=query, search_set=unique_classes(folio.get_document_artifacts(max_depth=max_depth))
        )
    )


# engagement terms
@llm_router.get("/llm/engagement-terms", tags=["search"], response_model=OWLSearchResults)
async def search_engagement_terms(
    request: Request, query: SearchText, max_depth: BranchDepth = DEFAULT_MAX_DEPTH
) -> OWLSearchResults:
    """
    Get class information using the FOLIO engagement terms.

    Args:
        request (Request): FastAPI request object
        query (str): Query string
        max_depth (int): Maximum depth

    Returns:
        OWLClassList: Pydantic model with list of classes
    """
    # check query length
    if not query_length_check(query):
        return OWLSearchResults(results=[])

    folio: FOLIO = request.app.state.folio
    return OWLSearchResults(
        results=await folio.search_by_llm(
            query=query, search_set=unique_classes(folio.get_engagement_terms(max_depth=max_depth))
        )
    )


# events
@llm_router.get("/llm/events", tags=["search"], response_model=OWLSearchResults)
async def search_events(
    request: Request, query: SearchText, max_depth: BranchDepth = DEFAULT_MAX_DEPTH
) -> OWLSearchResults:
    """
    Get class information using the FOLIO events.

    Args:
        request (Request): FastAPI request object
        query (str): Query string
        max_depth (int): Maximum depth

    Returns:
        OWLClassList: Pydantic model with list of classes
    """
    # check query length
    if not query_length_check(query):
        return OWLSearchResults(results=[])

    folio: FOLIO = request.app.state.folio
    return OWLSearchResults(
        results=await folio.search_by_llm(
            query=query, search_set=unique_classes(folio.get_events(max_depth=max_depth))
        )
    )


# governmental bodies
@llm_router.get(
    "/llm/governmental-bodies", tags=["search"], response_model=OWLSearchResults
)
async def search_governmental_bodies(
    request: Request, query: SearchText, max_depth: BranchDepth = DEFAULT_MAX_DEPTH
) -> OWLSearchResults:
    """
    Get class information using the FOLIO governmental bodies.

    Args:
        request (Request): FastAPI request object
        query (str): Query string
        max_depth (int): Maximum depth

    Returns:
        OWLClassList: Pydantic model with list of classes
    """
    # check query length
    if not query_length_check(query):
        return OWLSearchResults(results=[])

    folio: FOLIO = request.app.state.folio
    return OWLSearchResults(
        results=await folio.search_by_llm(
            query=query, search_set=unique_classes(folio.get_governmental_bodies(max_depth=max_depth))
        )
    )


# industries
@llm_router.get("/llm/industries", tags=["search"], response_model=OWLSearchResults)
async def search_industries(
    request: Request, query: SearchText, max_depth: BranchDepth = DEFAULT_MAX_DEPTH
) -> OWLSearchResults:
    """
    Get class information using the FOLIO industries.

    Args:
        request (Request): FastAPI request object
        query (str): Query string
        max_depth (int): Maximum depth

    Returns:
        OWLClassList: Pydantic model with list of classes
    """
    # check query length
    if not query_length_check(query):
        return OWLSearchResults(results=[])

    folio: FOLIO = request.app.state.folio
    return OWLSearchResults(
        results=await folio.search_by_llm(
            query=query, search_set=unique_classes(folio.get_industries(max_depth=max_depth))
        )
    )


# legal authorities
@llm_router.get("/llm/legal-authorities", tags=["search"], response_model=OWLSearchResults)
async def search_legal_authorities(
    request: Request, query: SearchText, max_depth: BranchDepth = DEFAULT_MAX_DEPTH
) -> OWLSearchResults:
    """
    Get class information using the FOLIO legal authorities.

    Args:
        request (Request): FastAPI request object
        query (str): Query string
        max_depth (int): Maximum depth

    Returns:
        OWLClassList: Pydantic model with list of classes
    """
    # check query length
    if not query_length_check(query):
        return OWLSearchResults(results=[])

    folio: FOLIO = request.app.state.folio
    return OWLSearchResults(
        results=await folio.search_by_llm(
            query=query, search_set=unique_classes(folio.get_legal_authorities(max_depth=max_depth))
        )
    )


# locations
@llm_router.get("/llm/locations", tags=["search"], response_model=OWLSearchResults)
async def search_locations(
    request: Request, query: SearchText, max_depth: BranchDepth = DEFAULT_MAX_DEPTH
) -> OWLSearchResults:
    """
    Get class information using the FOLIO locations.
    """
    # check query length
    if not query_length_check(query):
        return OWLSearchResults(results=[])

    folio: FOLIO = request.app.state.folio
    return OWLSearchResults(
        results=await folio.search_by_llm(
            query=query, search_set=unique_classes(folio.get_locations(max_depth=max_depth))
        )
    )


# matter narratives
@llm_router.get("/llm/matter-narratives", tags=["search"], response_model=OWLSearchResults)
async def search_matter_narratives(
    request: Request, query: SearchText, max_depth: BranchDepth = DEFAULT_MAX_DEPTH
) -> OWLSearchResults:
    """
    Get class information using the FOLIO matter narratives.
    """
    # check query length
    if not query_length_check(query):
        return OWLSearchResults(results=[])

    folio: FOLIO = request.app.state.folio
    return OWLSearchResults(
        results=await folio.search_by_llm(
            query=query, search_set=unique_classes(folio.get_matter_narratives(max_depth=max_depth))
        )
    )


# matter narrative formats
@llm_router.get(
    "/llm/matter-narrative-formats", tags=["search"], response_model=OWLSearchResults
)
async def search_matter_narrative_formats(
    request: Request, query: SearchText, max_depth: BranchDepth = DEFAULT_MAX_DEPTH
) -> OWLSearchResults:
    """
    Get class information using the FOLIO matter narrative formats.
    """
    # check query length
    if not query_length_check(query):
        return OWLSearchResults(results=[])

    folio: FOLIO = request.app.state.folio
    return OWLSearchResults(
        results=await folio.search_by_llm(
            query=query,
            search_set=unique_classes(folio.get_matter_narrative_formats(max_depth=max_depth)),
        )
    )


# objectives
@llm_router.get("/llm/objectives", tags=["search"], response_model=OWLSearchResults)
async def search_objectives(
    request: Request, query: SearchText, max_depth: BranchDepth = DEFAULT_MAX_DEPTH
) -> OWLSearchResults:
    """
    Get class information using the FOLIO objectives.
    """
    # check query length
    if not query_length_check(query):
        return OWLSearchResults(results=[])

    folio: FOLIO = request.app.state.folio
    return OWLSearchResults(
        results=await folio.search_by_llm(
            query=query, search_set=unique_classes(folio.get_objectives(max_depth=max_depth))
        )
    )


@llm_router.get("/llm/player-actors", tags=["search"], response_model=OWLSearchResults)
async def search_player_actors(
    request: Request, query: SearchText, max_depth: BranchDepth = DEFAULT_MAX_DEPTH
) -> OWLSearchResults:
    """
    Get class information using the FOLIO player actors.

    Args:
        request (Request): FastAPI request object
        query (str): Query string
        max_depth (int): Maximum depth

    Returns:
        OWLClassList: Pydantic model with list of classes
    """
    # check query length
    if not query_length_check(query):
        return OWLSearchResults(results=[])

    folio: FOLIO = request.app.state.folio
    return OWLSearchResults(
        results=await folio.search_by_llm(
            query=query, search_set=unique_classes(folio.get_player_actors(max_depth=max_depth))
        )
    )


# standards compatibilities
@llm_router.get(
    "/llm/standards-compatibilities", tags=["search"], response_model=OWLSearchResults
)
async def search_standards_compatibilities(
    request: Request, query: SearchText, max_depth: BranchDepth = DEFAULT_MAX_DEPTH
) -> OWLSearchResults:
    """
    Get class information using the FOLIO standards compatibilities.
    """
    # check query length
    if not query_length_check(query):
        return OWLSearchResults(results=[])

    folio: FOLIO = request.app.state.folio
    return OWLSearchResults(
        results=await folio.search_by_llm(
            query=query,
            search_set=unique_classes(folio.get_standards_compatibilities(max_depth=max_depth)),
        )
    )


# statuses
@llm_router.get("/llm/statuses", tags=["search"], response_model=OWLSearchResults)
async def search_statuses(
    request: Request, query: SearchText, max_depth: BranchDepth = DEFAULT_MAX_DEPTH
) -> OWLSearchResults:
    """
    Get class information using the FOLIO statuses.
    """
    # check query length
    if not query_length_check(query):
        return OWLSearchResults(results=[])

    folio: FOLIO = request.app.state.folio
    return OWLSearchResults(
        results=await folio.search_by_llm(
            query=query, search_set=unique_classes(folio.get_statuses(max_depth=max_depth))
        )
    )


# system identifiers
@llm_router.get("/llm/system-identifiers", tags=["search"], response_model=OWLSearchResults)
async def search_system_identifiers(
    request: Request, query: SearchText, max_depth: BranchDepth = DEFAULT_MAX_DEPTH
) -> OWLSearchResults:
    """
    Get class information using the FOLIO system identifiers.
    """
    # check query length
    if not query_length_check(query):
        return OWLSearchResults(results=[])

    folio: FOLIO = request.app.state.folio
    return OWLSearchResults(
        results=await folio.search_by_llm(
            query=query, search_set=unique_classes(folio.get_system_identifiers(max_depth=max_depth))
        )
    )


router.include_router(llm_router)


# ── Structured Query ──────────────────────────────────────────────────

MatchMode = Literal["substring", "exact", "regex", "fuzzy"]
MATCH_MODE_DESCRIPTION = (
    "How every text filter compares. `substring`, `regex`, and `fuzzy` ignore case. "
    "`exact` compares the whole text, case included."
)
ResultLimit = Annotated[int, Query(ge=1, description="Maximum number of results")]


def check_patterns(match_mode: MatchMode, **patterns: str | None) -> None:
    """
    Answer 422 for a filter that is not a valid regular expression.

    Args:
        match_mode (MatchMode): Requested match mode; only "regex" is checked
        **patterns (str | None): Text filters by query parameter name
    """
    if match_mode != "regex":
        return
    for name, pattern in patterns.items():
        try:
            re.compile(pattern or "", re.IGNORECASE)
        except (re.error, OverflowError, RecursionError) as exc:
            raise RequestValidationError(
                [
                    {
                        "type": "value_error",
                        "loc": ("query", name),
                        "msg": f"Value error, not a valid regular expression: {exc}",
                        "input": pattern,
                    }
                ]
            ) from exc


@router.get(
    "/query",
    tags=["search"],
    response_model=OWLClassList,
    summary="Query Concepts with Structured Filters",
    description="Find the classes that pass every filter, in the ontology's order. "
    "Raise `limit` for more: a list as long as `limit` may leave some out.",
    status_code=status.HTTP_200_OK,
)
async def query_concepts(
    request: Request,
    label: Annotated[
        str | None,
        Query(description="Text in the label"),
    ] = None,
    definition: Annotated[
        str | None,
        Query(description="Text in the definition"),
    ] = None,
    alt_label: Annotated[
        str | None,
        Query(description="Text in an alternative label"),
    ] = None,
    example: Annotated[
        str | None,
        Query(description="Text in an example"),
    ] = None,
    any_text: Annotated[
        str | None,
        Query(description="Text in any label, definition, example, note, comment, or description"),
    ] = None,
    branch: Annotated[
        str | None,
        Query(description="Branch to search, such as `AREA_OF_LAW`, or a name from `/taxonomy/branches`, such as `areas_of_law`"),
    ] = None,
    parent_iri: Annotated[
        str | None,
        Query(description="Class identifier or IRI. Keeps only the classes below it, at any depth."),
    ] = None,
    has_children: Annotated[
        bool | None,
        Query(description="`true` keeps classes that have children. `false` keeps those that have none."),
    ] = None,
    deprecated: Annotated[
        bool,
        Query(description="`true` adds deprecated classes to the results"),
    ] = False,
    country: Annotated[
        str | None,
        Query(description="Text in the country field, which few classes have"),
    ] = None,
    match_mode: Annotated[
        MatchMode, Query(description=MATCH_MODE_DESCRIPTION)
    ] = "substring",
    limit: ResultLimit = 20,
) -> OWLClassList:
    """Query FOLIO classes with composable text and structural filters.

    Text filters (all specified filters must match):
    - label: Match against rdfs:label
    - definition: Match against skos:definition
    - alt_label: Match against skos:altLabel entries
    - example: Match against skos:example entries
    - any_text: Match against all text fields

    Structural filters:
    - branch: Limit to taxonomy branch (e.g., "AREA_OF_LAW", "CURRENCY"), or a name
      that `/taxonomy/branches` lists (e.g., "areas_of_law")
    - parent_iri: Only descendants of this IRI (transitive subClassOf)
    - has_children: true = non-leaf only, false = leaf only
    - deprecated: Include deprecated classes (default false)
    - country: Match against mads:country

    Match modes: "substring" (default), "exact", "regex", "fuzzy"
    """
    check_patterns(
        match_mode,
        label=label,
        definition=definition,
        alt_label=alt_label,
        example=example,
        any_text=any_text,
        country=country,
    )
    folio: FOLIO = request.app.state.folio
    results = query_classes(
        folio,
        label=label,
        definition=definition,
        alt_label=alt_label,
        example=example,
        any_text=any_text,
        branch=branch,
        parent_iri=parent_iri,
        has_children=has_children,
        deprecated=deprecated,
        country=country,
        match_mode=match_mode,
        limit=limit,
    )
    return OWLClassList(classes=results)


@router.get(
    "/query_properties",
    tags=["search"],
    response_model=OWLObjectPropertyList,
    summary="Query Properties with Structured Filters",
    description="Find the object properties that pass every filter, in the ontology's order. "
    "Raise `limit` for more: a list as long as `limit` may leave some out.",
    status_code=status.HTTP_200_OK,
)
async def query_properties(
    request: Request,
    label: Annotated[
        str | None,
        Query(description="Text in the label"),
    ] = None,
    definition: Annotated[
        str | None,
        Query(description="Text in the definition"),
    ] = None,
    domain_iri: Annotated[
        str | None,
        Query(description="Class identifier or IRI in the property's domain"),
    ] = None,
    range_iri: Annotated[
        str | None,
        Query(description="Class identifier or IRI in the property's range"),
    ] = None,
    has_inverse: Annotated[
        bool | None,
        Query(description="`true` keeps properties that have an inverse. `false` keeps those that have none."),
    ] = None,
    match_mode: Annotated[
        MatchMode, Query(description=MATCH_MODE_DESCRIPTION)
    ] = "substring",
    limit: ResultLimit = 20,
) -> OWLObjectPropertyList:
    """Query FOLIO object properties with composable text and structural filters.

    Text filters:
    - label: Match against rdfs:label
    - definition: Match against skos:definition

    Structural filters:
    - domain_iri: Only properties whose domain includes this class
    - range_iri: Only properties whose range includes this class
    - has_inverse: true = only with inverse, false = only without

    Match modes: "substring" (default), "exact", "regex", "fuzzy"
    """
    check_patterns(match_mode, label=label, definition=definition)
    folio: FOLIO = request.app.state.folio
    results = folio.query_properties(
        label=label,
        definition=definition,
        domain_iri=domain_iri,
        range_iri=range_iri,
        has_inverse=has_inverse,
        match_mode=match_mode,
        limit=limit,
    )
    return OWLObjectPropertyList(properties=results)


# ── LLM Query Expansion ───────────────────────────────────────────────

# hard ceiling on the expansion LLM call; on timeout the route returns plain label results
EXPANDED_SEARCH_LLM_TIMEOUT = 8.0


class ExpandedSearchHit(BaseModel):
    """One fused search hit from LLM query-expansion search."""

    owl_class: OWLClass = Field(description="The matching FOLIO class")
    score: float = Field(
        description="Weighted reciprocal-rank-fusion score (higher is better; comparable only within one response)"
    )
    matched_via: List[str] = Field(
        description="The query and/or expansion terms whose searches returned this class, strongest first"
    )


class ExpandedSearchResults(BaseModel):
    """Results of an LLM query-expansion search."""

    query: str = Field(description="The (normalised) query that was searched")
    expansions: List[str] = Field(
        description="LLM-generated synonyms and related legal terms that were also searched"
    )
    expansion_source: Literal["llm", "cache", "none"] = Field(
        description='"llm" (fresh call), "cache" (cached expansions) or "none" (LLM unavailable/failed: plain label search)'
    )
    results: List[ExpandedSearchHit] = Field(description="Fused hits, best first")


@router.get(
    "/llm/expanded",
    tags=["search"],
    response_model=ExpandedSearchResults,
    summary="Natural-Language Search with LLM Query Expansion",
    description="Expand a natural-language query into legal synonyms and terms of art with an LLM, "
    "search FOLIO for each, and merge the results with reciprocal rank fusion",
    status_code=status.HTTP_200_OK,
    responses={
        status.HTTP_200_OK: {
            "description": "Fused results and the expansions used",
            "content": {
                "application/json": {
                    "example": {
                        "query": "my landlord won't fix the heat",
                        "expansions": [
                            "Implied Warranty of Habitability",
                            "Landlord-Tenant Law",
                            "Constructive Eviction",
                        ],
                        "expansion_source": "llm",
                        "results": [
                            {
                                "owl_class": {
                                    "iri": "https://folio.openlegalstandard.org/RBRosNDPt8cNUuRnoPqYufN",
                                    "label": "Breach of Implied Warranty of Habitability",
                                },
                                "score": 0.0328,
                                "matched_via": ["Implied Warranty of Habitability"],
                            }
                        ],
                    }
                }
            },
        },
        status.HTTP_400_BAD_REQUEST: json_error(
            "Query too short or too long",
            length={"detail": "Query must be between 2 and 1024 characters"},
        ),
    },
)
async def search_llm_expanded(
    request: Request,
    query: Annotated[str, Query(description="Text to find, 2 to 1,024 characters")],
    limit: int = Query(10, ge=1, le=50, description="Maximum number of results"),
    include_definitions: bool = Query(
        True, description="Also search class definitions (at half weight)"
    ),
    max_expansions: int = Query(
        8, ge=0, le=10, description="Maximum LLM expansions to search (0 = plain label search)"
    ),
) -> ExpandedSearchResults:
    """
    Search FOLIO with a natural-language or situational query, e.g. a client's
    description of their problem.

    An LLM rewrites the query into 5-10 synonyms, legal terms of art and related
    concepts (for "my landlord won't fix the heat": "Implied Warranty of
    Habitability", "Constructive Eviction", ...). The original query and every
    expansion are searched by label and by definition, and the ranked lists are
    merged by class IRI with score-weighted reciprocal rank fusion. A concept whose
    label closely matches the query itself stays first. Each hit reports
    `matched_via`, the terms that found it.

    Expansions are cached per normalised query, so repeated queries skip the LLM.
    If the LLM is unavailable, slow (>8 s) or returns garbage, the route still
    returns 200 with plain label-search results, `expansions: []` and
    `expansion_source: "none"`.

    Use `/search/label` or `/search/prefix` when you already know the concept name.
    """
    if not query_length_check(query.strip()):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Query must be between {MIN_QUERY_LENGTH} and {MAX_QUERY_LENGTH} characters",
        )

    folio: FOLIO = request.app.state.folio
    if not hasattr(folio, "search_expanded"):
        raise HTTPException(
            status_code=status.HTTP_501_NOT_IMPLEMENTED,
            detail="Expanded search requires folio-python with FOLIO.search_expanded",
        )

    result = await folio.search_expanded(
        query,
        limit=limit,
        include_definitions=include_definitions,
        max_expansions=max_expansions,
        timeout=EXPANDED_SEARCH_LLM_TIMEOUT,
    )
    return ExpandedSearchResults(
        query=result.query,
        expansions=result.expansions,
        expansion_source=result.expansion_source,
        results=[
            ExpandedSearchHit(
                owl_class=hit.owl_class,
                score=round(hit.score, 6),
                matched_via=hit.matched_via,
            )
            for hit in result.hits
        ],
    )
