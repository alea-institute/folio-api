"""Every page leads to the API's documentation."""

import pytest


@pytest.mark.parametrize(
    "path",
    [
        "/explore/tree",
        "/explore/tree?ontology=canon",
        "/search",
        "/taxonomy/browse",
        "/properties/browse",
        "/R8pNPutX0TN6DlEqkyZuxSw/html",
        "/RNoSuchEntry/html",
    ],
)
def test_the_footer_links_to_the_api_documentation(started_client, path):
    # A reserved benchmark address keeps these requests out of other tests' rate bucket.
    client = {"X-Forwarded-For": "198.19.7.17"}
    page = started_client.get(path, headers=client).text
    footer = page[page.index("<footer") :]
    assert 'href="/docs"' in footer
    assert started_client.get("/docs", headers=client).status_code == 200
