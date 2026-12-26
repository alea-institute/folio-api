"""
Connection routes for the FOLIO API — find semantic triples between concepts.
"""

# packages
from typing import Annotated

from fastapi import APIRouter, Query, Request, status
from folio import FOLIO
from folio_api.errors import not_found
from folio_api.models.answers import TripleList
from folio_api.openapi_docs import SUBJECT_NOT_FOUND, answer
from starlette.responses import JSONResponse

# project
from folio_api.rendering import strip_folio_prefix

# API router
router = APIRouter(tags=["ontology"])


def _stored_label(folio: FOLIO, name: str) -> str:
    """Return the label behind a displayed property name, or the name unchanged.

    Pages and search results show ``folio:observed`` as ``observed``.
    """
    for prop in folio.object_properties:
        if prop.label != name and strip_folio_prefix(prop.label) == name:
            return prop.label
    return name


@router.get(
    "/connections",
    tags=["ontology"],
    response_model=None,
    summary="Find Semantic Connections",
    description="Find subject-property-object triples between FOLIO concepts",
    status_code=status.HTTP_200_OK,
    responses={**answer(TripleList, "Matching triples"), **SUBJECT_NOT_FOUND},
)
async def find_connections(
    request: Request,
    subject: Annotated[
        str,
        Query(
            description="Class identifier or IRI",
            json_schema_extra={"example": "R8CdMpOM0RmyrgCCvbpiLS0"},
        ),
    ],
    property: Annotated[
        str | None,
        Query(description="Property name or IRI. The `folio:` prefix is optional."),
    ] = None,
    object: Annotated[str | None, Query(description="Class identifier or IRI")] = None,
) -> JSONResponse:
    """Find semantic connections (triples) for a given subject concept.

    Args:
        subject: IRI of the subject concept.
        property: Optional property name or IRI to filter by. A name works with
            or without its `folio:` prefix.
        object: Optional object concept IRI to filter by.

    Returns:
        JSON array of triples [{subject: {iri, label}, property: {iri, label}, object: {iri, label}}].
    """
    folio: FOLIO = request.app.state.folio

    # Resolve subject
    entity = folio[subject]
    if entity is None:
        # Try with prefix
        if not subject.startswith("http"):
            entity = folio[f"https://folio.openlegalstandard.org/{subject}"]
    if entity is None:
        return not_found(f"Subject not found: {subject}", "error")

    connections = folio.find_connections(
        subject_class=entity.iri,
        property_name=None if property is None else _stored_label(folio, property),
        object_class=object,
    )

    result = []
    for subj, prop, obj in connections:
        result.append(
            {
                "subject": {"iri": subj.iri, "label": subj.label},
                "property": {"iri": prop.iri, "label": prop.label},
                "object": {"iri": obj.iri, "label": obj.label},
            }
        )
    return JSONResponse(content=result)
