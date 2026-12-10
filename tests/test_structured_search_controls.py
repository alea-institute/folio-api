"""HTTP boundary coverage for the structured search routes."""

import httpx
import pytest
import pytest_asyncio
from fastapi import FastAPI
from folio import OWLClass, OWLObjectProperty

from folio_api.routes.search import router


CONCEPT = OWLClass(iri="https://example.invalid/concept", label="Contract")
PROPERTY = OWLObjectProperty(iri="https://example.invalid/property", label="drafted")
MODES = ["substring", "exact", "regex", "fuzzy"]

pytestmark = pytest.mark.asyncio


class RecordingGraph:
    def __init__(self):
        self.calls = []

    def query(self, **filters):
        self.calls.append(("query", filters))
        return [CONCEPT]

    def query_properties(self, **filters):
        self.calls.append(("query_properties", filters))
        return [PROPERTY]


@pytest_asyncio.fixture
async def search():
    graph = RecordingGraph()
    app = FastAPI()
    app.state.folio = graph
    app.include_router(router)
    async with httpx.AsyncClient(
        transport=httpx.ASGITransport(app=app), base_url="http://testserver"
    ) as client:
        yield client, graph


@pytest.mark.parametrize("route", ["query", "query_properties"])
@pytest.mark.parametrize(
    "parameter, value, error_type",
    [
        ("match_mode", "unknown", "literal_error"),
        ("limit", "0", "greater_than_equal"),
        ("limit", "-1", "greater_than_equal"),
    ],
)
async def test_invalid_controls_are_rejected_before_graph(
    search, route, parameter, value, error_type
):
    client, graph = search
    response = await client.get(f"/search/{route}", params={parameter: value})

    assert response.status_code == 422, response.text
    (error,) = response.json()["detail"]
    assert error["loc"] == ["query", parameter]
    assert error["type"] == error_type
    assert error["input"] == value
    assert error["msg"]
    assert graph.calls == []


@pytest.mark.parametrize("route", ["query", "query_properties"])
async def test_default_controls_reach_graph(search, route):
    client, graph = search
    response = await client.get(f"/search/{route}")

    assert response.status_code == 200, response.text
    ((method, filters),) = graph.calls
    assert method == route
    assert filters["match_mode"] == "substring"
    assert filters["limit"] == 20


@pytest.mark.parametrize("mode", MODES)
async def test_concept_filters_and_valid_controls_reach_graph(search, mode):
    client, graph = search
    filters = {
        "label": "Contract",
        "definition": "Binding agreement",
        "alt_label": "Agreement",
        "example": "Lease",
        "any_text": "agreement",
        "branch": "AREA_OF_LAW",
        "parent_iri": "https://example.invalid/parent",
        "has_children": False,
        "deprecated": True,
        "country": "US",
        "match_mode": mode,
        "limit": 1,
    }

    response = await client.get("/search/query", params=filters)

    assert response.status_code == 200, response.text
    assert graph.calls == [("query", filters)]
    assert response.json() == {
        "classes": [CONCEPT.model_dump(mode="json")],
        "properties": [],
    }


@pytest.mark.parametrize("mode", MODES)
async def test_property_filters_and_valid_controls_reach_graph(search, mode):
    client, graph = search
    filters = {
        "label": "drafted",
        "definition": "Authored",
        "domain_iri": "https://example.invalid/domain",
        "range_iri": "https://example.invalid/range",
        "has_inverse": False,
        "match_mode": mode,
        "limit": 1,
    }

    response = await client.get("/search/query_properties", params=filters)

    assert response.status_code == 200, response.text
    assert graph.calls == [("query_properties", filters)]
    assert response.json() == {"properties": [PROPERTY.model_dump(mode="json")]}
