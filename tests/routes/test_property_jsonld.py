"""Property JSON-LD relates entities by IRI, as the class document does."""

import pytest

BASE = "https://folio.openlegalstandard.org/"
OBSERVED = f"{BASE}R1us3pQhG9zkEb39dZHByB"
RELATIONS = {
    "rdfs:subPropertyOf": "sub_property_of",
    "rdfs:domain": "domain",
    "rdfs:range": "range",
    "owl:inverseOf": "inverse_of",
}


@pytest.fixture
def document(client):
    response = client.get(f"/{OBSERVED.removeprefix(BASE)}/jsonld")
    assert response.status_code == 200
    return response.json()


def test_relations_are_declared_as_links(document):
    """A plain string is text to a linked-data reader unless the context types it."""
    for relation in RELATIONS:
        assert document["@context"].get(relation) == {"@type": "@id"}, relation


def test_the_relations_themselves_are_unchanged(document, folio):
    prop = folio.get_property(OBSERVED)
    assert prop.domain and prop.range
    for relation, field in RELATIONS.items():
        assert document.get(relation, []) == (getattr(prop, field) or [])
