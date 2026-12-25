"""The search form for browsers without JavaScript leads to a page of results."""

from html.parser import HTMLParser

import pytest

LESSOR = "R8pNPutX0TN6DlEqkyZuxSw"


class Page(HTMLParser):
    """Links, forms, and named fields of a page, wherever they sit."""

    def __init__(self, html):
        super().__init__()
        self.links, self.forms, self.fields, self.text = [], [], {}, []
        self.feed(html)

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        if tag == "a":
            self.links.append(attrs.get("href"))
        elif tag == "form":
            self.forms.append(attrs)
        elif tag == "input" and attrs.get("name"):
            self.fields[attrs["name"]] = attrs

    def handle_data(self, data):
        self.text.append(data)

    @property
    def words(self):
        return " ".join(" ".join(self.text).split())


@pytest.fixture
def get(started_client):
    counter = iter(range(1, 250))

    def fetch(url, **params):
        # A reserved benchmark address per request keeps tests out of one rate bucket.
        return started_client.get(
            url,
            params=params or None,
            headers={"X-Forwarded-For": f"198.19.7.{next(counter)}"},
        )

    return fetch


@pytest.mark.parametrize(
    "path", ["/taxonomy/browse", f"/{LESSOR}/html", "/explore/tree"]
)
def test_the_form_on_each_page_reaches_results(get, path):
    form_page = Page(get(path).text)
    assert len(form_page.forms) == 1
    assert form_page.fields["q"]["aria-label"]

    response = get(form_page.forms[0]["action"], q="lessor")

    assert response.status_code == 200
    assert response.headers["content-type"].startswith("text/html")
    results = Page(response.text)
    assert len(results.forms) == 1
    assert f"/{LESSOR}/html" in results.links
    assert results.fields["q"]["value"] == "lessor"


def test_the_explorer_offers_pages_that_work_without_javascript(get):
    links = Page(get("/explore/tree").text).links
    for href in ("/taxonomy/browse", "/properties/browse"):
        assert href in links
        assert get(href).status_code == 200


def test_results_match_the_prefix_route_in_order(get):
    expected = get("/search/prefix", query="lease", limit=50).json()
    links = Page(get("/search", q="lease").text).links
    for kind in ("classes", "properties"):
        pages = [f"/{item['iri'].rsplit('/', 1)[-1]}/html" for item in expected[kind]]
        assert [href for href in links if href in pages] == pages
    assert expected["classes"]


def test_properties_show_their_display_name(get):
    words = Page(get("/search", q="drafted").text).words
    assert "drafted" in words
    assert "folio:drafted" not in words


def test_a_wide_search_is_bounded_and_says_so(get):
    page = Page(get("/search", q="co").text)
    assert "The first 50 classes are shown." in page.words
    assert len([href for href in page.links if (href or "").endswith("/html")]) <= 100


@pytest.mark.parametrize("query", ["zzzzqqqq", "<b>zzzz</b>", "契約書類"])
def test_no_match_says_so_and_escapes_the_query(get, query):
    response = get("/search", q=query)
    assert response.status_code == 200
    assert f"No matches for “{query}”" in Page(response.text).words
    assert "<b>zzzz" not in response.text


def test_words_of_a_definition_find_the_class(get):
    page = Page(get("/search", q="leases or lets a property").text)
    assert "No name matches “leases or lets a property”." in page.words
    assert "/R8pNPutX0TN6DlEqkyZuxSw/html" in page.links


def test_a_name_match_leaves_definitions_out(get):
    assert "These definitions come closest" not in Page(get("/search", q="lessor").text).words


@pytest.mark.parametrize("params", [{}, {"q": ""}, {"q": "  "}])
def test_an_empty_search_explains_the_form(get, params):
    response = get("/search", **params)
    assert response.status_code == 200
    assert "Enter 2 to 1,024 characters." in Page(response.text).words


@pytest.mark.parametrize("query", ["a", "x" * 1025])
def test_a_query_outside_the_limits_is_rejected_on_the_page(get, query):
    response = get("/search", q=query)
    assert response.status_code == 400
    assert "Enter 2 to 1,024 characters." in Page(response.text).words


def test_api_documentation_is_unchanged(get):
    assert "/search" not in get("/openapi.json").json()["paths"]
