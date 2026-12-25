"""The health route answers in its documented shape, whatever the ontology holds."""

from types import SimpleNamespace

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

from folio_api.routes import info


class Ontology(SimpleNamespace):
    """The parts of FOLIO that the health route reads."""

    def __len__(self):
        return self.classes


def health(**changes):
    app = FastAPI()
    app.include_router(info.router)
    app.state.folio = Ontology(
        **{
            "classes": 2,
            "object_properties": [],
            "title": "Title",
            "description": "Description",
            "source_type": "github",
            "http_url": None,
            "github_repo_owner": "owner",
            "github_repo_name": "name",
            "github_repo_branch": "branch",
            **changes,
        }
    )
    return TestClient(app, raise_server_exceptions=False).get("/info/health")


def test_a_loaded_ontology_is_healthy():
    response = health()
    assert response.status_code == 200
    assert response.json()["status"] == "healthy"
    assert response.json()["folio_graph"]["num_classes"] == 2


def test_an_ontology_without_classes_is_unhealthy():
    """FOLIO.refresh() empties the graph before it loads, and may then fail."""
    response = health(classes=0, title=None, description=None)
    assert response.status_code == 503
    assert response.json() == {"status": "unhealthy", "folio_graph": None}


@pytest.mark.parametrize("field", ["title", "description"])
def test_missing_ontology_metadata_does_not_fail_the_check(field):
    response = health(**{field: None})
    assert response.status_code == 200
    assert response.json()["folio_graph"][field] == ""
