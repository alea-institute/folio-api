"""`GET /{id}` describes a property completely and keeps every class-shaped field."""

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient
from folio import OWLClass

from folio_api.routes import root

DRAFTED = "R6qohvM786wjw0MNQJg9Dq"
LESSOR = "R8pNPutX0TN6DlEqkyZuxSw"
PROPERTY_ONLY = ["sub_property_of", "domain", "range", "inverse_of"]


@pytest.fixture(scope="module")
def client(_booted_app):
    """The real route and ontology, without the shared client's rate limiter."""
    app = FastAPI()
    app.state = _booted_app.state
    app.include_router(root.router)
    return TestClient(app)


def test_property_json_carries_its_relationships(client, folio):
    prop = folio.get_property(DRAFTED)
    assert prop.domain and prop.range

    body = client.get(f"/{DRAFTED}").json()

    assert {name: body.get(name) for name in PROPERTY_ONLY} == {
        name: getattr(prop, name) for name in PROPERTY_ONLY
    }


def test_every_property_matches_the_ontology(client, folio):
    for prop in folio.object_properties:
        entity = root.describe_entity(prop).model_dump()
        assert prop.model_dump().items() <= entity.items()


def test_property_json_keeps_the_class_shaped_fields(client, folio):
    prop = folio.get_property(DRAFTED)
    before = OWLClass(
        **{k: v for k, v in prop.model_dump().items() if k in OWLClass.model_fields}
    ).model_dump(mode="json")

    body = client.get(f"/{DRAFTED}").json()

    assert before.items() <= body.items()
    assert list(body)[: len(before)] == list(before)


def test_class_json_gains_nothing(client, folio):
    response = client.get(f"/{LESSOR}")
    assert response.json() == folio[LESSOR].model_dump(mode="json")


def test_schema_documents_both_shapes(client):
    schema = client.get("/openapi.json").json()
    content = schema["paths"]["/{iri}"]["get"]["responses"]["200"]["content"]
    shapes = content["application/json"]["schema"]["anyOf"]
    names = {shape["$ref"].rsplit("/", 1)[-1] for shape in shapes}
    assert names == {"OWLClass", "OWLPropertyEntity"}
