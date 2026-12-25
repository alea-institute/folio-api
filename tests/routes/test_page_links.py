"""Links between entity pages stay on this server and reach a page."""

from html.parser import HTMLParser
from urllib.parse import parse_qs, quote, urlsplit

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

from folio_api.ontologies import FOLIO_IRI_BASE, entity_href
from folio_api.routes import explore, properties, root, taxonomy

ACTOR_PLAYER = "R8CdMpOM0RmyrgCCvbpiLS0"
LOCATED_IN = "http://www.w3.org/2000/01/rdf-schema#locatedIn"

PAGES = [
    f"/{ACTOR_PLAYER}/html",
    f"/taxonomy/class-details/{ACTOR_PLAYER}",
    "/taxonomy/browse",
    "/properties/browse",
]


class Links(HTMLParser):
    def __init__(self, html):
        super().__init__()
        self.hrefs = []
        self.feed(html)

    def handle_starttag(self, tag, attrs):
        if tag == "a" and (href := dict(attrs).get("href")):
            self.hrefs.append(href)


@pytest.fixture(scope="module")
def pages(_booted_app):
    """The real pages without the app-wide rate limiter."""
    app = FastAPI()
    app.state = _booted_app.state
    for router in (taxonomy.router, properties.router, explore.router, root.router):
        app.include_router(router)
    return TestClient(app)


def entity_links(pages, path):
    response = pages.get(path)
    assert response.status_code == 200
    return [
        href
        for href in dict.fromkeys(Links(response.text).hrefs)
        if urlsplit(href).path.endswith("/html") or "node=" in href
    ]


@pytest.mark.parametrize("path", PAGES)
def test_entity_links_reach_a_page_on_this_server(pages, path):
    links = entity_links(pages, path)
    assert links
    assert [href for href in links if not href.startswith("/")] == []
    # Every link has the same few shapes, so a sample covers a long page.
    for href in links[:25]:
        assert pages.get(href).status_code == 200, href


def test_property_page_links_reach_its_classes(pages, folio):
    prop = next(p for p in folio.object_properties if p.domain and p.range)
    links = entity_links(pages, f"/{prop.iri.removeprefix(FOLIO_IRI_BASE)}/html")
    for iri in (prop.domain[0], prop.range[0]):
        assert entity_href(iri) in links


def test_property_browse_keeps_the_whole_borrowed_iri(pages):
    nodes = [
        parse_qs(urlsplit(href).query).get("node")
        for href in entity_links(pages, "/properties/browse")
    ]
    assert [LOCATED_IN] in nodes


def test_borrowed_entities_open_in_the_explorer(pages):
    href = entity_href(LOCATED_IN, "property")
    assert parse_qs(urlsplit(href).query) == {"node": [LOCATED_IN], "type": ["property"]}
    assert pages.get(href).status_code == 200


@pytest.mark.parametrize("path", ["/{}/html", "/taxonomy/class-details/{}"])
@pytest.mark.parametrize("identifier", taxonomy.ROOT_CLASS_IRI_IDS)
def test_a_top_level_concept_shows_no_unnamed_parent(pages, path, identifier):
    response = pages.get(path.format(identifier))
    assert response.status_code == 200
    assert "Unnamed Class" not in response.text
    assert [href for href in Links(response.text).hrefs if "owl%23Thing" in href] == []
    assert "selectNodeByIri('http://www.w3.org/2002/07/owl#Thing')" not in response.text


def test_a_concept_still_shows_its_parent(pages):
    lessor, role = "R8pNPutX0TN6DlEqkyZuxSw", "RCEDL3kMYgjFUEOhOyGp3IE"
    assert f"/{role}/html" in Links(pages.get(f"/{lessor}/html").text).hrefs
    assert f"{role}')" in pages.get(f"/taxonomy/class-details/{lessor}").text
    assert "top-level concept" not in pages.get(f"/{lessor}/html").text


def test_folio_entities_open_their_own_page():
    assert entity_href(FOLIO_IRI_BASE + ACTOR_PLAYER) == f"/{ACTOR_PLAYER}/html"


@pytest.mark.parametrize(
    "identifier, node_type",
    [(ACTOR_PLAYER, "class"), ("R6qohvM786wjw0MNQJg9Dq", "property")],
)
def test_the_tree_button_opens_the_tree_at_the_entity(pages, identifier, node_type):
    links = Links(pages.get(f"/{identifier}/html").text).hrefs
    trees = [parse_qs(urlsplit(href).query) for href in links if href.startswith("/explore/tree?")]
    assert {"node": [FOLIO_IRI_BASE + identifier], "type": [node_type]} in trees


def test_the_download_buttons_stay_on_this_server(pages):
    links = Links(pages.get(f"/{ACTOR_PLAYER}/html").text).hrefs
    for suffix, media_type in (
        ("", "application/json"),
        ("/jsonld", "application/ld+json"),
        ("/xml", "application/xml"),
        ("/markdown", "text/markdown"),
    ):
        href = f"/{ACTOR_PLAYER}{suffix}"
        assert href in links
        response = pages.get(href)
        assert response.status_code == 200
        assert response.headers["content-type"].startswith(media_type)


@pytest.mark.parametrize("identifier", ["agent", "owl%23Thing"])
def test_the_download_buttons_work_for_a_borrowed_class(pages, identifier):
    links = Links(pages.get(f"/{identifier}/html").text).hrefs
    for suffix, media_type in (
        ("", "application/json"),
        ("/jsonld", "application/ld+json"),
        ("/xml", "application/xml"),
        ("/markdown", "text/markdown"),
    ):
        href = f"/{identifier}{suffix}"
        assert href in links
        response = pages.get(href)
        assert response.status_code == 200
        assert response.headers["content-type"].startswith(media_type)


class Downloads(Links):
    """File name to address of each link that saves a file."""

    def __init__(self, html):
        self.files = {}
        super().__init__(html)

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        if tag == "a" and "download" in attrs:
            self.files[attrs["download"]] = attrs["href"]


@pytest.mark.parametrize(
    "path, name, identifier",
    [
        ("/R8pNPutX0TN6DlEqkyZuxSw/html", "Lessor", "R8pNPutX0TN6DlEqkyZuxSw"),
        ("/taxonomy/class-details/R8pNPutX0TN6DlEqkyZuxSw", "Lessor", "R8pNPutX0TN6DlEqkyZuxSw"),
        (f"/taxonomy/class-details/{ACTOR_PLAYER}", "Actor - Player", ACTOR_PLAYER),
        ("/R6qohvM786wjw0MNQJg9Dq/html", "drafted", "R6qohvM786wjw0MNQJg9Dq"),
        ("/properties/property-details/R6qohvM786wjw0MNQJg9Dq", "drafted", "R6qohvM786wjw0MNQJg9Dq"),
        ("/properties/property-details/" + quote(LOCATED_IN, safe=""), "rdfs-locatedIn", "rdf-schema%23locatedIn"),
    ],
)
def test_each_entity_view_saves_named_files(pages, path, name, identifier):
    response = pages.get(path)
    assert response.status_code == 200
    files = Downloads(response.text).files
    assert files == {
        f"{name}.json": f"/{identifier}",
        f"{name}.jsonld": f"/{identifier}/jsonld",
        f"{name}.xml": f"/{identifier}/xml",
        f"{name}.md": f"/{identifier}/markdown",
    }
    for href in files.values():
        assert pages.get(href).status_code == 200


def test_the_explorer_leads_to_the_full_page(pages):
    html = pages.get(f"/taxonomy/class-details/{ACTOR_PLAYER}").text
    assert f'href="/{ACTOR_PLAYER}/html"' in html
