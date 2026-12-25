"""Query parameters that many routes share, described once for the OpenAPI document."""

from typing import Annotated

from fastapi import Path, Query

SearchText = Annotated[
    str,
    Query(
        description="Text to find, 2 to 1,024 characters. "
        "Any other length returns an empty list.",
        json_schema_extra={"example": "landlord"},
    ),
]
TreeSearchText = Annotated[
    str,
    Query(
        description="Text to find, 2 characters or more. Shorter text matches nothing.",
        json_schema_extra={"example": "landlord"},
    ),
]
PropertySearchText = Annotated[
    str,
    Query(
        description="Text to find, 2 characters or more. Shorter text matches nothing.",
        json_schema_extra={"example": "drafted"},
    ),
]
BranchDepth = Annotated[
    int,
    Query(description="Levels below the branch to include. 0 includes none."),
]
NodeId = Annotated[
    str, Query(description="Entry whose children to list. `#` lists the roots.")
]
EntityId = Annotated[
    str,
    Path(
        description="Identifier, such as `R8pNPutX0TN6DlEqkyZuxSw`",
        json_schema_extra={"example": "R8pNPutX0TN6DlEqkyZuxSw"},
    ),
]
EntityPath = Annotated[
    str,
    Path(
        description="Identifier, such as `R8pNPutX0TN6DlEqkyZuxSw`, or full IRI",
        json_schema_extra={"example": "R8pNPutX0TN6DlEqkyZuxSw"},
    ),
]
PropertyPath = Annotated[
    str,
    Path(
        description="Property's identifier, such as `R6qohvM786wjw0MNQJg9Dq`, or full IRI",
        json_schema_extra={"example": "R6qohvM786wjw0MNQJg9Dq"},
    ),
]
