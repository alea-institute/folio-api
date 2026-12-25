"""`/search/query` accepts every branch name that `/taxonomy/branches` lists."""

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient
from folio import FOLIO_TYPE_IRIS, FOLIOTypes

from folio_api.routes import search, taxonomy
from folio_api.structured_query import BRANCH_NAMES


@pytest.fixture(scope="module")
def client(_booted_app):
    """The real routes and ontology, without the shared client's rate limiter."""
    app = FastAPI()
    app.state = _booted_app.state
    app.include_router(taxonomy.router)
    app.include_router(search.router)
    return TestClient(app)


def _iris(client, branch, **params):
    response = client.get(
        "/search/query", params={"branch": branch, "limit": 20000, **params}
    )
    assert response.status_code == 200, response.text
    return [item["iri"] for item in response.json()["classes"]]


def test_every_listed_branch_filters_the_query(client, folio):
    listed = client.get("/taxonomy/branches").json()
    assert set(listed) == set(BRANCH_NAMES)
    for name in listed:
        root = FOLIO_TYPE_IRIS[FOLIOTypes[BRANCH_NAMES[name]]]
        children = {
            iri for iri in folio[root].parent_class_of if not folio[iri].deprecated
        }
        assert children <= set(_iris(client, name)), name


@pytest.mark.parametrize("name", ["areas_of_law", "Areas_Of_Law", "AREA_OF_LAW"])
@pytest.mark.parametrize("match_mode", ["substring", "fuzzy"])
def test_listed_name_selects_the_documented_branch(client, name, match_mode):
    expected = _iris(client, "Area of Law", label="tax", match_mode=match_mode)
    assert expected
    assert _iris(client, name, label="tax", match_mode=match_mode) == expected


def test_unknown_branch_still_matches_nothing(client):
    assert _iris(client, "nope") == []
