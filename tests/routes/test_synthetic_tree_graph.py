"""Explorer payload contracts for a fixed class and property topology."""

from pathlib import Path
from urllib.parse import quote

import httpx
import pytest
import pytest_asyncio
from fastapi import FastAPI, Request
from folio import FOLIO

from folio_api.ontologies import (
    OntologyEntry,
    OntologyRegistry,
    build_property_children,
    get_ontology,
)
from folio_api.routes import explore, properties, taxonomy

IRI_BASE = "https://example.invalid/topology/"
OWL_FIXTURE = (
    Path(__file__).resolve().parents[1] / "fixtures" / "synthetic_tree_graph.owl"
)
GRAPH_PATH = "/explore/api/entity-graph"

pytestmark = pytest.mark.asyncio


def iri(kind, name):
    return f"{IRI_BASE}{kind}-{name}"


@pytest.fixture
def topology_folio(monkeypatch):
    owl = OWL_FIXTURE.read_text(encoding="utf-8")
    monkeypatch.setattr(FOLIO, "load_owl", staticmethod(lambda **_: owl))
    return FOLIO(use_cache=False)


@pytest_asyncio.fixture
async def topology_client(topology_folio, request):
    folio = topology_folio
    if hasattr(request, "param"):
        parent_names, cyclic = request.param
        mixed = folio.get_property(iri("property", "mixed"))
        # RDF statement order does not define the order seen by the route.
        mixed.sub_property_of = [iri("property", name) for name in parent_names]
        if cyclic:
            left = folio.get_property(iri("property", "left"))
            left.sub_property_of.insert(0, iri("property", "pruned"))

    entry = OntologyEntry(
        key="folio",
        folio=folio,
        iri_base=IRI_BASE,
        root_class_iris=(iri("class", "root"), iri("class", "hidden")),
        hidden_root_property_iris=frozenset({iri("property", "hidden")}),
        property_children=build_property_children(folio),
    )
    app = FastAPI()
    app.state.ontologies = OntologyRegistry(entry, enabled=False)
    app.state.folio = entry.folio
    app.state.property_children = entry.property_children

    # Keep the synchronous lookup on the test event loop.
    async def lookup_ontology(request: Request) -> OntologyEntry:
        return get_ontology(request)

    app.dependency_overrides[get_ontology] = lookup_ontology
    app.include_router(explore.router)
    app.include_router(taxonomy.router)
    app.include_router(properties.router)

    async with httpx.AsyncClient(
        transport=httpx.ASGITransport(app=app), base_url="http://testserver"
    ) as client:
        yield client


@pytest.mark.parametrize("kind", ["class", "property"])
async def test_graph_keeps_both_ancestor_branches(topology_client, kind):
    root, left, right, shared = (
        iri(kind, name) for name in ("root", "left", "right", "shared")
    )
    response = await topology_client.get(f"{GRAPH_PATH}/{quote(shared, safe='')}")

    assert response.status_code == 200, response.text
    body = response.json()
    assert body["selected"] == {
        "iri": shared,
        "label": "shared signal",
        "type": kind,
        "child_count": 0,
    }
    assert [node["iri"] for node in body["ancestors"]] == [root, left]
    assert {node["iri"]: node["branch_root_type"] for node in body["nodes"]} == {
        root: "ultimate",
        left: None,
        right: None,
        shared: None,
    }
    assert sorted(
        (e["source"], e["target"], e["relationship"]) for e in body["edges"]
    ) == sorted(
        [
            (root, left, "subClassOf"),
            (root, right, "subClassOf"),
            (left, shared, "subClassOf"),
            (right, shared, "subClassOf"),
        ]
    )


@pytest.mark.parametrize("kind", ["class", "property"])
async def test_graph_children_mode_returns_direct_children_and_counts(
    topology_client, kind
):
    root = iri(kind, "root")
    response = await topology_client.get(
        f"{GRAPH_PATH}/{quote(root, safe='')}", params={"mode": "children"}
    )

    assert response.status_code == 200, response.text
    assert response.json() == {
        "parent_iri": root,
        "children": [
            {
                "iri": iri(kind, "left"),
                "label": "alpha signal",
                "type": kind,
                "child_count": 2,
            },
            {
                "iri": iri(kind, "right"),
                "label": "Zulu signal",
                "type": kind,
                "child_count": 1,
            },
        ],
    }


@pytest.mark.parametrize(
    ("route", "kind"), [("taxonomy", "class"), ("properties", "property")]
)
@pytest.mark.parametrize(
    ("query", "match_names"),
    [
        pytest.param("signal", ("left", "shared", "right"), id="broad"),
        pytest.param("shared signal", ("shared",), id="exact-leaf"),
    ],
)
async def test_search_tree_prunes_siblings_and_counts_unshown_roots(
    topology_client, route, kind, query, match_names
):
    root, left, right, shared = (
        iri(kind, name) for name in ("root", "left", "right", "shared")
    )
    match_iris = [iri(kind, name) for name in match_names]
    response = await topology_client.get(
        f"/{route}/tree/search", params={"query": query}
    )

    assert response.status_code == 200, response.text
    body = response.json()
    assert [match["iri"] for match in body["matches"]] == match_iris
    assert all(match["is_match"] is True for match in body["matches"])
    tree = body["tree"]
    assert tree["root_nodes"] == [root]
    # The unmatched curated class root or visible property root contributes one.
    # The explicitly hidden property root is excluded from the total.
    assert tree["hidden_root_count"] == 1
    assert {
        node_id: (node["children"], node["child_count"])
        for node_id, node in tree["nodes"].items()
    } == {
        root: ([left, right], 2),
        left: ([shared], 2),
        right: ([shared], 1),
        shared: ([], 0),
    }
    for node_id, node in tree["nodes"].items():
        is_match = node_id in match_iris
        assert node["is_match"] is is_match
        assert node["match_field"] == ("label" if is_match else None)


@pytest.mark.parametrize(
    "topology_client",
    [
        pytest.param((("pruned", "hidden-child"), False), id="visible-parent-first"),
        pytest.param((("hidden-child", "pruned"), False), id="hidden-branch-first"),
        pytest.param((("pruned", "hidden-child"), True), id="cycle-in-visible-branch"),
    ],
    indirect=True,
)
async def test_property_search_excludes_matches_with_any_hidden_ancestor(topology_client):
    visible = iri("property", "visible-neighbor")
    mixed = iri("property", "mixed")
    response = await topology_client.get(
        "/properties/tree/search", params={"query": "visibility probe"}
    )

    assert response.status_code == 200, response.text
    body = response.json()
    assert [match["iri"] for match in body["matches"]] == [visible]
    assert body["tree"]["nodes"][visible]["is_match"] is True
    assert mixed not in body["tree"]["nodes"]


async def test_property_tree_lists_visible_roots_and_sorts_children(topology_client):
    root = iri("property", "root")
    roots = await topology_client.get("/properties/tree/data")
    assert roots.status_code == 200, roots.text
    assert [node["id"] for node in roots.json()] == [root, iri("property", "unused")]

    children = await topology_client.get(
        "/properties/tree/data", params={"node_id": root}
    )
    assert children.status_code == 200, children.text
    assert [
        (node["id"], node["text"], node["children"]) for node in children.json()
    ] == [
        (iri("property", "left"), "alpha signal", True),
        (iri("property", "right"), "Zulu signal", True),
    ]


@pytest.mark.parametrize(
    ("parent_override", "ancestors"),
    [
        pytest.param(
            None, [("root", "Main branch"), ("left", "alpha signal")], id="acyclic"
        ),
        pytest.param(("pruned", "pruned"), [], id="self-loop"),
        pytest.param(
            ("root", "left"),
            [("root", "Main branch"), ("left", "alpha signal")],
            id="two-node-loop",
        ),
    ],
)
async def test_property_path_stops_at_repeated_iri(
    topology_client, topology_folio, monkeypatch, parent_override, ancestors
):
    get_property = topology_folio.get_property
    if parent_override is not None:
        child, parent = parent_override
        get_property(iri("property", child)).sub_property_of = [iri("property", parent)]

    expected_path = [*ancestors, ("pruned", "Other child")]
    lookup_count = 0

    def bounded_get_property(property_iri):
        nonlocal lookup_count
        lookup_count += 1
        # Allow one lookup of the repeated node after all unique nodes.
        assert lookup_count <= len(expected_path) + 1, (
            "Property path exceeded lookup budget"
        )
        return get_property(property_iri)

    monkeypatch.setattr(topology_folio, "get_property", bounded_get_property)
    selected = quote(iri("property", "pruned"), safe="")
    response = await topology_client.get(f"/properties/tree/path/{selected}")

    assert response.status_code == 200, response.text
    assert response.json() == {
        "path": [
            {"iri": iri("property", name), "label": label, "id": f"property-{name}"}
            for name, label in expected_path
        ]
    }


@pytest.mark.parametrize(
    ("parents", "expected"),
    [
        pytest.param({}, ("root", "left", "shared"), id="first-parent"),
        pytest.param(
            {"left": ["draft"]}, ("root", "right", "shared"), id="second-parent"
        ),
        pytest.param(
            {"left": ["draft", "root"]},
            ("root", "left", "shared"),
            id="second-grandparent",
        ),
        pytest.param(
            {"left": ["draft"], "right": ["draft"]},
            ("draft", "left", "shared"),
            id="no-visible-root",
        ),
        pytest.param(
            {"left": ["shared"]}, ("root", "right", "shared"), id="cycle-then-root"
        ),
        pytest.param(
            {"left": ["shared"], "right": ["shared"]},
            ("left", "shared"),
            id="cycle-only",
        ),
    ],
)
async def test_class_path_prefers_a_visible_root_and_stops_at_cycles(
    topology_client, topology_folio, monkeypatch, parents, expected
):
    # "pruned" stands in for a draft branch: top level, but not a curated root.
    names = {"draft": "pruned"}
    pruned = topology_folio[iri("class", "pruned")]
    pruned.sub_class_of = ["http://www.w3.org/2002/07/owl#Thing"]
    for child, parent_names in parents.items():
        topology_folio[iri("class", child)].sub_class_of = [
            iri("class", names.get(name, name)) for name in parent_names
        ]
    lookups = 0
    get_class = FOLIO.__getitem__

    def bounded_get_class(folio, item):
        nonlocal lookups
        lookups += 1
        assert lookups <= 30, "Class path exceeded lookup budget"
        return get_class(folio, item)

    monkeypatch.setattr(FOLIO, "__getitem__", bounded_get_class)
    selected = quote(iri("class", "shared"), safe="")
    response = await topology_client.get(f"/taxonomy/tree/path/{selected}")

    assert response.status_code == 200, response.text
    path = [names.get(name, name) for name in expected]
    assert [node["iri"] for node in response.json()["path"]] == [
        iri("class", name) for name in path
    ]
    assert [node["id"] for node in response.json()["path"]] == [
        f"class-{name}" for name in path
    ]


@pytest.mark.parametrize(
    ("path", "identifier", "error"),
    [
        (GRAPH_PATH, "missing-entity", "Entity not found: missing-entity"),
        (
            "/taxonomy/tree/path",
            iri("property", "root"),
            f"Class not found for identifier: {iri('property', 'root')}",
        ),
        (
            "/properties/tree/path",
            iri("class", "root"),
            f"Property not found for identifier: {iri('class', 'root')}",
        ),
    ],
    ids=["unknown-entity", "property-as-class", "class-as-property"],
)
async def test_unknown_or_wrong_type_iri_returns_json_404(
    topology_client, path, identifier, error
):
    response = await topology_client.get(f"{path}/{quote(identifier, safe='')}")

    assert response.status_code == 404, response.text
    assert response.json() == {"error": error, "detail": error}
