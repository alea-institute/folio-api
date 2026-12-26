"""Property Markdown has a heading only where text follows it."""

import re

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

from folio_api.routes import root
from folio_api.routes.root import OWL_TOP_OBJECT_PROPERTY

BASE = "https://folio.openlegalstandard.org/"
HEADING = "## Parent Properties"


@pytest.fixture(scope="module")
def documents(_booted_app, folio):
    """Every FOLIO property with its Markdown, without the shared rate limiter."""
    app = FastAPI()
    app.state = _booted_app.state
    app.include_router(root.router)
    client = TestClient(app)
    return [
        (prop, client.get(f"/{prop.iri.removeprefix(BASE)}/markdown").text)
        for prop in folio.object_properties
        if prop.iri.startswith(BASE)
    ]


def test_no_section_is_empty(documents):
    empty = {
        prop.label: headings
        for prop, text in documents
        if (headings := re.findall(r"^(## .*)\n+(?=## |\Z)", text, re.MULTILINE))
    }
    assert not empty


def test_only_properties_with_a_parent_have_the_section(documents):
    parents = {
        prop.iri: set(prop.sub_property_of) - {OWL_TOP_OBJECT_PROPERTY}
        for prop, _ in documents
    }
    assert any(parents.values()) and not all(parents.values())
    for prop, text in documents:
        assert (HEADING in text) == bool(parents[prop.iri]), prop.label
