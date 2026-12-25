"""Unknown identifiers get a not-found answer in the format the caller asked for."""

import pytest

UNKNOWN = "R-no-such-entry"


def test_html_route_returns_a_page(client):
    response = client.get(f"/{UNKNOWN}/html")
    assert response.status_code == 404
    assert response.headers["content-type"].startswith("text/html")
    assert UNKNOWN in response.text
    assert 'id="search-input"' in response.text
    assert 'href="/explore/tree"' in response.text


def test_html_route_escapes_the_requested_identifier(client):
    response = client.get("/%3Cb%3Enone%3Cb%3E/html")
    assert response.status_code == 404
    assert "<b>none" not in response.text
    assert "&lt;b&gt;none" in response.text


@pytest.mark.parametrize("path", [f"/{UNKNOWN}/xml", f"/{UNKNOWN}/jsonld", f"/{UNKNOWN}"])
def test_data_routes_label_their_json_message(client, path):
    response = client.get(path)
    assert response.status_code == 404
    assert response.headers["content-type"] == "application/json"
    assert response.json() == {
        "message": "Entity not found.",
        "detail": "Entity not found.",
    }
