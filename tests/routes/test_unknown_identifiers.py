"""A fragment of an identifier is unknown; it must not return an arbitrary entity."""

from urllib.parse import quote

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

from folio_api.routes import properties, root, taxonomy

LESSOR = "R8pNPutX0TN6DlEqkyZuxSw"
LOCATED_IN = "http://www.w3.org/2000/01/rdf-schema#locatedIn"

JSON_LOOKUPS = [
    "/{}",
    "/taxonomy/tree/node/{}",
    "/taxonomy/tree/path/{}",
    "/properties/tree/node/{}",
    "/properties/tree/path/{}",
]


@pytest.fixture(scope="module")
def client(_booted_app):
    """The real routes and ontology, without the shared client's rate limiter."""
    app = FastAPI()
    app.state = _booted_app.state
    app.include_router(taxonomy.router)
    app.include_router(properties.router)
    app.include_router(root.router)
    return TestClient(app)


@pytest.mark.parametrize("lookup", JSON_LOOKUPS)
@pytest.mark.parametrize(
    "fragment", ["a", "w", "Sw", LESSOR[1:], "vedIn", "ocatedIn"]
)
def test_fragments_are_not_found(client, lookup, fragment):
    response = client.get(lookup.format(fragment))
    assert response.status_code == 404, response.text


@pytest.mark.parametrize("suffix", ["markdown", "jsonld", "xml", "html"])
def test_fragments_are_not_found_in_any_format(client, suffix):
    assert client.get(f"/{LESSOR[1:]}/{suffix}").status_code == 404


@pytest.mark.parametrize("route", ["taxonomy", "properties"])
def test_empty_identifier_is_not_found(client, route):
    assert client.get(f"/{route}/tree/node/").status_code == 404


def test_a_fragment_has_no_children_in_the_tree(client):
    response = client.get("/taxonomy/tree/data", params={"node_id": "w"})
    assert response.status_code == 200
    assert response.json() == []


@pytest.mark.parametrize(
    "value",
    [
        LESSOR,
        f"folio:{LESSOR}",
        f"https://folio.openlegalstandard.org/{LESSOR}",
        f"https://soli.openlegalstandard.org/{LESSOR}",
        f"http://lmss.sali.org/{LESSOR}",
        f"folio.openlegalstandard.org/{LESSOR}",
        f"openlegalstandard.org/{LESSOR}",
        f"view-source:https://folio.openlegalstandard.org/{LESSOR}",
    ],
)
def test_whole_identifiers_still_resolve(client, value):
    response = client.get("/taxonomy/tree/path/" + quote(value, safe=""))
    assert response.status_code == 200, response.text
    assert response.json()["path"][-1]["id"] == LESSOR


@pytest.mark.parametrize("value", [LOCATED_IN, "rdf-schema#locatedIn", "locatedIn"])
def test_other_vocabularies_still_resolve(client, value):
    response = client.get("/properties/tree/node/" + quote(value, safe=""))
    assert response.status_code == 200, response.text
    assert response.json()["iri"] == LOCATED_IN


@pytest.mark.parametrize("value", ["rdf-schema#locatedIn", "locatedIn"])
def test_other_vocabularies_still_resolve_at_the_root(client, value):
    response = client.get("/" + quote(value, safe=""))
    assert response.status_code == 200, response.text
    assert response.json()["iri"] == LOCATED_IN
