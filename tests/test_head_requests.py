"""HEAD answers with the status and headers of GET, and without a body."""

import itertools

import pytest

LESSOR = "R8pNPutX0TN6DlEqkyZuxSw"
# Rate-limit counters differ between any two requests, whatever their method.
VOLATILE = {"x-ratelimit-remaining", "x-ratelimit-reset"}


@pytest.fixture(scope="module")
def request_(started_client):
    addresses = itertools.count(1)

    def send(method, path):
        return started_client.request(
            method,
            path,
            headers={
                "X-Forwarded-For": f"198.19.8.{next(addresses)}",
                "Host": "localhost",  # the MCP endpoint checks it
            },
            follow_redirects=False,
        )

    return send


@pytest.mark.parametrize(
    ("path", "status"),
    [
        ("/", 302),
        ("/explore/tree", 200),
        ("/taxonomy/browse", 200),
        ("/taxonomy/tree", 301),
        ("/taxonomy/tree/data", 200),
        ("/info/health", 200),
        ("/search/prefix?query=lessor", 200),
        ("/search/prefix?query=x", 400),
        (f"/{LESSOR}", 200),
        (f"/{LESSOR}/html", 200),
        (f"/{LESSOR}/xml", 200),
        ("/no-such-entry", 404),
        ("/docs", 200),
        ("/static/js/copy_iri.js", 200),
    ],
)
def test_head_matches_get(request_, path, status):
    get, head = request_("GET", path), request_("HEAD", path)
    assert (get.status_code, head.status_code) == (status, status)
    assert head.content == b""
    kept = [
        {k: v for k, v in response.headers.items() if k not in VOLATILE}
        for response in (get, head)
    ]
    assert kept[0] == kept[1]
    assert int(head.headers["content-length"]) == len(get.content)


def test_head_counts_against_the_rate_limit(started_client):
    headers = {"X-Forwarded-For": "198.19.8.250"}
    left = [
        int(
            started_client.request(method, "/taxonomy/browse", headers=headers).headers[
                "x-ratelimit-remaining"
            ]
        )
        for method in ("GET", "HEAD", "HEAD")
    ]
    assert left[0] > left[1] > left[2]


@pytest.mark.parametrize("path", ["/mcp", "/search/llm/area-of-law?query=lease"])
def test_head_is_still_refused_where_get_is_not_a_plain_read(request_, path):
    assert request_("HEAD", path).status_code == 405


def test_the_api_document_lists_no_head_operations(started_client):
    paths = started_client.get("/openapi.json").json()["paths"]
    assert not [path for path, methods in paths.items() if "head" in methods]
