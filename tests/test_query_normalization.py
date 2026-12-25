"""Accented queries find the same entries in either Unicode form."""

import itertools
import unicodedata

import pytest
from folio import OWLClass

from folio_api.label_index import _Haystacks


@pytest.fixture(scope="module")
def get(started_client):
    addresses = itertools.count(1)

    def fetch(path, **params):
        return started_client.get(
            path,
            params=params,
            headers={"X-Forwarded-For": f"198.19.9.{next(addresses)}"},
        )

    return fetch


@pytest.mark.parametrize(
    ("path", "parameter", "text"),
    [
        ("/search/prefix", "query", "Côte d'Ivoire"),
        ("/search/prefix", "query", "Crédit"),
        ("/search/query", "label", "Côte d'Ivoire"),
        ("/taxonomy/tree/search", "query", "Côte d'Ivoire"),
        ("/taxonomy/tree/search", "query", "Crédit"),
    ],
)
def test_both_forms_return_the_same_response(get, path, parameter, text):
    composed = unicodedata.normalize("NFC", text)
    decomposed = unicodedata.normalize("NFD", text)
    assert composed != decomposed

    expected = get(path, **{parameter: composed})
    assert expected.status_code == 200
    assert any(expected.json().get(key) for key in ("classes", "matches"))

    assert get(path, **{parameter: decomposed}).json() == expected.json()


@pytest.mark.parametrize("query", ["a&b=c", "100%", "a+b c", "é%zz"])
def test_other_characters_in_a_query_survive(get, query):
    response = get("/search/llm/expanded", query=query, limit=1)
    assert response.json()["query"] == query


def test_a_malformed_query_string_is_passed_on(started_client):
    for raw in ("query=%ff%fe", "query=a%CC%81%ff", "%zz", "query"):
        assert started_client.get(f"/search/prefix?{raw}").status_code in (
            200,
            400,
            422,
        )


def test_a_label_stored_decomposed_is_found_in_both_forms():
    entity = OWLClass(iri="x", label=unicodedata.normalize("NFD", "Québec"))
    haystacks = _Haystacks([entity])
    for form in ("NFC", "NFD"):
        assert haystacks.matches(unicodedata.normalize(form, "québec")) == [entity]
