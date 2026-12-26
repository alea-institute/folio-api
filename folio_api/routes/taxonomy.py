"""
Taxonomy routes for the FOLIO API.
"""

# imports
from pathlib import Path
from typing import Annotated

# packages
from fastapi import APIRouter, Depends, Query, Request, status
from folio import FOLIO, FOLIO_TYPE_IRIS, OWLClass
from starlette.responses import Response, JSONResponse, RedirectResponse
from fastapi.responses import HTMLResponse

# project
from folio_api.folio_compat import classes_by_definition, unique_classes
from folio_api.models import OWLClassList
from folio_api.label_index import get_label_index
from folio_api.rendering import get_node_neighbors, strip_folio_prefix

from folio_api.errors import not_found
from folio_api.models.answers import (
    BranchCounts, ClassNode, TreeLevel, TreePath, TreeSearchResult,
)
from folio_api.openapi_docs import (
    EXPLORER_REDIRECT, ONTOLOGY_PARAMETER, answer, tree_responses,
)
from folio_api.parameters import BranchDepth, EntityPath, NodeId, TreeSearchText
from folio_api.routes.search import query_length_check
from folio_api.ontologies import (
    OWL_THING, ROOT_CLASS_IRI_IDS, OntologyEntry, get_ontology, resolve_class, tree_redirect_url,
)

# API router
router = APIRouter(prefix="/taxonomy", tags=["taxonomy"])


@router.get(
    "/actor_player",
    tags=["taxonomy"],
    response_model=OWLClassList,
    summary="Get Actor Player Classes",
    description="Retrieve all Actor Player classes from the FOLIO ontology with optional traversal depth",
    status_code=status.HTTP_200_OK,
    responses={
        status.HTTP_200_OK: {
            "description": "Successfully retrieved actor player classes",
            "content": {
                "application/json": {
                    "example": {
                        "classes": [
                            {
                                "iri": "https://folio.openlegalstandard.org/R8eT1bTptg5J6ZfnwSUQYpf",
                                "label": "Role in Document",
                                "definition": "A \"Role in Document\" is a specific position or responsibility held by an individual, such as a Filer, Editor, or Author, in relation to a legal document or matter.",
                            },
                            {
                                "iri": "https://folio.openlegalstandard.org/R9x6yqzHQfo3MF4rxIcPupm",
                                "label": "Legal Services Provider",
                                "definition": "A person or entity that is providing legal services to another person or entity",
                            },
                        ]
                    }
                }
            },
        },
    },
)
async def get_actor_player(request: Request, max_depth: BranchDepth = 1) -> OWLClassList:
    """
    Retrieve all classes of type 'Actor Player' from the FOLIO ontology.

    Actor Players in FOLIO represent entities that can participate in legal relationships,
    such as individuals, organizations, or other legal entities that can act within legal contexts.

    This endpoint returns the entire hierarchy of Actor Player classes, allowing you to explore:
    - Types of legal entities
    - Roles that individuals or organizations can play in legal contexts
    - Relationships between different actor types

    Parameters:
    - max_depth: Controls how many levels of subclasses to include (default: 1)
      - Set to 1 for direct subclasses only
      - Set to higher values to retrieve deeper hierarchies
      - Higher values will return more classes but may increase response time

    HTTP Status Codes:
    - 200 OK: Successfully retrieved actor player classes
    - 422 Unprocessable Entity: Validation error (e.g., invalid max_depth parameter)

    Example response:
    ```json
    {
      "classes": [
        {
          "iri": "https://folio.openlegalstandard.org/R8eT1bTptg5J6ZfnwSUQYpf",
          "label": "Role in Document",
          "definition": "A \"Role in Document\" is a specific position or responsibility held by an individual, such as a Filer, Editor, or Author, in relation to a legal document or matter.",
          ...
        },
        {
          "iri": "https://folio.openlegalstandard.org/R9x6yqzHQfo3MF4rxIcPupm",
          "label": "Legal Services Provider",
          "definition": "A person or entity that is providing legal services to another person or entity",
          ...
        },
        ...
      ]
    }
    ```

    Use this endpoint to explore the taxonomy of actors in the legal domain and understand
    the different types of entities that can participate in legal relationships.
    """
    # Parameter validation is handled by FastAPI via the type annotation (int)
    # If max_depth is not an integer, FastAPI will return a 422 Unprocessable Entity error

    folio: FOLIO = request.app.state.folio
    return OWLClassList(classes=unique_classes(folio.get_player_actors(max_depth=max_depth)))


@router.get(
    "/area_of_law",
    tags=["taxonomy"],
    response_model=OWLClassList,
    summary="Get Area of Law Classes",
    description="Retrieve all Area of Law classes from the FOLIO ontology with optional traversal depth",
)
async def get_area_of_law(request: Request, max_depth: BranchDepth = 1) -> OWLClassList:
    """
    Get all classes of type Area of Law.

    Args:
        request (Request): FastAPI request object
        max_depth (int): Maximum depth to traverse the graph

    Returns:
        OWLClassList: Pydantic model with list of OWLClass objects
    """
    folio: FOLIO = request.app.state.folio
    return OWLClassList(classes=unique_classes(folio.get_areas_of_law(max_depth=max_depth)))


@router.get("/asset_type", tags=["taxonomy"], response_model=OWLClassList)
async def get_asset_type(request: Request, max_depth: BranchDepth = 1) -> OWLClassList:
    """
    Get all classes of type Asset Type.

    Args:
        request (Request): FastAPI request object
        max_depth (int): Maximum depth to traverse the graph

    Returns:
        OWLClassList: Pydantic model with list of OWLClass objects
    """
    folio: FOLIO = request.app.state.folio
    return OWLClassList(classes=unique_classes(folio.get_asset_types(max_depth=max_depth)))


@router.get("/communication_modality", tags=["taxonomy"], response_model=OWLClassList)
async def get_communication_modality(
    request: Request, max_depth: BranchDepth = 1
) -> OWLClassList:
    """
    Get all classes of type Communication Modality.

    Args:
        request (Request): FastAPI request object
        max_depth (int): Maximum depth to traverse the graph

    Returns:
        OWLClassList: Pydantic model with list of OWLClass objects
    """
    folio: FOLIO = request.app.state.folio
    return OWLClassList(
        classes=unique_classes(folio.get_communication_modalities(max_depth=max_depth))
    )


@router.get("/currency", tags=["taxonomy"], response_model=OWLClassList)
async def get_currency(request: Request, max_depth: BranchDepth = 1) -> OWLClassList:
    """
    Get all classes of type Currency.

    Args:
        request (Request): FastAPI request object
        max_depth (int): Maximum depth to traverse the graph

    Returns:
        OWLClassList: Pydantic model with list of OWLClass objects
    """
    folio: FOLIO = request.app.state.folio
    return OWLClassList(classes=unique_classes(folio.get_currencies(max_depth=max_depth)))


@router.get("/data_format", tags=["taxonomy"], response_model=OWLClassList)
async def get_data_format(request: Request, max_depth: BranchDepth = 1) -> OWLClassList:
    """
    Get all classes of type Data Format.

    Args:
        request (Request): FastAPI request object
        max_depth (int): Maximum depth to traverse the graph

    Returns:
        OWLClassList: Pydantic model with list of OWLClass objects
    """
    folio: FOLIO = request.app.state.folio
    return OWLClassList(classes=unique_classes(folio.get_data_formats(max_depth=max_depth)))


@router.get("/document_artifact", tags=["taxonomy"], response_model=OWLClassList)
async def get_document_artifact(request: Request, max_depth: BranchDepth = 1) -> OWLClassList:
    """
    Get all classes of type Document Artifact.

    Args:
        request (Request): FastAPI request object
        max_depth (int): Maximum depth to traverse the graph

    Returns:
        OWLClassList: Pydantic model with list of OWLClass objects
    """
    folio: FOLIO = request.app.state.folio
    return OWLClassList(classes=unique_classes(folio.get_document_artifacts(max_depth=max_depth)))


@router.get("/engagement_terms", tags=["taxonomy"], response_model=OWLClassList)
async def get_engagement_terms(request: Request, max_depth: BranchDepth = 1) -> OWLClassList:
    """
    Get all classes of type Engagement Terms.

    Args:
        request (Request): FastAPI request object
        max_depth (int): Maximum depth to traverse the graph

    Returns:
        OWLClassList: Pydantic model with list of OWLClass objects
    """
    folio: FOLIO = request.app.state.folio
    return OWLClassList(classes=unique_classes(folio.get_engagement_terms(max_depth=max_depth)))


@router.get("/event", tags=["taxonomy"], response_model=OWLClassList)
async def get_event(request: Request, max_depth: BranchDepth = 1) -> OWLClassList:
    """
    Get all classes of type Event.

    Args:
        request (Request): FastAPI request object
        max_depth (int): Maximum depth to traverse the graph

    Returns:
        OWLClassList: Pydantic model with list of OWLClass objects
    """
    folio: FOLIO = request.app.state.folio
    return OWLClassList(classes=unique_classes(folio.get_events(max_depth=max_depth)))


@router.get("/forums_venues", tags=["taxonomy"], response_model=OWLClassList)
async def get_forums_venues(request: Request, max_depth: BranchDepth = 1) -> OWLClassList:
    """
    Get all classes of type Forums Venues.

    Args:
        request (Request): FastAPI request object
        max_depth (int): Maximum depth to traverse the graph

    Returns:
        OWLClassList: Pydantic model with list of OWLClass objects
    """
    folio: FOLIO = request.app.state.folio
    return OWLClassList(classes=unique_classes(folio.get_forum_venues(max_depth=max_depth)))


@router.get("/governmental_body", tags=["taxonomy"], response_model=OWLClassList)
async def get_governmental_body(request: Request, max_depth: BranchDepth = 1) -> OWLClassList:
    """
    Get all classes of type Governmental Body.

    Args:
        request (Request): FastAPI request object
        max_depth (int): Maximum depth to traverse the graph

    Returns:
        OWLClassList: Pydantic model with list of OWLClass objects
    """
    folio: FOLIO = request.app.state.folio
    return OWLClassList(classes=unique_classes(folio.get_governmental_bodies(max_depth=max_depth)))


@router.get("/industry", tags=["taxonomy"], response_model=OWLClassList)
async def get_industry(request: Request, max_depth: BranchDepth = 1) -> OWLClassList:
    """
    Get all classes of type Industry.

    Args:
        request (Request): FastAPI request object
        max_depth (int): Maximum depth to traverse the graph

    Returns:
        OWLClassList: Pydantic model with list of OWLClass objects
    """
    folio: FOLIO = request.app.state.folio
    return OWLClassList(classes=unique_classes(folio.get_industries(max_depth=max_depth)))


@router.get("/language", tags=["taxonomy"], response_model=OWLClassList)
async def get_language(request: Request, max_depth: BranchDepth = 1) -> OWLClassList:
    """
    Get all classes of type Language.

    Args:
        request (Request): FastAPI request object
        max_depth (int): Maximum depth to traverse the graph

    Returns:
        OWLClassList: Pydantic model with list of OWLClass objects
    """
    folio: FOLIO = request.app.state.folio
    return OWLClassList(classes=unique_classes(folio.get_languages(max_depth=max_depth)))


@router.get("/legal_authorities", tags=["taxonomy"], response_model=OWLClassList)
async def get_legal_authorities(request: Request, max_depth: BranchDepth = 1) -> OWLClassList:
    """
    Get all classes of type Legal Authorities.

    Args:
        request (Request): FastAPI request object
        max_depth (int): Maximum depth to traverse the graph

    Returns:
        OWLClassList: Pydantic model with list of OWLClass objects
    """
    folio: FOLIO = request.app.state.folio
    return OWLClassList(classes=unique_classes(folio.get_legal_authorities(max_depth=max_depth)))


@router.get("/legal_entity", tags=["taxonomy"], response_model=OWLClassList)
async def get_legal_entity(request: Request, max_depth: BranchDepth = 1) -> OWLClassList:
    """
    Get all classes of type Legal Entity.

    Args:
        request (Request): FastAPI request object
        max_depth (int): Maximum depth to traverse the graph

    Returns:
        OWLClassList: Pydantic model with list of OWLClass objects
    """
    folio: FOLIO = request.app.state.folio
    return OWLClassList(classes=unique_classes(folio.get_legal_entities(max_depth=max_depth)))


@router.get("/location", tags=["taxonomy"], response_model=OWLClassList)
async def get_location(request: Request, max_depth: BranchDepth = 1) -> OWLClassList:
    """
    Get all classes of type Location.

    Args:
        request (Request): FastAPI request object
        max_depth (int): Maximum depth to traverse the graph

    Returns:
        OWLClassList: Pydantic model with list of OWLClass objects
    """
    folio: FOLIO = request.app.state.folio
    return OWLClassList(classes=unique_classes(folio.get_locations(max_depth=max_depth)))


@router.get("/matter_narrative", tags=["taxonomy"], response_model=OWLClassList)
async def get_matter_narrative(request: Request, max_depth: BranchDepth = 1) -> OWLClassList:
    """
    Get all classes of type Matter Narrative.

    Args:
        request (Request): FastAPI request object
        max_depth (int): Maximum depth to traverse the graph

    Returns:
        OWLClassList: Pydantic model with list of OWLClass objects
    """
    folio: FOLIO = request.app.state.folio
    return OWLClassList(classes=unique_classes(folio.get_matter_narratives(max_depth=max_depth)))


@router.get("/matter_narrative_format", tags=["taxonomy"], response_model=OWLClassList)
async def get_matter_narrative_format(
    request: Request, max_depth: BranchDepth = 1
) -> OWLClassList:
    """
    Get all classes of type Matter Narrative Format.

    Args:
        request (Request): FastAPI request object
        max_depth (int): Maximum depth to traverse the graph

    Returns:
        OWLClassList: Pydantic model with list of OWLClass objects
    """
    folio: FOLIO = request.app.state.folio
    return OWLClassList(
        classes=unique_classes(folio.get_matter_narrative_formats(max_depth=max_depth))
    )


@router.get("/objectives", tags=["taxonomy"], response_model=OWLClassList)
async def get_objectives(request: Request, max_depth: BranchDepth = 1) -> OWLClassList:
    """
    Get all classes of type Objectives.

    Args:
        request (Request): FastAPI request object
        max_depth (int): Maximum depth to traverse the graph

    Returns:
        OWLClassList: Pydantic model with list of OWLClass objects
    """
    folio: FOLIO = request.app.state.folio
    return OWLClassList(classes=unique_classes(folio.get_objectives(max_depth=max_depth)))


@router.get("/service", tags=["taxonomy"], response_model=OWLClassList)
async def get_service(request: Request, max_depth: BranchDepth = 1) -> OWLClassList:
    """
    Get all classes of type Service.

    Args:
        request (Request): FastAPI request object
        max_depth (int): Maximum depth to traverse the graph

    Returns:
        OWLClassList: Pydantic model with list of OWLClass objects
    """
    folio: FOLIO = request.app.state.folio
    return OWLClassList(classes=unique_classes(folio.get_services(max_depth=max_depth)))


@router.get("/standards_compatibility", tags=["taxonomy"], response_model=OWLClassList)
async def get_standards_compatibility(
    request: Request, max_depth: BranchDepth = 1
) -> OWLClassList:
    """
    Get all classes of type Standards Compatibility.

    Args:
        request (Request): FastAPI request object
        max_depth (int): Maximum depth to traverse the graph

    Returns:
        OWLClassList: Pydantic model with list of OWLClass objects
    """
    folio: FOLIO = request.app.state.folio
    return OWLClassList(
        classes=unique_classes(folio.get_standards_compatibilities(max_depth=max_depth))
    )


@router.get("/status", tags=["taxonomy"], response_model=OWLClassList)
async def get_status(request: Request, max_depth: BranchDepth = 1) -> OWLClassList:
    """
    Get all classes of type Status.

    Args:
        request (Request): FastAPI request object
        max_depth (int): Maximum depth to traverse the graph

    Returns:
        OWLClassList: Pydantic model with list of OWLClass objects
    """
    folio: FOLIO = request.app.state.folio
    return OWLClassList(classes=unique_classes(folio.get_statuses(max_depth=max_depth)))


@router.get("/system_identifiers", tags=["taxonomy"], response_model=OWLClassList)
async def get_system_identifiers(request: Request, max_depth: BranchDepth = 1) -> OWLClassList:
    """
    Get all classes of type System Identifiers.

    Args:
        request (Request): FastAPI request object
        max_depth (int): Maximum depth to traverse the graph

    Returns:
        OWLClassList: Pydantic model with list of OWLClass objects
    """
    folio: FOLIO = request.app.state.folio
    return OWLClassList(classes=unique_classes(folio.get_system_identifiers(max_depth=max_depth)))


@router.get(
    "/branches",
    tags=["taxonomy"],
    response_model=None,
    summary="List All Taxonomy Branches",
    description="List all 24 taxonomy branches with their number of top-level concepts",
    status_code=status.HTTP_200_OK,
    responses=answer(BranchCounts, "Number of top-level concepts by branch name"),
)
async def list_branches(request: Request) -> JSONResponse:
    """List all taxonomy branches with their number of top-level concepts.

    Returns a JSON object that maps each branch name to the number of concepts
    directly below the branch. Deeper concepts are not counted.
    """
    folio: FOLIO = request.app.state.folio

    # Branch name → FOLIO method name mapping
    branch_methods = {
        "actors_players": "get_player_actors",
        "areas_of_law": "get_areas_of_law",
        "asset_types": "get_asset_types",
        "communication_modalities": "get_communication_modalities",
        "currencies": "get_currencies",
        "data_formats": "get_data_formats",
        "document_artifacts": "get_document_artifacts",
        "engagement_terms": "get_engagement_terms",
        "events": "get_events",
        "forum_venues": "get_forum_venues",
        "governmental_bodies": "get_governmental_bodies",
        "industries": "get_industries",
        "languages": "get_languages",
        "folio_types": "get_folio_types",
        "legal_authorities": "get_legal_authorities",
        "legal_entities": "get_legal_entities",
        "locations": "get_locations",
        "matter_narratives": "get_matter_narratives",
        "matter_narrative_formats": "get_matter_narrative_formats",
        "objectives": "get_objectives",
        "services": "get_services",
        "standards_compatibilities": "get_standards_compatibilities",
        "statuses": "get_statuses",
        "system_identifiers": "get_system_identifiers",
    }

    result = {}
    for branch_name, method_name in branch_methods.items():
        method = getattr(folio, method_name, None)
        if method:
            concepts = method(max_depth=1)
            result[branch_name] = len(concepts)
        else:
            result[branch_name] = 0
    return JSONResponse(content=result)


@router.get(
    "/tree/data",
    tags=["taxonomy"],
    response_model=None,
    summary="Get Taxonomy Tree Data",
    description="Get hierarchical data for the taxonomy tree view in jsTree format",
    status_code=status.HTTP_200_OK,
    responses={
        **answer(TreeLevel, "Rows directly below the requested one"),
        **tree_responses(),
    },
    openapi_extra=ONTOLOGY_PARAMETER,
)
async def get_tree_data(
    request: Request, node_id: NodeId = "#",
    max_depth: Annotated[
        int, Query(deprecated=True, description="Ignored. The answer is always one level.")
    ] = 1,
    entry: OntologyEntry = Depends(get_ontology),
) -> JSONResponse:
    """
    Get hierarchical data for the taxonomy tree in a format compatible with jsTree.

    This endpoint supports lazy loading of tree nodes by providing the node_id parameter.
    - For the root level (node_id = "#"), it returns top-level classes
    - For specific nodes, it returns their children

    Args:
        request (Request): FastAPI request object
        node_id (str): The ID of the node to get children for (default: "#" for root)
        max_depth (int): Ignored; kept for existing clients

    Returns:
        JSONResponse: A list of nodes in jsTree format
    """
    folio: FOLIO = entry.folio

    # If requesting root nodes
    if node_id == "#":
        root_classes = [
            cls for iri_id in entry.root_class_iris
            if (cls := resolve_class(entry, iri_id)) is not None
        ]
        root_classes.sort(key=lambda x: (x.label or "").lower())

        # Format for jsTree
        result = []
        for owl_class in root_classes:
            # Check if this class has children
            has_children = bool(owl_class.parent_class_of)

            result.append(
                {
                    "id": owl_class.iri,
                    "text": owl_class.label or "Unnamed Class",
                    "children": has_children,
                    "data": {
                        "iri": owl_class.iri,
                        "definition": owl_class.definition or "No definition available",
                        "type": "top_level",
                    },
                }
            )
            
        # Sort root level nodes alphabetically by label
        result.sort(key=lambda x: x["text"].lower())

        return JSONResponse(content=result)

    # If requesting children of a specific node
    else:
        owl_class = resolve_class(entry, node_id)
        if not owl_class:
            return JSONResponse(content=[])

        # Get children of this class
        children = []
        for child_iri in owl_class.parent_class_of:
            child = folio[child_iri]
            if child:
                # Check if this child has its own children
                has_grandchildren = bool(child.parent_class_of)

                children.append(
                    {
                        "id": child.iri,
                        "text": child.label or "Unnamed Class",
                        "children": has_grandchildren,
                        "data": {
                            "iri": child.iri,
                            "definition": child.definition or "No definition available",
                            "type": "subclass",
                        },
                    }
                )
                
        # Sort child nodes alphabetically by label
        children.sort(key=lambda x: x["text"].lower())

        return JSONResponse(content=children)


@router.get(
    "/tree/node/{iri:path}",
    tags=["taxonomy"],
    response_model=None,
    summary="Get Single Node Data",
    description="Get detailed data for a single taxonomy node",
    status_code=status.HTTP_200_OK,
    responses={
        **answer(ClassNode, "The class and its neighbors"),
        **tree_responses("Class"),
    },
    openapi_extra=ONTOLOGY_PARAMETER,
)
async def get_node_data(
    request: Request, iri: EntityPath,
    entry: OntologyEntry = Depends(get_ontology),
) -> JSONResponse:
    """
    Get detailed data for a single taxonomy node by IRI.

    Args:
        request (Request): FastAPI request object
        iri (str): The IRI of the node to get data for

    Returns:
        JSONResponse: Detailed information about the node
    """
    folio: FOLIO = entry.folio

    owl_class = resolve_class(entry, iri)

    if not owl_class:
        return not_found(f"Class not found for identifier: {iri}", "error")

    # Prepare node data
    nodes, edges = get_node_neighbors(owl_class, folio)

    # Build parent list
    parents = []
    if hasattr(owl_class, "sub_class_of") and owl_class.sub_class_of:
        for parent_iri in owl_class.sub_class_of:
            parent = folio[parent_iri]
            if parent:
                parents.append(
                    {
                        "iri": parent.iri,
                        "label": parent.label or "Unnamed Class",
                        "definition": parent.definition or "No definition available",
                    }
                )
        
        # Sort parents alphabetically by label
        parents.sort(key=lambda x: x["label"].lower())

    # Build children list
    children = []
    if hasattr(owl_class, "parent_class_of") and owl_class.parent_class_of:
        for child_iri in owl_class.parent_class_of:
            child = folio[child_iri]
            if child:
                children.append(
                    {
                        "iri": child.iri,
                        "label": child.label or "Unnamed Class",
                        "definition": child.definition or "No definition available",
                    }
                )
        
        # Sort children alphabetically by label
        children.sort(key=lambda x: x["label"].lower())

    # Check if translations are available
    translations = {}
    if hasattr(owl_class, "translations") and owl_class.translations:
        translations = owl_class.translations

    # Build see_also list with resolved labels
    see_also_items = []
    if hasattr(owl_class, "see_also") and owl_class.see_also:
        for see_also_iri in owl_class.see_also:
            if see_also_iri.startswith("http"):
                # Try to find the label for this IRI
                see_also_class = folio[see_also_iri]
                if see_also_class:
                    see_also_items.append(
                        {
                            "iri": see_also_iri,
                            "label": see_also_class.label or see_also_iri,
                            "is_external": False,
                        }
                    )
                else:
                    # External link or IRI not found in our ontology
                    see_also_items.append(
                        {
                            "iri": see_also_iri,
                            "label": see_also_iri,
                            "is_external": True,
                        }
                    )
            else:
                # Not a URL, just a string
                see_also_items.append(
                    {"iri": see_also_iri, "label": see_also_iri, "is_external": False}
                )

    result = {
        "iri": owl_class.iri,
        "label": owl_class.label or "Unnamed Class",
        "definition": owl_class.definition or "No definition available",
        "preferred_label": owl_class.preferred_label,
        "alternative_labels": owl_class.alternative_labels,
        "identifier": owl_class.identifier,
        "description": owl_class.description,
        "comment": owl_class.comment,
        "examples": owl_class.examples,
        "notes": owl_class.notes,
        "parents": parents,
        "children": children,
        "see_also": owl_class.see_also,  # Keep original for backward compatibility
        "see_also_items": see_also_items,  # Add the new detailed list
        "is_defined_by": owl_class.is_defined_by,
        "deprecated": owl_class.deprecated,
        "translations": translations,
        # Add the new fields
        "history_note": owl_class.history_note
        if hasattr(owl_class, "history_note")
        else None,
        "editorial_note": owl_class.editorial_note
        if hasattr(owl_class, "editorial_note")
        else None,
        "in_scheme": owl_class.in_scheme if hasattr(owl_class, "in_scheme") else None,
        "source": owl_class.source if hasattr(owl_class, "source") else None,
        "country": owl_class.country if hasattr(owl_class, "country") else None,
        "nodes": nodes,
        "edges": edges,
    }

    return JSONResponse(content=result)


def _path_from_root(folio: FOLIO, owl_class: OWLClass, root_iris) -> list[OWLClass]:
    """Root-first path to a class, preferring one that starts at a visible root.

    Parents are tried in stored order, so the first-parent chain wins whenever it
    reaches one of ``root_iris``. A class with no visible root (retired or draft
    branches) keeps its first-parent chain. Neither walk revisits a class, so a
    parent cycle cannot loop.
    """
    roots = set(root_iris)
    child_of: dict[str, OWLClass | None] = {}
    pending: list[tuple[OWLClass, OWLClass | None]] = [(owl_class, None)]
    while pending:
        current, child = pending.pop()
        if current.iri in child_of:
            continue
        child_of[current.iri] = child
        if current.iri in roots:
            path = [current]
            while (child := child_of[path[-1].iri]) is not None:
                path.append(child)
            return path
        for parent_iri in reversed(current.sub_class_of or ()):
            if parent_iri != OWL_THING and (parent := folio[parent_iri]):
                pending.append((parent, current))

    path = [owl_class]
    visited = {owl_class.iri}
    while path[0].sub_class_of:
        parent_iri = path[0].sub_class_of[0]
        parent = None if parent_iri == OWL_THING else folio[parent_iri]
        if not parent or parent.iri in visited:
            break
        visited.add(parent.iri)
        path.insert(0, parent)
    return path


@router.get(
    "/tree/path/{iri:path}",
    tags=["taxonomy"],
    response_model=None,
    summary="Get Path to Node",
    description="Get the complete path from root to a specific node in the taxonomy tree",
    status_code=status.HTTP_200_OK,
    responses={
        **answer(TreePath, "Path from the root to the class"),
        **tree_responses("Class"),
    },
    openapi_extra=ONTOLOGY_PARAMETER,
)
async def get_path_to_node(
    request: Request, iri: EntityPath,
    entry: OntologyEntry = Depends(get_ontology),
) -> JSONResponse:
    """
    Get the complete path from root to a specific node in the taxonomy tree.

    This endpoint is useful for expanding the tree to show a specific node that
    may be deep in the hierarchy. It returns an ordered array of nodes representing
    the full path from a root node to the requested node. A class with several
    parents gets the first path that starts at a root shown in the tree.

    Args:
        request (Request): FastAPI request object
        iri (str): The IRI of the node to find the path for

    Returns:
        JSONResponse: An array of nodes representing the path from root to the target node
    """
    folio: FOLIO = entry.folio

    owl_class = resolve_class(entry, iri)

    if not owl_class:
        return not_found(f"Class not found for identifier: {iri}", "error")

    path = [
        {
            "iri": node.iri,
            "label": node.label or "Unnamed Class",
            "id": node.iri.split("/")[-1] if node.iri.startswith("http") else node.iri,
        }
        for node in _path_from_root(folio, owl_class, entry.root_class_iris)
    ]

    return JSONResponse(content={"path": path})


@router.get(
    "/tree/search",
    tags=["taxonomy"],
    response_model=None,
    summary="Search Taxonomy Tree",
    description="Search for classes by name and return a filtered tree structure containing only matches and "
    "their ancestors. When no name matches, `in_definitions=true` finds the classes whose definitions fit best.",
    status_code=status.HTTP_200_OK,
    responses={
        **answer(TreeSearchResult, "Matches, and the tree that leads to them"),
        **tree_responses(),
    },
    openapi_extra=ONTOLOGY_PARAMETER,
)
async def search_taxonomy_tree(
    request: Request, query: TreeSearchText,
    in_definitions: Annotated[
        bool,
        Query(
            description="`true` searches definitions instead of names, and finds at most ten "
            "classes, best first. The text then holds at most 1,024 characters."
        ),
    ] = False,
    entry: OntologyEntry = Depends(get_ontology),
) -> JSONResponse:
    """
    Search for classes in the taxonomy and return a filtered tree structure.

    This endpoint combines search functionality with tree structure building:
    1. It searches for all classes matching the query
    2. For each match, it finds all ancestors up to the root
    3. It returns a complete tree structure containing only matches and their ancestry

    This allows the client to display a filtered tree view without multiple API calls.

    Args:
        request (Request): FastAPI request object
        query (str): The search query string
        in_definitions (bool): Whether to search definitions instead of names

    Returns:
        JSONResponse: A filtered tree structure containing only matching classes and their ancestors
    """
    folio: FOLIO = entry.folio

    # Same floor as /properties/tree/search and the explorer UI: a 1-character
    # query matches nearly every class (~10 MB, ~6 s on the event loop before
    # this module's other fixes) and is never sent by the frontend.
    if not query or len(query) < 2:
        return JSONResponse(content={"matches": [], "tree": {}})

    def _get_match_field(cls, q_lower):
        """Determine which field matched the search query."""
        if in_definitions:
            return "definition"
        if cls.label and q_lower in cls.label.lower():
            return "label"
        if cls.alternative_labels:
            for alt in cls.alternative_labels:
                if alt and q_lower in alt.lower():
                    return "alternative_labels"
        if cls.preferred_label and q_lower in cls.preferred_label.lower():
            return "preferred_label"
        return "label"  # fallback (e.g. prefix match)

    search_results = []
    seen_iris = set()
    query_lower = query.lower()

    if in_definitions:
        if not query_length_check(query):
            return JSONResponse(content={"matches": [], "tree": {}})
        search_results = classes_by_definition(folio, query)
        seen_iris = {owl_class.iri for owl_class in search_results}
    else:
        # First, search for matching classes
        # Reusing exactly the same logic from search endpoint
        # First, try to get results with original case
        prefix_results_original = folio.search_by_prefix(query)

        # Then try with lowercase
        prefix_results_lower = (
            [] if query == query_lower else folio.search_by_prefix(query_lower)
        )

        # Then try with uppercase first letter
        query_title = query.title()
        prefix_results_title = (
            [] if query == query_title else folio.search_by_prefix(query_title)
        )

        # Add results in order of priority but avoid duplicates
        for result_list in [
            prefix_results_original,
            prefix_results_lower,
            prefix_results_title,
        ]:
            for owl_class in result_list:
                if owl_class.iri not in seen_iris:
                    seen_iris.add(owl_class.iri)
                    search_results.append(owl_class)

        # Substring matches in label / alternative labels / preferred label,
        # via the precomputed index (same predicate as the former inline scan).
        for owl_class in get_label_index(folio).classes.matches(query, exclude=seen_iris):
            seen_iris.add(owl_class.iri)
            search_results.append(owl_class)

    # Process search results
    if not search_results:
        return JSONResponse(content={"matches": [], "tree": {}})

    def _sort_key(cls):
        return (cls.label or "Unnamed Class").lower()

    matches = [
        {
            "iri": cls.iri,
            "label": cls.label or "Unnamed Class",
            "definition": cls.definition or "No definition available",
            "is_match": True,  # Flag to identify this as a direct search match
        }
        for cls in (search_results if in_definitions else sorted(search_results, key=_sort_key))
    ]

    # Follow every parent path, processing shared ancestors once. A wide query
    # reaches thousands of nodes, so look each class up once and keep it.
    included = {cls.iri: cls for cls in search_results}
    pending = search_results.copy()
    while pending:
        for parent_iri in pending.pop().sub_class_of:
            if parent_iri == OWL_THING or parent_iri in included:
                continue
            parent = folio[parent_iri]
            if parent:
                included[parent_iri] = parent
                pending.append(parent)

    # Sorting the nodes once leaves every list built from them, in this order,
    # sorted too: no children list needs a sort of its own. Many siblings share a
    # label, so the IRI settles their order and repeated searches agree.
    ordered = sorted(included.items(), key=lambda item: (_sort_key(item[1]), item[0]))
    nodes = {
        node_iri: {
            "id": node_iri,
            "label": cls.label or "Unnamed Class",
            "preferred_label": cls.preferred_label,
            "children": [],
            "is_match": node_iri in seen_iris,
            "match_field": (
                _get_match_field(cls, query_lower) if node_iri in seen_iris else None
            ),
            "child_count": len(cls.parent_class_of),
        }
        for node_iri, cls in ordered
    }

    # A node with no parent in the filtered tree is one of its roots.
    root_nodes = []
    for node_iri, cls in ordered:
        parents = [
            parent_iri
            for parent_iri in cls.sub_class_of
            if parent_iri != OWL_THING and parent_iri in nodes
        ]
        for parent_iri in parents:
            nodes[parent_iri]["children"].append(node_iri)
        if not parents:
            root_nodes.append(node_iri)

    visible_roots = set(root_nodes)
    hidden_root_count = sum(
        cls.iri not in visible_roots
        for iri_id in entry.root_class_iris
        if (cls := resolve_class(entry, iri_id)) is not None
    )
    tree = {
        "nodes": nodes,  # All nodes by IRI
        "root_nodes": root_nodes,  # Top-level nodes
        "hidden_root_count": hidden_root_count,
    }

    # Return the search matches and filtered tree structure
    return JSONResponse(content={"matches": matches, "tree": tree})


@router.get(
    "/class-details/{iri:path}",
    tags=["taxonomy"],
    response_model=None,
    summary="Get Rendered Class Details",
    description="Get rendered HTML for a class's details using Jinja2 templates",
    include_in_schema=False,  # Hide from API docs
)
async def get_class_details_html(
    request: Request, iri: EntityPath,
    entry: OntologyEntry = Depends(get_ontology),
) -> Response:
    """
    Get rendered HTML for a specific class's details using Jinja2 templates.

    Args:
        request (Request): FastAPI request object
        iri (str): The IRI of the class to get details for

    Returns:
        Response: HTML content for the class details
    """
    folio: FOLIO = entry.folio

    owl_class = resolve_class(entry, iri)

    if not owl_class:
        # Return empty template if class not found
        return request.app.state.templates.TemplateResponse(
            "components/class_details.html",
            {
                "request": request,
                "class_data": None,
                "ontology_key": entry.key,
                "in_ontology": entry.contains,
            },
            status_code=404 if entry.key == "canon" else 200,
        )

    # Prepare node data
    nodes, edges = get_node_neighbors(owl_class, folio)

    # Build parent list
    parents = []
    if hasattr(owl_class, "sub_class_of") and owl_class.sub_class_of:
        for parent_iri in owl_class.sub_class_of:
            if parent_iri == OWL_THING:
                continue  # It has no name, and the tree has no row for it.
            parent = folio[parent_iri]
            if parent:
                parents.append(
                    {
                        "iri": parent.iri,
                        "label": parent.label or "Unnamed Class",
                        "definition": parent.definition or "No definition available",
                    }
                )
        
        # Sort parents alphabetically by label
        parents.sort(key=lambda x: x["label"].lower())

    # Build children list
    children = []
    if hasattr(owl_class, "parent_class_of") and owl_class.parent_class_of:
        for child_iri in owl_class.parent_class_of:
            child = folio[child_iri]
            if child:
                children.append(
                    {
                        "iri": child.iri,
                        "label": child.label or "Unnamed Class",
                        "definition": child.definition or "No definition available",
                    }
                )
        
        # Sort children alphabetically by label
        children.sort(key=lambda x: x["label"].lower())

    # Check if translations are available
    translations = {}
    if hasattr(owl_class, "translations") and owl_class.translations:
        translations = owl_class.translations

    class_data = {
        "iri": owl_class.iri,
        "label": owl_class.label or "Unnamed Class",
        "definition": owl_class.definition or "No definition available",
        "preferred_label": owl_class.preferred_label,
        "alternative_labels": owl_class.alternative_labels,
        "identifier": owl_class.identifier,
        "description": owl_class.description,
        "comment": owl_class.comment,
        "examples": owl_class.examples,
        "notes": owl_class.notes,
        "parents": parents,
        "children": children,
        "see_also": owl_class.see_also,
        "is_defined_by": owl_class.is_defined_by,
        "deprecated": owl_class.deprecated,
        "translations": translations,
        # Add the new fields
        "history_note": owl_class.history_note
        if hasattr(owl_class, "history_note")
        else None,
        "editorial_note": owl_class.editorial_note
        if hasattr(owl_class, "editorial_note")
        else None,
        "in_scheme": owl_class.in_scheme if hasattr(owl_class, "in_scheme") else None,
        "source": owl_class.source if hasattr(owl_class, "source") else None,
        "country": owl_class.country if hasattr(owl_class, "country") else None,
        "nodes": nodes,
        "edges": edges,
    }

    # Create a simplified version of folio_graph to pass to the template
    # This will allow the template to look up labels for "see also" IRIs
    simplified_folio_graph = {}

    # For each see_also item, try to get its label from the folio graph
    if hasattr(owl_class, "see_also") and owl_class.see_also:
        for see_also_iri in owl_class.see_also:
            if see_also_iri.startswith("http"):
                see_also_class = folio[see_also_iri]
                if see_also_class:
                    simplified_folio_graph[see_also_iri] = {
                        "label": see_also_class.label or see_also_iri,
                        "iri": see_also_iri,
                    }

    # Cross-linking: properties with this class as domain or range
    domain_properties = []
    range_properties = []
    for p in folio.object_properties:
        if owl_class.iri in p.domain:
            # INTERIM: strip_folio_prefix can be removed once FOLIO PR #5 is merged
            domain_properties.append({"iri": p.iri, "label": strip_folio_prefix(p.label or p.iri)})
        if owl_class.iri in p.range:
            # INTERIM: strip_folio_prefix can be removed once FOLIO PR #5 is merged
            range_properties.append({"iri": p.iri, "label": strip_folio_prefix(p.label or p.iri)})
    domain_properties.sort(key=lambda x: x["label"].lower())
    range_properties.sort(key=lambda x: x["label"].lower())

    return request.app.state.templates.TemplateResponse(
        "components/class_details.html",
        {
            "request": request,
            "ontology_key": entry.key,
            "in_ontology": entry.contains,
            "class_data": class_data,
            "folio_graph": simplified_folio_graph,
            "domain_properties": domain_properties,
            "range_properties": range_properties,
        },
    )


@router.get(
    "/tree",
    tags=["taxonomy"],
    response_model=None,
    summary="Interactive Taxonomy Tree Explorer",
    description="Explore the FOLIO taxonomy using an interactive tree view",
    status_code=status.HTTP_301_MOVED_PERMANENTLY,
    response_class=RedirectResponse,
    responses={status.HTTP_301_MOVED_PERMANENTLY: EXPLORER_REDIRECT},
)
async def explore_taxonomy_tree(request: Request) -> Response:
    """Redirect to the unified explore tree view."""
    # Preserve any query params (e.g. ?node=...)
    return RedirectResponse(url=tree_redirect_url(request, "class"), status_code=301)


@router.get(
    "/browse",
    tags=["taxonomy"],
    response_model=None,
    summary="Browse Top-Level OWL Classes",
    description="Browse all top-level OWL classes in the ontology in a human-readable HTML format",
    status_code=status.HTTP_200_OK,
    response_class=HTMLResponse,
)
async def browse_top_level_classes(request: Request) -> Response:
    """
    Browse all top-level (root) classes from the FOLIO ontology in a rich HTML format.

    This endpoint returns an interactive HTML representation of the top-level classes in the
    ontology hierarchy, styled with Tailwind CSS for a modern, responsive design.

    Top-level classes are those that are direct subclasses of the OWL Thing class
    (http://www.w3.org/2002/07/owl#Thing).

    This view is ideal for:
    - Getting a visual overview of the ontology structure
    - Human-readable browsing of the ontology's top-level categories
    - Educational purposes and learning about FOLIO
    - Sharing ontology information with non-technical stakeholders

    HTTP Status Codes:
    - 200 OK: Successfully retrieved top-level classes in HTML format
    """
    folio: FOLIO = request.app.state.folio

    # Look up root classes from curated list
    root_classes = [
        folio[iri_id] for iri_id in ROOT_CLASS_IRI_IDS
        if folio[iri_id] is not None
    ]

    # Sort root classes alphabetically by label
    root_classes.sort(key=lambda x: x.label.lower() if x.label else "")

    # Import JavaScript for typeahead search
    typeahead_js_path = (
        Path(__file__).parent.parent / "static" / "js" / "typeahead_search.js"
    )
    typeahead_js_source = typeahead_js_path.read_text(encoding="utf-8")

    # Render template
    return request.app.state.templates.TemplateResponse(
        "taxonomy/browse.html",
        {
            "request": request,
            "root_classes": root_classes,
            "typeahead_js_source": typeahead_js_source,
            "config": request.app.state.config,
        },
    )
