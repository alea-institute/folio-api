"""Shapes of the JSON answers that routes build by hand.

They describe those answers in the OpenAPI document. No route validates against them
at run time, so they add no work to a request.
"""

from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, Field, RootModel

EntityType = Literal["class", "property"]


class BranchCounts(RootModel[dict[str, int]]):
    """Number of concepts directly below each branch, by branch name."""


class TreeItemData(BaseModel):
    iri: str
    definition: str
    type: Literal["top_level", "subclass", "root_property", "sub_property"]


class TreeItem(BaseModel):
    """One row of a tree, in jsTree format."""

    id: str
    text: str = Field(description="Label")
    children: bool = Field(description="Whether the row can be opened")
    data: TreeItemData


class TreeLevel(RootModel[list[TreeItem]]):
    """The rows directly below ``node_id``."""


class EntityReference(BaseModel):
    iri: str
    label: str
    definition: str


class SeeAlsoReference(BaseModel):
    iri: str
    label: str
    is_external: bool = Field(description="Whether the ontology lacks this entry")


class DiagramNode(BaseModel):
    id: str
    label: str
    description: str | None
    color: str
    relationship: str = Field(description="How this entry relates to the requested one")
    entity_type: EntityType | None = None
    country: str | None = None
    source: str | None = None
    in_scheme: str | None = None
    is_external: bool | None = Field(
        default=None, description="For see-also entries: whether the ontology lacks it"
    )


class DiagramEdge(BaseModel):
    source: str
    target: str
    type: str


class ClassNode(BaseModel):
    """A class with its neighbors."""

    iri: str
    label: str
    definition: str
    preferred_label: str | None
    alternative_labels: list[str]
    identifier: str | None
    description: str | None
    comment: str | None
    examples: list[str]
    notes: list[str]
    parents: list[EntityReference]
    children: list[EntityReference]
    see_also: list[str]
    see_also_items: list[SeeAlsoReference]
    is_defined_by: str | None
    deprecated: bool
    translations: dict[str, str] = Field(description="Labels by language tag")
    history_note: str | None
    editorial_note: str | None
    in_scheme: str | None
    source: str | None
    country: str | None
    nodes: list[DiagramNode]
    edges: list[DiagramEdge]


class PropertyNode(BaseModel):
    """A property with its neighbors."""

    iri: str
    label: str
    definition: str
    preferred_label: str | None
    alternative_labels: list[str]
    examples: list[str]
    parents: list[EntityReference]
    children: list[EntityReference]
    domain_classes: list[EntityReference]
    range_classes: list[EntityReference]
    inverse: EntityReference | None
    entity_type: Literal["property"]
    nodes: list[DiagramNode]
    edges: list[DiagramEdge]


class PathStep(BaseModel):
    iri: str
    label: str
    id: str


class TreePath(BaseModel):
    path: list[PathStep] = Field(description="Root first, requested entry last")


class TreeMatch(BaseModel):
    iri: str
    label: str
    definition: str
    is_match: Literal[True]


class FilteredNode(BaseModel):
    id: str
    label: str
    preferred_label: str | None
    children: list[str] = Field(description="IRIs of the children in this filtered tree")
    is_match: bool = Field(description="False for an ancestor of a match")
    match_field: str | None = Field(description="Field that matched, such as `label`")
    child_count: int = Field(description="Number of children in the whole ontology")


class FilteredTree(BaseModel):
    """The matches and their ancestors. An empty object when nothing matches."""

    nodes: dict[str, FilteredNode] = Field(default={}, description="Entries by IRI")
    root_nodes: list[str] = []
    hidden_root_count: int = Field(
        default=0, description="Number of roots without a match below"
    )


class TreeSearchResult(BaseModel):
    matches: list[TreeMatch]
    tree: FilteredTree


class PropertySummary(BaseModel):
    """A property. Empty fields are left out."""

    iri: str
    label: str | None
    definition: str | None = None
    domain: list[str] | None = None
    range: list[str] | None = None
    inverse_of: str | None = None
    sub_property_of: list[str] | None = None


class PropertySummaryList(BaseModel):
    properties: list[PropertySummary]


class GraphNode(BaseModel):
    iri: str
    label: str
    type: EntityType
    branch_root_type: Literal["ultimate"] | None = Field(
        description="`ultimate` for the top of a branch"
    )


class CountedNode(BaseModel):
    iri: str
    label: str
    type: EntityType
    child_count: int


class GraphEdge(BaseModel):
    source: str
    target: str
    relationship: str


class AncestorGraph(BaseModel):
    """Answer for `mode=ancestors`."""

    selected: CountedNode
    ancestors: list[GraphNode] = Field(description="One chain of parents, topmost first")
    nodes: list[GraphNode] = Field(description="Every ancestor, across all parents")
    edges: list[GraphEdge]


class ChildrenGraph(BaseModel):
    """Answer for `mode=children`."""

    parent_iri: str
    children: list[CountedNode]


class EntityGraph(RootModel[AncestorGraph | ChildrenGraph]):
    """Ancestors or children, as ``mode`` asks."""


class TripleTerm(BaseModel):
    iri: str
    label: str | None


class Triple(BaseModel):
    subject: TripleTerm
    property: TripleTerm
    object: TripleTerm


class TripleList(RootModel[list[Triple]]):
    """Subject-property-object triples."""


class LinkedData(BaseModel):
    """A JSON-LD document. Its other keys are the entry's own terms."""

    model_config = ConfigDict(extra="allow")

    context: dict[str, Any] = Field(alias="@context")
    id: str = Field(alias="@id")
    type: str = Field(alias="@type")
