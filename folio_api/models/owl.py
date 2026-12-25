"""
Models for FOLIO ontology classes, object properties, and search results.

These models define the response schemas for the API endpoints that return
FOLIO ontology classes, object properties, and search results.
"""

# Standard library imports
from typing import List, Optional, Tuple, Union

# Third-party imports
from pydantic import BaseModel, Field
from folio import OWLClass, OWLObjectProperty


DRAFTED_DEFINITION = (
    'In the context of legal work, "drafted" refers to the process of composing and '
    "preparing legal documents, such as contracts, memos, pleadings, briefs, motions, or "
    "judicial opinions. This often involves a preliminary version subject to review, "
    "revision, and finalization."
)


class OWLClassList(BaseModel):
    """
    A collection of OWLClass objects from the FOLIO ontology.

    This model represents a list of ontology classes returned by various
    endpoints, particularly the taxonomy endpoints that return multiple
    classes of a specific type.

    Attributes:
        classes: A list of OWLClass objects representing FOLIO ontology classes

    Example:
        ```json
        {
          "classes": [
            {
              "iri": "https://folio.openlegalstandard.org/R8pNPutX0TN6DlEqkyZuxSw",
              "label": "Lessor",
              "definition": "A lessor is a person or entity that leases or lets a property to another; a landlord.",
              "sub_class_of": ["https://folio.openlegalstandard.org/RCEDL3kMYgjFUEOhOyGp3IE"],
              ...
            },
            ...
          ]
        }
        ```
    """

    classes: List[OWLClass] = Field(
        description="List of OWLClass objects from the FOLIO ontology",
        examples=[
            [
                {
                    "iri": "https://folio.openlegalstandard.org/R8pNPutX0TN6DlEqkyZuxSw",
                    "label": "Lessor",
                    "definition": "A lessor is a person or entity that leases or lets a property to another; a landlord.",
                }
            ]
        ],
    )
    properties: List[OWLObjectProperty] = Field(
        default_factory=list,
        description="List of OWLObjectProperty objects matching the search",
    )


class OWLObjectPropertyList(BaseModel):
    """
    A collection of OWLObjectProperty objects from the FOLIO ontology.

    Attributes:
        properties: A list of OWLObjectProperty objects representing FOLIO ontology object properties
    """

    properties: List[OWLObjectProperty] = Field(
        description="List of OWLObjectProperty objects from the FOLIO ontology",
        examples=[
            [
                {
                    "iri": "https://folio.openlegalstandard.org/R6qohvM786wjw0MNQJg9Dq",
                    "label": "folio:drafted",
                    "definition": DRAFTED_DEFINITION,
                }
            ]
        ],
    )


class OWLPropertyEntity(OWLClass):
    """
    An object property as returned by the generic entity endpoint, `GET /{iri}`.

    That endpoint has always answered with the fields of a class, so a property keeps
    all of them (`sub_class_of` and the other class-only fields stay empty) and adds
    the relationships that only a property has.
    """

    sub_property_of: List[str] = Field(
        default_factory=list, description="IRIs of the parent properties"
    )
    domain: List[str] = Field(
        default_factory=list, description="IRIs of the classes in the property's domain"
    )
    range: List[str] = Field(
        default_factory=list, description="IRIs of the classes in the property's range"
    )
    inverse_of: Optional[str] = Field(
        default=None, description="IRI of the inverse property"
    )


class OWLSearchResults(BaseModel):
    """
    Search results containing FOLIO ontology classes with relevance scores.

    This model represents the results of search operations that return ontology
    classes along with relevance scores indicating how well each class matches
    the search query.

    Attributes:
        results: A list of tuples where each tuple contains an OWLClass and its
                relevance score (higher scores indicate better matches)

    Example:
        ```json
        {
          "results": [
            [
              {
                "iri": "https://folio.openlegalstandard.org/R8pNPutX0TN6DlEqkyZuxSw",
                "label": "Lessor",
                "definition": "A lessor is a person or entity that leases or lets a property to another; a landlord.",
                ...
              },
              100.0
            ],
            ...
          ]
        }
        ```
    """

    results: List[Tuple[OWLClass, Union[int, float]]] = Field(
        description="List of tuples containing OWLClass objects and their relevance scores",
        examples=[
            [
                [
                    {
                        "iri": "https://folio.openlegalstandard.org/R8pNPutX0TN6DlEqkyZuxSw",
                        "label": "Lessor",
                        "definition": "A lessor is a person or entity that leases or lets a property to another; a landlord.",
                    },
                    100.0,
                ]
            ]
        ],
    )
