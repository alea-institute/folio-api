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

    async def test_enter_lists_every_match(self):
        await self.open("/taxonomy/browse")
        field = self.page.locator("#search-input")
        await field.press_sequentially("synth")
        await expect(self.page.locator(".tt-suggestion").first).to_be_visible()
        await field.press("Enter")
        await self.page.wait_for_url("**/search?q=synth")
        await expect(self.page.get_by_role("heading", name="Results for")).to_be_visible()
        await expect(
            self.page.get_by_role("link", name="Synthetic Bare Concept")
        ).to_be_visible()
        # The field keeps the words, ready for a narrower search.
        await expect(field).to_have_value("synth")

    async def test_enter_on_a_suggestion_opens_its_page(self):
        await self.open("/taxonomy/browse")
        field = self.page.locator("#search-input")
        await field.press_sequentially("bare")
        await expect(self.page.locator(".tt-suggestion").first).to_be_visible()
        await field.press("ArrowDown")
        await field.press("Enter")
        await self.page.wait_for_url("**/RPageBare/html")
