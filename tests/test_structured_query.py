"""Batched fuzzy matching must select exactly what FOLIO.query selects."""

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient
from folio import FOLIO

from folio_api.routes import search


@pytest.fixture(scope="module")
def client(_booted_app):
    """The real routes and ontology, without the shared client's rate limiter."""
    app = FastAPI()
    app.state = _booted_app.state
    app.include_router(search.router)
    return TestClient(app)


@pytest.mark.parametrize(
    "filters",
    [
        {"label": "lessor"},
        {"label": "Landlrod Tenent", "limit": 200},
        {"definition": "obligatoin to pay rent", "limit": 60},
        {"alt_label": "BAILLEUR", "limit": 60},
        {"example": "lease agreement", "limit": 60},
        {"any_text": "zzzzqq"},
        {"any_text": "straße"},
        {"any_text": "İstanbul"},
        {"any_text": ""},
        {"label": ""},
        {"label": "a very long label " * 20},
        {"label": "contract", "definition": "breach", "limit": 60},
        {"label": "law", "branch": "AREA_OF_LAW", "limit": 60},
        {"label": "law", "branch": "nope"},
        {"any_text": "zz", "has_children": True, "limit": 60},
        {"any_text": "zz", "has_children": False, "limit": 60},
        {"label": "court", "country": "canada", "limit": 60},
        {"label": "party", "parent_iri": "R8CdMpOM0RmyrgCCvbpiLS0", "limit": 60},
        {"label": "deprecated", "deprecated": True, "limit": 60},
        {"label": "deprecated", "limit": 60},
    ],
    ids=str,
)
def test_same_classes_in_the_same_order_as_the_library(client, folio, filters):
    expected = folio.query(match_mode="fuzzy", **filters)
    response = client.get("/search/query", params={"match_mode": "fuzzy", **filters})
    assert response.status_code == 200, response.text
    assert [item["iri"] for item in response.json()["classes"]] == [
        owl_class.iri for owl_class in expected
    ]


def test_scarce_matches_do_not_score_fields_one_by_one(client, monkeypatch):
    def refuse(self, **_):
        raise AssertionError("FOLIO.query scores each field in a separate call")

    monkeypatch.setattr(FOLIO, "query", refuse)
    response = client.get(
        "/search/query", params={"any_text": "zzzzqq", "match_mode": "fuzzy"}
    )
    assert response.status_code == 200, response.text
