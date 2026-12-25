"""The copy button copies the address and says whether it worked."""

from page_support import BASE, CLASS_PAGE, PROPERTY_PAGE, PageBrowserCase
from playwright.async_api import expect

from folio_api.ontologies import (
    OntologyRegistry,
    build_property_children,
    make_folio_entry,
)

CLIPBOARD = """(works) => {
    window.copied = [];
    Object.defineProperty(navigator, 'clipboard', {configurable: true, value: works ? {
        writeText: async (text) => { window.copied.push(text); },
    } : undefined});
}"""
EXPLORER_DETAILS = [
    ("RPageClass", "/taxonomy/class-details/RPageClass"),
    ("RPageProperty", "/properties/property-details/RPageProperty"),
]


class PageCopyBrowserTests(PageBrowserCase):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        state = cls.client.app.state
        children = build_property_children(state.folio)
        state.ontologies = OntologyRegistry(
            make_folio_entry(state.folio, children), enabled=False
        )

    async def asyncSetUp(self):
        await super().asyncSetUp()
        self.dialogs = []

        async def dismiss(dialog):
            self.dialogs.append(dialog.message)
            await dialog.dismiss()

        self.page.on("dialog", dismiss)

    async def views(self):
        """The two entity pages, then the explorer's details inside a full page."""
        for name, path in (("RPageClass", CLASS_PAGE), ("RPageProperty", PROPERTY_PAGE)):
            await self.open(path)
            yield name
        for name, path in EXPLORER_DETAILS:
            await self.open("/taxonomy/browse")
            details = self.client.get(path).text
            await self.page.locator("main").evaluate(
                "(main, html) => { main.innerHTML = html; }", details
            )
            yield name

    async def test_the_button_confirms_the_copy(self):
        async for name in self.views():
            with self.subTest(view=self.page.url, entity=name):
                await self.page.evaluate(CLIPBOARD, True)
                button = self.page.get_by_role("button", name="Copy IRI to clipboard")
                await button.focus()
                await self.page.keyboard.press("Enter")
                await expect(button).to_have_text("✓")
                await expect(
                    self.page.get_by_role("status").filter(has_text="IRI copied to clipboard")
                ).to_have_count(1)
                await expect(button).to_be_focused()
                # The icon returns, so a second copy can confirm itself too.
                await expect(button.locator("svg")).to_be_visible()
                self.assertEqual(await self.page.evaluate("copied"), [BASE + name])
        self.assertEqual(self.dialogs, [])

    async def test_a_failed_copy_says_so(self):
        async for name in self.views():
            with self.subTest(view=self.page.url, entity=name):
                await self.page.evaluate(CLIPBOARD, False)
                await self.page.get_by_role("button", name="Copy IRI to clipboard").click()
                await expect(self.page.get_by_role("alert")).to_have_text(
                    "Failed to copy to clipboard"
                )
