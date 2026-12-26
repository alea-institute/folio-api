"""Every answer a route gives appears in the OpenAPI document."""

import itertools
import re

import pytest

from folio_api.rate_limit import RateLimitConfig, RateLimitMiddleware

LESSOR = "R8pNPutX0TN6DlEqkyZuxSw"
OBSERVED = "R1us3pQhG9zkEb39dZHByB"
UNKNOWN = "RNoSuchEntry"
ONTOLOGY_ROUTES = [
    f"/{kind}/tree/{part}"
    for kind in ("taxonomy", "properties")
    for part in ("data", "node/{iri}", "path/{iri}", "search")
]


@pytest.fixture(scope="module")
def get(started_client):
    addresses = itertools.count(1)

    def fetch(url):
        return started_client.get(
            url,
            headers={"X-Forwarded-For": f"198.19.10.{next(addresses)}"},
            follow_redirects=False,
        )

    return fetch


@pytest.fixture(scope="module")
def paths(started_client):
    return started_client.get("/openapi.json").json()["paths"]


@pytest.mark.parametrize(
    ("path", "url", "status"),
    [
        ("/", "/", 302),
        ("/{iri}", f"/{LESSOR}", 200),
        ("/{iri}", f"/{UNKNOWN}", 404),
        ("/{iri}/markdown", f"/{LESSOR}/markdown", 200),
        ("/{iri}/markdown", f"/{UNKNOWN}/markdown", 404),
        ("/{iri}/jsonld", f"/{LESSOR}/jsonld", 200),
        ("/{iri}/jsonld", f"/{UNKNOWN}/jsonld", 404),
        ("/{iri}/xml", f"/{LESSOR}/xml", 200),
        ("/{iri}/xml", f"/{UNKNOWN}/xml", 404),
        ("/{iri}/html", f"/{LESSOR}/html", 200),
        ("/taxonomy/browse", "/taxonomy/browse", 200),
        ("/taxonomy/tree", "/taxonomy/tree", 301),
        ("/taxonomy/branches", "/taxonomy/branches", 200),
        ("/taxonomy/tree/node/{iri}", f"/taxonomy/tree/node/{LESSOR}", 200),
        ("/taxonomy/tree/node/{iri}", f"/taxonomy/tree/node/{UNKNOWN}", 404),
        ("/taxonomy/tree/path/{iri}", f"/taxonomy/tree/path/{UNKNOWN}", 404),
        ("/properties/browse", "/properties/browse", 200),
        ("/properties/tree", "/properties/tree", 301),
        ("/properties/tree/node/{iri}", f"/properties/tree/node/{OBSERVED}", 200),
        ("/properties/tree/node/{iri}", f"/properties/tree/node/{UNKNOWN}", 404),
        ("/properties/tree/path/{iri}", f"/properties/tree/path/{UNKNOWN}", 404),
        (
            "/explore/api/entity-graph/{iri}",
            f"/explore/api/entity-graph/{UNKNOWN}",
            404,
        ),
        ("/connections", f"/connections?subject={UNKNOWN}", 404),
        *(
            (path, f"{path.format(iri=LESSOR)}?ontology=x", 404)
            for path in ONTOLOGY_ROUTES
        ),
    ],
)
def test_the_answer_is_documented(get, paths, path, url, status):
    response = get(url)
    assert response.status_code == status
    documented = paths[path]["get"]["responses"]
    assert str(status) in documented
    if response.content:
        media_type = response.headers["content-type"].partition(";")[0]
        assert set(documented[str(status)]["content"]) == {media_type}
        if media_type != "application/json":
            return
        body, example = (
            response.json(),
            documented[str(status)]["content"][media_type].get("example"),
        )
        if example:
            assert set(example) <= set(body)


@pytest.mark.parametrize("path", ONTOLOGY_ROUTES)
def test_the_ontology_parameter_is_documented(paths, path):
    operation = paths[path]["get"]
    (parameter,) = [p for p in operation["parameters"] if p["name"] == "ontology"]
    assert parameter["in"] == "query" and not parameter["required"]
    assert parameter["schema"]["enum"] == ["folio", "canon"]
    assert "503" in operation["responses"]


def test_the_rate_limit_answer_is_documented(paths):
    from starlette.applications import Starlette
    from starlette.testclient import TestClient

    limited = RateLimitMiddleware(
        Starlette(), RateLimitConfig({"tiers": {"default": ["1/minute"]}})
    )
    client = TestClient(limited)
    client.get("/a")
    body = client.get("/a").json()
    for path, methods in paths.items():
        documented = methods["get"]["responses"]["429"]["content"]["application/json"]
        assert set(documented["example"]) == set(body), path


def test_branch_counts_are_described_as_what_they_are(paths):
    assert "top-level" in paths["/taxonomy/branches"]["get"]["description"]


def test_descriptions_are_written_for_readers_of_the_api(started_client, paths):
    """Python's docstring sections name objects that a caller never sees."""
    schemas = started_client.get("/openapi.json").json()["components"]["schemas"]
    texts = {path: methods["get"].get("description") for path, methods in paths.items()}
    texts |= {name: schema.get("description", "") for name, schema in schemas.items()}
    leaks = ("Args:", "Returns:", "Attributes:", "FastAPI request object", "Pydantic")
    assert [name for name, text in texts.items() if any(leak in text for leak in leaks)] == []
    # Two routes never read the same, so a reader can tell them apart.
    described = [text for text in (methods["get"]["description"] for methods in paths.values())]
    assert len(described) == len(set(described))


def test_each_branch_has_the_name_that_the_ontology_gives_it(folio, paths):
    names = {path: re.match(r"(?:List|Find) the classes below (.+?)(?:,| that) ", methods["get"]["description"]) for path, methods in paths.items()}
    names = {path: found[1] for path, found in names.items() if found}
    assert len(names) == 39
    assert {path: name for path, name in names.items() if not folio.get_by_label(name)} == {}
