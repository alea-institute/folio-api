"""Search requests the server cannot answer get a clear 4xx/503, never a bare 500."""

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient
from folio import FOLIO

from folio_api.routes import search

LLM_ROUTES = sorted(
    route.path
    for route in search.router.routes
    if "/llm/" in route.path and not route.path.endswith("/expanded")
)


@pytest.fixture(scope="module")
def client(_booted_app):
    """The real routes and ontology, without the shared client's rate limiter."""
    app = FastAPI()
    app.state = _booted_app.state
    app.include_router(search.router)
    return TestClient(app, raise_server_exceptions=False)


@pytest.mark.parametrize(
    "route, parameters",
    [
        (
            "query",
            ["label", "definition", "alt_label", "example", "any_text", "country"],
        ),
        ("query_properties", ["label", "definition"]),
    ],
)
@pytest.mark.parametrize("pattern", ["(", "[a-", "*", "a{99999999999999999999}"])
def test_invalid_regex_names_the_parameter(client, route, parameters, pattern):
    for parameter in parameters:
        response = client.get(
            f"/search/{route}", params={parameter: pattern, "match_mode": "regex"}
        )
        assert response.status_code == 422, response.text
        (error,) = response.json()["detail"]
        assert error["loc"] == ["query", parameter]
        assert error["input"] == pattern
        assert "not a valid regular expression" in error["msg"]


@pytest.mark.parametrize("route", ["query", "query_properties"])
def test_valid_regex_and_literal_modes_still_answer(client, route):
    for params in (
        {"label": "^d.*ed$", "match_mode": "regex"},
        {"label": "(", "match_mode": "substring"},
        {"label": "(", "match_mode": "exact"},
        {"match_mode": "regex"},
    ):
        response = client.get(f"/search/{route}", params=params)
        assert response.status_code == 200, response.text


def test_every_semantic_route_is_covered():
    assert len(LLM_ROUTES) == 19


@pytest.mark.parametrize("path", LLM_ROUTES)
def test_semantic_search_without_an_llm_is_unavailable(client, path):
    assert client.app.state.folio.llm is None
    response = client.get(path, params={"query": "my landlord will not fix the heat"})
    assert response.status_code == 503, response.text
    assert response.json() == {"detail": search.LLM_UNAVAILABLE_DETAIL}


@pytest.mark.parametrize("path", LLM_ROUTES)
@pytest.mark.parametrize("query", ["a", "a" * 1025])
def test_query_outside_the_length_limits_stays_an_empty_result(client, path, query):
    response = client.get(path, params={"query": query})
    assert response.status_code == 200, response.text
    assert response.json() == {"results": []}


@pytest.mark.parametrize("path", LLM_ROUTES)
def test_semantic_search_with_an_llm_reaches_it(client, monkeypatch, path):
    async def answer(self, query, search_set, **_):
        return [(search_set[0], 9)]

    monkeypatch.setattr(client.app.state.folio, "llm", object())
    monkeypatch.setattr(FOLIO, "search_by_llm", answer)
    response = client.get(path, params={"query": "tenant"})
    assert response.status_code == 200, response.text
    assert response.json()["results"][0][1] == 9


class FailingLLM:
    """A provider that is configured but cannot answer: outage, quota, bad key."""

    async def json_async(self, *_, **__):
        raise ConnectionError("provider secret-internal-host refused the request")


@pytest.mark.parametrize("path", LLM_ROUTES)
def test_semantic_search_whose_provider_fails_is_unavailable(client, monkeypatch, path):
    monkeypatch.setattr(client.app.state.folio, "llm", FailingLLM())
    response = client.get(path, params={"query": "tenant"})
    assert response.status_code == 503, response.text
    assert response.json() == {
        "detail": "The AI search provider did not answer. Try again later, "
        "or use /search/label or /search/prefix instead."
    }


def test_other_errors_in_a_semantic_route_are_not_hidden(client, monkeypatch):
    async def broken(self, *_, **__):
        raise KeyError("a defect, not an outage")

    monkeypatch.setattr(client.app.state.folio, "llm", object())
    monkeypatch.setattr(FOLIO, "search_by_llm", broken)
    response = client.get(LLM_ROUTES[0], params={"query": "tenant"})
    assert response.status_code == 500


def test_expanded_search_still_falls_back_without_an_llm(client):
    response = client.get("/search/llm/expanded", params={"query": "tenant"})
    assert response.status_code == 200, response.text
    assert response.json()["expansion_source"] == "none"
    assert response.json()["results"]


def test_only_the_503_is_new_in_the_openapi_document(client):
    paths = client.get("/openapi.json").json()["paths"]
    for path in LLM_ROUTES:
        operation = paths[path]["get"]
        assert set(operation["responses"]) == {"200", "422", "503"}
        assert [param["name"] for param in operation["parameters"]] == [
            "query",
            "max_depth",
        ]
