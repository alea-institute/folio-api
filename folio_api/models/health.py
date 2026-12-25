"""
Models for the health check endpoint.

These models define the response schemas for the health endpoints
that provide information about the API status and the loaded FOLIO ontology.
"""

# Standard library imports
from typing import Optional, Literal

# Third-party imports
from pydantic import BaseModel, Field, HttpUrl


class FOLIOGraphInfo(BaseModel):
    """
    Information about the loaded FOLIO ontology graph.

    This model contains metadata about the FOLIO ontology graph that is currently
    loaded in the API, including its size, source, and descriptive information.

    Attributes:
        num_classes: Total number of ontology classes in the graph
        title: Title of the FOLIO ontology
        description: Description of the FOLIO ontology
        source_type: Source type of the ontology (http or github)
        http_url: HTTP URL of the ontology source (when source_type is 'http')
        github_repo_owner: GitHub repository owner (when source_type is 'github')
        github_repo_name: GitHub repository name (when source_type is 'github')
        github_repo_branch: GitHub repository branch (when source_type is 'github')

    Example:
        ```json
        {
          "num_classes": 18323,
          "num_properties": 175,
          "title": "FOLIO",
          "description": "Federated Open Legal Information Ontology (FOLIO)",
          "source_type": "github",
          "http_url": null,
          "github_repo_owner": "alea-institute",
          "github_repo_name": "FOLIO",
          "github_repo_branch": "2.0.0"
        }
        ```
    """

    num_classes: int = Field(
        description="Total number of ontology classes in the graph",
        examples=[18323],
        gt=0,
    )

    num_properties: int = Field(
        description="Total number of OWL object properties in the graph",
        examples=[175],
        ge=0,
    )

    title: str = Field(
        description="Title of the FOLIO ontology", examples=["FOLIO"]
    )

    description: str = Field(
        description="Description of the FOLIO ontology",
        examples=["Federated Open Legal Information Ontology (FOLIO)"],
    )

    source_type: Literal["http", "github"] = Field(
        description="Source type of the ontology (http or github)", examples=["github"]
    )

    http_url: Optional[HttpUrl] = Field(
        description="HTTP URL of the ontology source (when source_type is 'http')",
        default=None,
    )

    github_repo_owner: Optional[str] = Field(
        description="GitHub repository owner (when source_type is 'github')",
        examples=["alea-institute"],
        default=None,
    )

    github_repo_name: Optional[str] = Field(
        description="GitHub repository name (when source_type is 'github')",
        examples=["FOLIO"],
        default=None,
    )

    github_repo_branch: Optional[str] = Field(
        description="GitHub repository branch (when source_type is 'github')",
        examples=["2.0.0"],
        default=None,
    )


class HealthResponse(BaseModel):
    """
    Response model for the health check endpoint.

    This model contains information about the API's health status and
    metadata about the loaded FOLIO ontology graph.

    Attributes:
        status: Health status of the API ("healthy" when operational)
        folio_graph: Information about the loaded FOLIO ontology graph, or null when none is loaded

    Example:
        ```json
        {
          "status": "healthy",
          "folio_graph": {
            "num_classes": 18323,
            "num_properties": 175,
            "title": "FOLIO",
            "description": "Federated Open Legal Information Ontology (FOLIO)",
            "source_type": "github",
            "http_url": null,
            "github_repo_owner": "alea-institute",
            "github_repo_name": "FOLIO",
            "github_repo_branch": "2.0.0"
          }
        }
        ```
    """

    status: Literal["healthy", "unhealthy"] = Field(
        description="Health status of the API", examples=["healthy"]
    )

    folio_graph: Optional[FOLIOGraphInfo] = Field(
        description="Information about the loaded FOLIO ontology graph, or null when none is loaded"
    )
