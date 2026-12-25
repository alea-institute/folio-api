"""The graph accepts an IRI's last segment, as its documentation says."""

from urllib.parse import quote

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

from folio_api.routes import explore


@pytest.fixture(scope="module")
def graph(_booted_app):
    app = FastAPI()
    app.state = _booted_app.state
    app.include_router(explore.router)
    client = TestClient(app)
    return lambda identifier: client.get(
        f"/explore/api/entity-graph/{quote(identifier, safe='')}"
    )


def test_every_property_opens_by_its_last_segment(graph, _booted_app):
    properties = _booted_app.state.folio.object_properties
    lost = []
    for prop in properties:
        response = graph(prop.iri.rsplit("/", 1)[-1])
        if (
            response.status_code != 200
            or response.json()["selected"]["iri"] != prop.iri
        ):
            lost.append(prop.iri)
    assert lost == []


@pytest.mark.parametrize("identifier", ["RNoSuchEntry", "a", "before2"])
def test_an_unknown_identifier_still_finds_nothing(graph, identifier):
    assert graph(identifier).status_code == 404
