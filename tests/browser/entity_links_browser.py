"""The header search opens a chosen entity on the server that served the page."""

from urllib.parse import parse_qs, urlsplit

from support import ExplorerBrowserCase, ORIGIN, ROOT

SCRIPT = ROOT / "folio_api/static/js/typeahead_search.js"
LOCATED_IN = "http://www.w3.org/2000/01/rdf-schema#locatedIn"


class EntityLinkBrowserTests(ExplorerBrowserCase):
    async def chosen_url(self, iri, entity_type):
        await self.open()
        await self.page.route("**/*", lambda route: route.fulfill(body=""))
        async with self.page.expect_request(
            lambda request: request.is_navigation_request()
        ) as navigation:
            await self.page.evaluate(
                """([script, iri, entity_type]) => {
                    const input = $('<input id="search-input">').appendTo('body');
                    $.fn.typeahead = function () { return this; };
                    (0, eval)(script);
                    document.dispatchEvent(new Event('DOMContentLoaded'));
                    input.trigger('typeahead:select', [{ iri, entity_type }]);
                }""",
                [SCRIPT.read_text(encoding="utf-8"), iri, entity_type],
            )
        return (await navigation.value).url

    async def test_folio_entity_opens_on_this_server(self):
        url = await self.chosen_url(
            "https://folio.openlegalstandard.org/R8CdMpOM0RmyrgCCvbpiLS0", "Class"
        )
        self.assertEqual(url, f"{ORIGIN}/R8CdMpOM0RmyrgCCvbpiLS0/html")

    async def test_borrowed_property_opens_in_the_explorer(self):
        url = await self.chosen_url(LOCATED_IN, "Property")
        self.assertTrue(url.startswith(f"{ORIGIN}/explore/tree?"), url)
        self.assertEqual(
            parse_qs(urlsplit(url).query),
            {"node": [LOCATED_IN], "type": ["property"]},
        )
