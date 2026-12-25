"""The OpenAPI document explains each parameter, and says what a search returns."""

import itertools

import pytest

ACTOR = "R8CdMpOM0RmyrgCCvbpiLS0"


@pytest.fixture(scope="module")
def get(started_client):
    addresses = itertools.count(1)

    def fetch(url, **params):
        response = started_client.get(
            url,
            params=params or None,
            headers={"X-Forwarded-For": f"198.19.15.{next(addresses)}"},
        )
        assert response.status_code == 200
        return response.json()

    return fetch


@pytest.fixture(scope="module")
def operations(started_client):
    paths = started_client.get("/openapi.json").json()["paths"]
    return {path: methods["get"] for path, methods in paths.items()}


def parameter(operation, name):
    return next(item for item in operation["parameters"] if item["name"] == name)


def test_every_parameter_has_a_description(operations):
    missing = [
        f"{path} {item['name']}"
        for path, operation in operations.items()
        for item in operation.get("parameters", [])
        if not item.get("description")
    ]
    assert missing == []


@pytest.mark.parametrize("path", ["/search/label", "/search/definition"])
def test_ranked_searches_state_their_limit(operations, get, path):
    results = get(path, query="lease")["results"]
    assert len(results) == 10
    assert all(0 <= score <= 100 for _, score in results)
    description = operations[path]["description"]
    assert "ten classes" in description
    assert "0 to 100" in description


def test_label_search_does_not_promise_that_results_contain_the_text(operations, get):
    labels = [
        " ".join([found["label"], *found["alternative_labels"]]).lower()
        for found, _ in get("/search/label", query="landlrod")["results"]
    ]
    assert "landlord" in labels[0]
    assert not any("landlrod" in label for label in labels)
    description = operations["/search/label"]["description"]
    assert "need not contain" in description
    assert "/search/prefix" in description


def test_the_unused_tree_depth_is_marked_deprecated(operations, get):
    url = "/taxonomy/tree/data"
    assert get(url, node_id=ACTOR, max_depth=5) == get(url, node_id=ACTOR)
    assert parameter(operations[url], "max_depth")["deprecated"] is True


def test_exact_matching_states_that_case_counts(operations, get):
    def labels(text):
        found = get("/search/query", label=text, match_mode="exact")
        return [item["label"] for item in found["classes"]]

    assert labels("Lease") == ["Lease"]
    assert labels("lease") == []
    description = parameter(operations["/search/query"], "match_mode")["description"]
    assert "case included" in description


def test_each_search_states_what_a_query_of_the_wrong_length_gets(
    operations, started_client
):
    checked = 0
    for number, path in enumerate(sorted(operations), 1):
        if not path.startswith("/search/") or path.startswith("/search/query"):
            continue
        response = started_client.get(
            path,
            params={"query": "a"},
            headers={"X-Forwarded-For": f"198.19.14.{number}"},
        )
        promise = parameter(operations[path], "query")["description"]
        returns_empty_list = response.status_code == 200 and response.json() == {
            "results": []
        }
        assert ("returns an empty list" in promise) == returns_empty_list, path
        assert returns_empty_list or response.status_code == 400, path
        checked += 1
    assert checked > 20
