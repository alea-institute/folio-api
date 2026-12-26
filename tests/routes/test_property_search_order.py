"""/search/prefix answers with the properties that fit best first, as it does for classes."""

import pytest

from folio_api.rendering import strip_folio_prefix


def _properties(client, query, **params):
    response = client.get("/search/prefix", params={"query": query, **params})
    assert response.status_code == 200
    return [prop["label"] for prop in response.json()["properties"]]


@pytest.mark.parametrize(
    ("query", "first"),
    [
        ("served", "folio:served"),
        ("lessThan", "folio:lessThan"),
        ("hasRole", "hasRole"),
        ("oasis:hasRole", "oasis:hasRole"),
        ("folio:served", "folio:served"),
        ("OR", "folio:or"),
    ],
)
def test_the_property_with_that_name_comes_first(client, query, first):
    assert _properties(client, query)[0] == first
    assert _properties(client, query, limit=1) == [first]


def test_names_that_start_with_the_text_precede_those_that_contain_it(client):
    starts = [
        strip_folio_prefix(label).lower().startswith("re")
        for label in _properties(client, "re")
    ]
    assert starts[0] and not starts[-1]
    # An alternative name may start with the text too, so only own names are ordered.
    assert starts == sorted(starts, reverse=True)


@pytest.mark.parametrize(
    ("query", "first"), [("fo", {"found", "hasNext", "for expression"}), ("fol", {"hasNext"})]
)
def test_the_hidden_prefix_is_no_reason_to_come_first(client, query, first):
    """Every ``folio:`` label starts with "fo", but readers see "or", not "folio:or"."""
    labels = list(map(strip_folio_prefix, _properties(client, query)))
    assert set(labels[: len(first)]) == first
    assert "or" in labels


@pytest.mark.parametrize("query", ["fo", "Fo", "fol", "folio"])
def test_names_that_show_the_text_precede_those_that_hide_it(client, query):
    """A reader sees "fo" in "preparedFor", but not in "or", which is "folio:or"."""
    found = client.get("/search/prefix", params={"query": query}).json()["properties"]
    seen = [
        any(
            query.lower() in strip_folio_prefix(name).lower()
            for name in (p["label"], p["preferred_label"], *p["alternative_labels"])
            if name
        )
        for p in found
    ]
    assert seen[0] and not seen[-1]
    assert seen == sorted(seen, reverse=True)


@pytest.mark.parametrize("query", ["co", "fo", "folio:"])
def test_the_order_adds_and_drops_nothing(client, folio, query):
    from folio_api.label_index import get_label_index

    found = _properties(client, query)
    unordered = get_label_index(folio).properties.matches(query)
    assert sorted(found) == sorted(prop.label for prop in unordered)
