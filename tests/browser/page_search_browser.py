"""The header search exposes one labelled field to assistive technology."""

from page_support import PAGES, PageBrowserCase
from playwright.async_api import expect


class PageSearchBrowserTests(PageBrowserCase):
    async def test_only_the_real_field_is_exposed(self):
        for path in PAGES:
            with self.subTest(path=path):
                await self.open(path)
                # The library puts a second, read-only field behind the real one.
                await expect(self.page.locator(".tt-hint")).to_have_count(1)
                fields = self.page.get_by_role("textbox")
                await expect(fields).to_have_count(1)
                await expect(fields).to_have_accessible_name(
                    "Search for FOLIO classes and properties"
                )
