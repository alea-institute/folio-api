"""Each example in the API documentation is something the API answers."""

import json
import re

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

from folio_api.rate_limit import DEFAULT_TIERS, RateLimitConfig

IRI_BASE = "https://folio.openlegalstandard.org/"
# Reserved benchmark addresses keep these requests out of other tests' rate bucket.
HEADERS = {"X-Forwarded-For": "198.19.7.18"}


@pytest.fixture(scope="module")
def document(started_client):
    return started_client.get("/openapi.json", headers=HEADERS).json()


@pytest.fixture(scope="module")
def client(_booted_app):
    """The app's routes without its rate limiter, which other tests share."""
    app = FastAPI()
    app.state = _booted_app.state
    app.router.routes = list(_booted_app.router.routes)
    return TestClient(app)


def walk(value):
    yield value
    children = value.values() if isinstance(value, dict) else value
    if isinstance(value, (dict, list)):
        for child in children:
            yield from walk(child)


def described_entities(document):
    """Every entity in an example, and in the JSON that descriptions quote."""
    found = [n for n in walk(document) if isinstance(n, dict) and isinstance(n.get("iri"), str)]
    for node in walk(document):
        text = node.get("description") if isinstance(node, dict) else None
        if isinstance(text, str):
            for quoted in re.findall(r'\{\s*"iri": [^{}]*\}', text):
                found.append(json.loads(re.sub(r",\s*\.\.\.", "", quoted)))
    return found


def test_example_entities_are_live_answers(document, client):
    entities = described_entities(document)
    assert len(entities) >= 9
    for entity in entities:
        response = client.get("/" + entity["iri"].removeprefix(IRI_BASE))
        assert response.status_code == 200, entity
        live = response.json()
        assert entity == {field: live.get(field) for field in entity}


def test_markdown_example_is_the_live_answer(document, client):
    answers = document["paths"]["/{iri}/markdown"]["get"]["responses"]
    example = answers["200"]["content"]["text/markdown"]["example"]
    assert example == client.get("/R8pNPutX0TN6DlEqkyZuxSw/markdown").text


def test_health_examples_are_the_live_answer(document, client):
    live = client.get("/info/health").json()
    # The deployed branch is a setting; the suite reads a pinned commit.
    live["folio_graph"].pop("github_repo_branch")
    answers = document["paths"]["/info/health"]["get"]["responses"]
    example = answers["200"]["content"]["application/json"]["example"]
    for field, value in live["folio_graph"].items():
        # FastAPI drops nulls from an example.
        assert example["folio_graph"].get(field) == value
        for shown in document["components"]["schemas"]["FOLIOGraphInfo"]["properties"][field].get(
            "examples", []
        ):
            assert shown == value


def required_parameters(document):
    for path, operations in document["paths"].items():
        for parameter in operations["get"].get("parameters", []):
            if parameter["required"]:
                yield path, parameter


def test_required_parameters_have_an_example_that_finds_something(document, client):
    """Swagger UI fills these in, so a first try answers instead of failing."""
    checked = 0
    for path, parameter in required_parameters(document):
        example = parameter["schema"].get("example")
        assert example, (path, parameter["name"])
        if "/llm/" in path:
            continue  # These need a provider.
        if parameter["in"] == "path":
            response = client.get(path.replace("{%s}" % parameter["name"], example))
        else:
            response = client.get(path, params={parameter["name"]: example})
        assert response.status_code == 200, (path, example)
        assert len(response.content) > 40, (path, example)
        checked += 1
    assert checked >= 15


def test_identifiers_in_parameter_descriptions_fit_their_route(document, client):
    for path, parameter in required_parameters(document):
        for identifier in re.findall(r"`(R\w{20,})`", parameter["description"]):
            url = path.replace("{%s}" % parameter["name"], identifier)
            assert client.get(url).status_code == 200, url


def test_rate_limit_example_is_the_limit_of_its_route(document):
    config = RateLimitConfig({"tiers": DEFAULT_TIERS})
    for path, operations in document["paths"].items():
        answer = operations["get"]["responses"]["429"]["content"]["application/json"]
        tightest = str(config.limits_for(path)[1][0])
        assert answer["example"]["limit"] == tightest, path
        assert tightest in answer["example"]["detail"], path
