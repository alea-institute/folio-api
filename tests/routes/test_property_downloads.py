"""A property's downloads hold its other names and its examples, as a class's do."""

from xml.etree import ElementTree

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

from folio_api.routes import root

BASE = "https://folio.openlegalstandard.org/"
SKOS = "{http://www.w3.org/2004/02/skos/core#}"


@pytest.fixture(scope="module")
def fetch(_booted_app):
    """The real routes and ontology, without the shared client's rate limiter."""
    app = FastAPI()
    app.state = _booted_app.state
    app.include_router(root.router)
    client = TestClient(app)

    def fetch(prop, form):
        response = client.get(f"/{prop.iri.removeprefix(BASE)}/{form}")
        assert response.status_code == 200
        return response

    return fetch


@pytest.fixture(scope="module")
def named(folio):
    properties = [
        prop
        for prop in folio.object_properties
        if prop.iri.startswith(BASE)
        and (prop.preferred_label or prop.alternative_labels or prop.examples)
    ]
    assert any(prop.preferred_label for prop in properties)
    assert any(prop.alternative_labels for prop in properties)
    assert any(prop.examples for prop in properties)
    return properties


def test_jsonld_holds_every_name_and_example(fetch, named):
    for prop in named:
        document = fetch(prop, "jsonld").json()
        assert document["@context"]["skos"] == SKOS.strip("{}")
        assert document.get("skos:prefLabel") == prop.preferred_label
        assert document.get("skos:altLabel", []) == prop.alternative_labels
        assert document.get("skos:example", []) == prop.examples


def test_xml_holds_every_name_and_example(fetch, named):
    for prop in named:
        document = ElementTree.fromstring(fetch(prop, "xml").content)
        for tag, texts in (
            ("prefLabel", [prop.preferred_label] if prop.preferred_label else []),
            ("altLabel", prop.alternative_labels),
            ("example", prop.examples),
        ):
            found = [element.text for element in document.iter(f"{SKOS}{tag}")]
            assert found == texts, (prop.label, tag)


def test_markdown_lists_each_name_once_without_its_prefix(fetch, named):
    for prop in named:
        lines = fetch(prop, "markdown").text.splitlines()
        for name in prop.alternative_labels:
            assert lines.count(f"- {name.removeprefix('folio:')}") >= 1, prop.label
        if prop.preferred_label:
            preferred = prop.preferred_label.removeprefix("folio:")
            assert f"**Preferred Label:** {preferred}" in lines
    (observed,) = [prop for prop in named if prop.label == "folio:observed"]
    assert {"watched", "folio:watched"} <= set(observed.alternative_labels)
    assert fetch(observed, "markdown").text.splitlines().count("- watched") == 1
