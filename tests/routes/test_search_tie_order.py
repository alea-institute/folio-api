"""Identical searches return identical results, equal scores included."""

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

from folio_api.folio_compat import _label_rank
from folio_api.routes import search


@pytest.fixture(scope="module")
def client(_booted_app):
    """The real routes and ontology, without the shared client's rate limiter."""
    app = FastAPI()
    app.state = _booted_app.state
    app.include_router(search.router)
    return TestClient(app)


@pytest.mark.parametrize("route", ["label", "definition"])
@pytest.mark.parametrize(
    "query",
    ["Quebec", "law", "contract", "court", "agreement", "in", "a person", "industry"],
)
def test_repeating_a_search_returns_the_same_results(client, route, query):
    answers = [
        client.get(f"/search/{route}", params={"query": query}).json()["results"]
        for _ in range(8)
    ]
    assert answers[0]
    assert len(answers[0]) <= 10
    assert all(answer == answers[0] for answer in answers)


@pytest.mark.parametrize("route", ["label", "definition"])
def test_scores_stay_those_of_the_ontology_search(client, folio, route):
    results = client.get(f"/search/{route}", params={"query": "lease"}).json()[
        "results"
    ]
    expected = getattr(folio, f"search_by_{route}")("lease")
    assert [score for _, score in results] == [score for _, score in expected]
    order = [
        (
            -score,
            _label_rank(entity["label"], ["lease"]),
            entity["label"],
            entity["iri"],
        )
        for entity, score in results
    ]
    assert order == sorted(order)


@pytest.mark.parametrize(
    ("query", "first"),
    [
        ("Divorce", "Divorce"),
        ("Motion to Lift Stay", "Motion to Lift Stay"),
        ("Bankruptcy", "Bankruptcy and Financial Restructuring Practice"),
        ("training", "Training Data"),
    ],
)
def test_a_class_named_for_the_query_precedes_those_that_share_an_alternative_label(
    client, query, first
):
    results = client.get("/search/label", params={"query": query}).json()["results"]
    assert results[0][0]["label"] == first
    tied = [entity["label"] for entity, score in results if score == results[0][1]]
    assert len(tied) > 1
