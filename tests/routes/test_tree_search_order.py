"""Tree search orders equal labels by IRI and looks each ancestor up once."""

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient
from folio import FOLIO

from folio_api.ontologies import OntologyEntry, OntologyRegistry
from folio_api.routes import taxonomy

BASE = "https://example.invalid/twins/"
ROOT = f"{BASE}root"
TWINS = [f"{BASE}twin-{number}" for number in range(12)]
LEAVES = [f"{BASE}leaf-{number}" for number in range(12)]


def _owl_class(iri, label, parent):
    return (
        f'<owl:Class rdf:about="{iri}"><rdfs:label>{label}</rdfs:label>'
        f'<rdfs:subClassOf rdf:resource="{parent}"/></owl:Class>'
    )


@pytest.fixture
def twins(monkeypatch):
    """One root over twelve same-named parents, each with a same-named leaf."""
    owl = (
        '<rdf:RDF xmlns:rdf="http://www.w3.org/1999/02/22-rdf-syntax-ns#"'
        ' xmlns:rdfs="http://www.w3.org/2000/01/rdf-schema#"'
        ' xmlns:owl="http://www.w3.org/2002/07/owl#">'
        + _owl_class(ROOT, "Main branch", "http://www.w3.org/2002/07/owl#Thing")
        + "".join(_owl_class(iri, "Twin", ROOT) for iri in reversed(TWINS))
        + "".join(
            _owl_class(leaf, "Signal", twin)
            for leaf, twin in reversed(list(zip(LEAVES, TWINS)))
        )
        + "</rdf:RDF>"
    )
    monkeypatch.setattr(FOLIO, "load_owl", staticmethod(lambda **_: owl))
    return FOLIO(use_cache=False)


@pytest.fixture
def twins_client(twins):
    entry = OntologyEntry(
        key="folio",
        folio=twins,
        iri_base=BASE,
        root_class_iris=(ROOT,),
        hidden_root_property_iris=frozenset(),
        property_children={},
    )
    app = FastAPI()
    app.state.ontologies = OntologyRegistry(entry, enabled=False)
    app.include_router(taxonomy.router)
    return TestClient(app)


def _tree(client, query):
    response = client.get("/taxonomy/tree/search", params={"query": query})
    assert response.status_code == 200, response.text
    return response.json()["tree"]


def test_equal_labels_follow_iri_order(twins_client):
    tree = _tree(twins_client, "signal")
    assert tree["root_nodes"] == [ROOT]
    assert tree["nodes"][ROOT]["children"] == sorted(TWINS)
    assert list(tree["nodes"]) == [ROOT, *sorted(LEAVES), *sorted(TWINS)]


def test_every_list_is_ordered_in_the_real_ontology(client, folio):
    tree = _tree(client, "co")

    def order(iri):
        return ((folio[iri].label or "Unnamed Class").lower(), iri)

    for siblings in [
        tree["root_nodes"],
        *(node["children"] for node in tree["nodes"].values()),
    ]:
        assert siblings == sorted(siblings, key=order)


def test_each_ancestor_is_looked_up_once(twins_client, monkeypatch):
    lookups = []
    lookup = FOLIO.__getitem__

    def count(self, key):
        lookups.append(key)
        return lookup(self, key)

    monkeypatch.setattr(FOLIO, "__getitem__", count)
    _tree(twins_client, "signal")

    # Twelve parents and the root, plus the root again for the hidden-root count.
    assert sorted(lookups) == sorted([*TWINS, ROOT, ROOT])
