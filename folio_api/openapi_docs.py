"""Descriptions that several routes share in the OpenAPI document.

They change nothing at run time. Each names an answer that the route already gives.
"""

from typing import Any

from starlette.responses import JSONResponse, Response


class JSONLDResponse(JSONResponse):
    media_type = "application/ld+json"


class MarkdownResponse(Response):
    media_type = "text/markdown"


class XMLResponse(Response):
    media_type = "application/xml"


def _json_answer(description: str, **examples: dict) -> dict[str, Any]:
    values = list(examples.values())
    content = (
        {"example": values[0]}
        if len(values) == 1
        else {"examples": {name: {"value": value} for name, value in examples.items()}}
    )
    return {"description": description, "content": {"application/json": content}}


def _not_found(description: str, example: dict) -> dict[int | str, dict[str, Any]]:
    return {404: _json_answer(description, entity=example)}


ENTITY_NOT_FOUND = _not_found(
    "No class or property has this identifier", {"message": "Entity not found."}
)
GRAPH_ENTITY_NOT_FOUND = _not_found(
    "No class or property has this identifier",
    {"error": "Entity not found: RNoSuchEntry"},
)
SUBJECT_NOT_FOUND = _not_found(
    "No class has the subject's identifier",
    {"error": "Subject not found: RNoSuchEntry"},
)

RATE_LIMITED: dict[int | str, dict[str, Any]] = {
    429: _json_answer(
        "Too many requests from this address. `/info/health` is exempt.",
        limit={
            "detail": "Rate limit exceeded: 60 per 1 minute. Retry in 12s.",
            "limit": "60 per 1 minute",
            "retry_after": 12,
        },
    )
}

EXPLORER_REDIRECT: dict[str, Any] = {
    "description": "Redirect to the ontology explorer at `/explore/tree`"
}


def tree_responses(entity: str | None = None) -> dict[int | str, dict[str, Any]]:
    """Answers of a tree route; ``entity`` names what its path identifies."""
    unknown = {"ontology": {"detail": "Unknown ontology"}}
    description = "The ontology is unknown"
    if entity:
        unknown["entity"] = {
            "error": f"{entity} not found for identifier: RNoSuchEntry"
        }
        description += f", or it has no {entity.lower()} with this identifier"
    return {
        404: _json_answer(description, **unknown),
        503: _json_answer(
            "The Catholic Semantic Canon is still loading, or it is not available",
            loading={"detail": "Canon loading"},
        ),
    }


ONTOLOGY_PARAMETER: dict[str, Any] = {
    "parameters": [
        {
            "name": "ontology",
            "in": "query",
            "required": False,
            "description": "Ontology to read: FOLIO, or the Catholic Semantic Canon",
            "schema": {
                "type": "string",
                "enum": ["folio", "canon"],
                "default": "folio",
            },
        }
    ]
}
