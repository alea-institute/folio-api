"""Accented queries find the same entries in either Unicode form."""

import itertools
import unicodedata

import pytest
from folio import OWLClass

from folio_api.label_index import _Haystacks
from folio_api.query_normalization import QueryNormalizationMiddleware
from folio_api.rate_limit import RateLimitMiddleware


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


@pytest.mark.parametrize("parameter", ["alt_label", "any_text"])
@pytest.mark.parametrize("match_mode", ["exact", "substring"])
@pytest.mark.parametrize("form", ["NFC", "NFD"])
def test_structured_search_finds_a_label_stored_decomposed(
    get, started_client, parameter, match_mode, form
):
    """The ontology stores this alternative label with decomposed accents."""
    stored = unicodedata.normalize("NFD", "Moções Dispositivas")
    owners = [
        owl_class.iri
        for owl_class in started_client.app.state.folio.classes
        if stored in owl_class.alternative_labels
    ]
    assert owners

    response = get(
        "/search/query",
        **{parameter: unicodedata.normalize(form, stored), "match_mode": match_mode},
    )
    assert [found["iri"] for found in response.json()["classes"]] == owners


def test_structured_search_keeps_ontology_order_and_limit(get, started_client):
    index = started_client.app.state.folio.iri_to_index
    every = get("/search/query", any_text="ção", limit=500).json()["classes"]
    positions = [index[found["iri"]] for found in every]
    assert len(positions) > 20
    assert positions == sorted(set(positions))
    first = get("/search/query", any_text="ção", limit=7).json()["classes"]
    assert first == every[:7]


@pytest.mark.parametrize(("accents", "converted"), [(1, True), (10_000, False)])
@pytest.mark.asyncio
async def test_only_query_strings_of_a_usable_length_are_converted(accents, converted):
    seen = []

    async def app(scope, receive, send):
        seen.append(scope["query_string"])

    raw = b"query=a" + b"%CC%81" * accents
    scope = {"type": "http", "query_string": raw}
    await QueryNormalizationMiddleware(app)(scope, None, None)
    assert (seen != [raw]) is converted


def test_the_rate_limiter_runs_before_the_conversion(started_client):
    # Starlette lists the outermost middleware first.
    order = [middleware.cls for middleware in started_client.app.user_middleware]
    assert order.index(RateLimitMiddleware) < order.index(QueryNormalizationMiddleware)
