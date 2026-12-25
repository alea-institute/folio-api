"""A class with several parents appears once in a branch, at its first position."""

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient
from folio import FOLIO

from folio_api.folio_compat import unique_classes
from folio_api.routes import search, taxonomy

BRANCH_ROUTES = sorted(
    route.path
    for route in taxonomy.router.routes
    if "max_depth" in {param.name for param in route.dependant.query_params}
    and "{" not in route.path
    and "/tree" not in route.path
)
LLM_ROUTES = sorted(
    route.path
    for route in search.router.routes
    if "max_depth" in {param.name for param in route.dependant.query_params}
)


@pytest.fixture(scope="module")
def client(_booted_app):
    """The real routes and ontology, without the shared client's rate limiter."""
    app = FastAPI()
    app.state = _booted_app.state
    app.include_router(taxonomy.router)
    app.include_router(search.router)
    return TestClient(app)


def test_every_branch_route_is_covered():
    assert len(BRANCH_ROUTES) == 23
    assert len(LLM_ROUTES) == 19


@pytest.mark.parametrize("path", BRANCH_ROUTES)
def test_deep_branch_lists_each_class_once(client, path):
    response = client.get(path, params={"max_depth": 16})
    assert response.status_code == 200, response.text
    iris = [item["iri"] for item in response.json()["classes"]]
    assert iris
    assert len(iris) == len(set(iris))


@pytest.mark.parametrize("max_depth", [1, 2, 16])
def test_branch_keeps_every_class_in_first_seen_order(client, folio, max_depth):
    repeated = [c.iri for c in folio.get_document_artifacts(max_depth=max_depth)]
    response = client.get(
        "/taxonomy/document_artifact", params={"max_depth": max_depth}
    )
    iris = [item["iri"] for item in response.json()["classes"]]
    assert iris == list(dict.fromkeys(repeated))
    if max_depth == 16:
        assert len(repeated) > len(iris)


@pytest.mark.parametrize("path", LLM_ROUTES)
def test_llm_search_sends_each_candidate_once(client, folio, monkeypatch, path):
    candidates = []

    async def record(self, query, search_set, **_):
        candidates.extend(search_set)
        return []

    monkeypatch.setattr(folio, "llm", object())  # stands in for a configured provider
    monkeypatch.setattr(FOLIO, "search_by_llm", record)
    response = client.get(path, params={"query": "tenant", "max_depth": 16})
    assert response.status_code == 200, response.text
    iris = [owl_class.iri for owl_class in candidates]
    assert iris
    assert len(iris) == len(set(iris))


def test_unique_classes_keeps_the_first_occurrence(folio):
    first, second, third = folio.classes[:3]
    assert unique_classes([second, first, second, third, first]) == [
        second,
        first,
        third,
    ]
