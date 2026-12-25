"""Descriptions that several routes share in the OpenAPI document.

They change nothing at run time. Each names an answer that the route already gives.
"""

from typing import Any

from pydantic import BaseModel
from starlette.responses import JSONResponse, Response

from folio_api.errors import ErrorResponse, error_body


class JSONLDResponse(JSONResponse):
    media_type = "application/ld+json"


class MarkdownResponse(Response):
    media_type = "text/markdown"


class XMLResponse(Response):
    media_type = "application/xml"


def json_error(description: str, **examples: dict) -> dict[str, Any]:
    values = list(examples.values())
    content: dict[str, Any] = (
        {"example": values[0]}
        if len(values) == 1
        else {"examples": {name: {"value": value} for name, value in examples.items()}}
    )
    # Written out, because a ``model`` would take the media type of the route's own
    # answer, such as XML.
    content["schema"] = ErrorResponse.model_json_schema()
    return {"description": description, "content": {"application/json": content}}


def answer(model: type[BaseModel], description: str) -> dict[int | str, dict[str, Any]]:
    """Describe the 200 answer of a route that builds its JSON by hand."""
    return {200: {"model": model, "description": description}}


def _not_found(description: str, example: dict) -> dict[int | str, dict[str, Any]]:
    return {404: json_error(description, entity=example)}


ENTITY_NOT_FOUND = _not_found(
    "No class or property has this identifier", error_body("Entity not found.", "message")
)
GRAPH_ENTITY_NOT_FOUND = _not_found(
    "No class or property has this identifier",
    error_body("Entity not found: RNoSuchEntry", "error"),
)
SUBJECT_NOT_FOUND = _not_found(
    "No class has the subject's identifier",
    error_body("Subject not found: RNoSuchEntry", "error"),
)


def rate_limited(limit: str) -> dict[int | str, dict[str, Any]]:
    """Describe the 429 answer of routes with this limit, such as `60 per 1 minute`."""
    return {
        429: json_error(
            "Too many requests from this address. `/info/health` is exempt.",
            limit={
                "detail": f"Rate limit exceeded: {limit}. Retry in 12s.",
                "limit": limit,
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
        unknown["entity"] = error_body(
            f"{entity} not found for identifier: RNoSuchEntry", "error"
        )
        description += f", or it has no {entity.lower()} with this identifier"
    return {
        404: json_error(description, **unknown),
        503: json_error(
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
