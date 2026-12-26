"""Controlled inputs at collection; real API/MCP startup once per session."""

import pytest
from fastapi.testclient import TestClient

from tests.support import isolated_environment


def pytest_configure(config):
    """Fixtures run too late to protect application imports during collection."""
    isolation = isolated_environment()
    config._folio_test_environment = isolation.__enter__()
    config.add_cleanup(lambda: isolation.__exit__(None, None, None))


@pytest.fixture(scope="session", autouse=True)
def _test_environment(request):
    environment = request.config._folio_test_environment
    yield environment
    # The app fixture depends on this one, so its lifespan has already exited.
    # Report late attempts as a pytest teardown error, as well as at cleanup.
    environment.assert_clean()


@pytest.fixture(scope="session")
def started_client(_test_environment):
    """Requests needing the app's running lifespan (the MCP session manager) must use this client."""
    from folio_api.api import app

    with TestClient(app) as started:
        started.portal.call(app.state.ontologies.wait_until_settled)
        yield started


@pytest.fixture(scope="session")
def _booted_app(started_client):
    """Start the FastAPI app once per test session so the lifespan
    loads the FOLIO ontology and builds the property_children reverse
    index. Returns the live app instance.
    """
    return started_client.app


@pytest.fixture
def client(started_client):
    """Function-scoped TestClient bound to the already-booted app.

    It shares the started client's event loop, as all requests to a server do. A
    client with a loop of its own can wait forever for the rate limiter: the lock
    is an ``asyncio.Lock``, and releasing it on one loop does not wake another.
    """
    client = TestClient(started_client.app)
    client.portal = started_client.portal
    return client


@pytest.fixture(scope="session")
def folio(_booted_app):
    """Real FOLIO ontology instance (loaded by the app's lifespan)."""
    return _booted_app.state.folio


@pytest.fixture(scope="session")
def property_children(_booted_app):
    """Reverse index `{parent_iri: [child_property, ...]}` built at startup."""
    return _booted_app.state.property_children
