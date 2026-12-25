"""Every JSON error holds its text in ``detail``, and the OpenAPI document says so."""

import pytest

UNKNOWN = "RNoSuchEntry"


@pytest.mark.parametrize(
    ("url", "status", "older_field"),
    [
        (f"/{UNKNOWN}", 404, "message"),
        (f"/{UNKNOWN}/jsonld", 404, "message"),
        (f"/{UNKNOWN}/xml", 404, "message"),
        (f"/taxonomy/tree/node/{UNKNOWN}", 404, "error"),
        (f"/taxonomy/tree/path/{UNKNOWN}", 404, "error"),
        (f"/properties/tree/node/{UNKNOWN}", 404, "error"),
        (f"/properties/tree/path/{UNKNOWN}", 404, "error"),
        (f"/explore/api/entity-graph/{UNKNOWN}", 404, "error"),
        (f"/connections?subject={UNKNOWN}", 404, "error"),
        ("/taxonomy/tree/data?ontology=x", 404, None),
        ("/search/prefix?query=a", 400, None),
        ("/search/llm/expanded?query=a", 400, None),
        ("/search/llm/area-of-law?query=lease", 503, None),
        ("/no/such/path", 404, None),
    ],
)
def test_the_text_is_in_detail(client, url, status, older_field):
    # An address of its own leaves the shared semantic-search allowance to other tests.
    response = client.get(url, headers={"X-Forwarded-For": "198.19.16.1"})
    assert response.status_code == status
    assert response.headers["content-type"] == "application/json"
    body = response.json()
    assert isinstance(body["detail"], str) and body["detail"]
    if older_field:
        assert body[older_field] == body["detail"]


def test_every_documented_json_error_declares_detail(client):
    paths = client.get("/openapi.json").json()["paths"]
    checked = 0
    for path, methods in paths.items():
        for status, answer in methods["get"]["responses"].items():
            content = answer.get("content", {}).get("application/json")
            # FastAPI describes 422 itself, and the health route reports its own state.
            if status < "400" or status == "422" or path == "/info/health" and status == "503":
                continue
            if not content:
                assert path in ("/{iri}/markdown", "/{iri}/html"), (path, status)
                continue
            assert "detail" in content["schema"]["required"], (path, status)
            examples = [e["value"] for e in content.get("examples", {}).values()]
            for example in examples or [content["example"]]:
                assert "detail" in example, (path, status)
            checked += 1
    assert checked > 80
