"""Serve the real class, property, and browse pages of a small ontology to a browser."""

import mimetypes
import os
from pathlib import Path
from unittest import IsolatedAsyncioTestCase
from unittest.mock import patch
from urllib.parse import urlsplit

from fastapi import FastAPI
from fastapi.templating import Jinja2Templates
from fastapi.testclient import TestClient
from folio import FOLIO
from playwright.async_api import async_playwright

from folio_api.ontologies import entity_href
from folio_api.rendering import english_alternative_labels, strip_folio_prefix
from folio_api.routes import properties, root, search, search_page, taxonomy

ROOT = Path(__file__).resolve().parents[2]
ORIGIN = "https://pages.test"
BASE = "https://folio.openlegalstandard.org/"
CLASS_PAGE = "/RPageClass/html"
PROPERTY_PAGE = "/RPageProperty/html"
BARE_CLASS_PAGE = "/RPageBare/html"
PAGES = [
    CLASS_PAGE,
    PROPERTY_PAGE,
    BARE_CLASS_PAGE,
    "/taxonomy/browse",
    "/properties/browse",
]

ONTOLOGY = f"""<rdf:RDF xmlns:rdf="http://www.w3.org/1999/02/22-rdf-syntax-ns#"
    xmlns:rdfs="http://www.w3.org/2000/01/rdf-schema#"
    xmlns:owl="http://www.w3.org/2002/07/owl#"
    xmlns:skos="http://www.w3.org/2004/02/skos/core#">
  <owl:Class rdf:about="{BASE}RPageParent"><rdfs:label>Legal Services Provider</rdfs:label>
    <rdfs:subClassOf rdf:resource="http://www.w3.org/2002/07/owl#Thing"/></owl:Class>
  <owl:Class rdf:about="{BASE}RPageClass"><rdfs:label>Synthetic Concept</rdfs:label>
    <rdfs:subClassOf rdf:resource="{BASE}RPageParent"/>
    <skos:altLabel>Second name</skos:altLabel>
    <skos:definition>A synthetic concept with a definition.</skos:definition>
    <rdfs:seeAlso rdf:resource="{BASE}RPageBare"/></owl:Class>
  <owl:Class rdf:about="{BASE}RPageBare"><rdfs:label>Synthetic Bare Concept</rdfs:label>
    <rdfs:subClassOf rdf:resource="{BASE}RPageParent"/></owl:Class>
  <owl:ObjectProperty rdf:about="{BASE}RPageProperty"><rdfs:label>folio:represented</rdfs:label>
    <rdfs:subPropertyOf rdf:resource="http://www.w3.org/2002/07/owl#topObjectProperty"/>
    <rdfs:domain rdf:resource="{BASE}RPageParent"/><rdfs:range rdf:resource="{BASE}RPageClass"/>
    <skos:definition>A synthetic relation.</skos:definition></owl:ObjectProperty>
</rdf:RDF>"""


def page_client() -> TestClient:
    templates = Jinja2Templates(directory=ROOT / "folio_api/templates/jinja2")
    templates.env.globals["asset_version"] = "browser-fixture"
    templates.env.filters.update(
        strip_folio_prefix=strip_folio_prefix,
        english_alternative_labels=english_alternative_labels,
        entity_href=entity_href,
    )
    app = FastAPI()
    with patch.object(FOLIO, "load_owl", staticmethod(lambda **_: ONTOLOGY)):
        app.state.folio = FOLIO(use_cache=False, llm=object())
    app.state.templates = templates
    app.state.config = {"folio": {"branch": "synthetic browser fixture"}}
    for routes in (search, search_page, taxonomy, properties, root):
        app.include_router(routes.router)
    return TestClient(app)


class PageBrowserCase(IsolatedAsyncioTestCase):
    """One isolated browser page per test; nothing reaches the network."""

    @classmethod
    def setUpClass(cls):
        cls.client = page_client()
        tailwind = os.environ.get("FOLIO_BROWSER_TAILWIND")
        cls.tailwind = Path(tailwind).read_bytes() if tailwind else b""

    async def asyncSetUp(self):
        self.unexpected = []
        playwright = await async_playwright().start()
        self.addAsyncCleanup(playwright.stop)
        browser = await playwright.chromium.launch()
        self.addAsyncCleanup(browser.close)
        self.page = await browser.new_page(reduced_motion="reduce")
        await self.page.route("**/*", self.route)

    async def asyncTearDown(self):
        self.assertEqual(self.unexpected, [])

    async def route(self, route):
        url = urlsplit(route.request.url)
        if url.netloc == "cdn.tailwindcss.com":
            await route.fulfill(
                content_type="application/javascript", body=self.tailwind
            )
        elif url.netloc in ("fonts.googleapis.com", "fonts.gstatic.com"):
            await route.fulfill(content_type="text/css", body="")
        elif url.netloc != urlsplit(ORIGIN).netloc:
            self.unexpected.append(route.request.url)
            await route.abort()
        elif url.path.startswith("/static/"):
            asset = ROOT / "folio_api" / url.path.lstrip("/")
            await route.fulfill(
                content_type=mimetypes.guess_type(asset.name)[0],
                body=asset.read_bytes(),
            )
        else:
            response = self.client.get(f"{url.path}?{url.query}")
            await route.fulfill(
                status=response.status_code,
                content_type=response.headers["content-type"],
                body=response.content,
            )

    async def open(self, path, width=1280):
        await self.page.set_viewport_size({"width": width, "height": 800})
        response = await self.page.goto(f"{ORIGIN}{path}")
        self.assertEqual(response.status, 200, path)
