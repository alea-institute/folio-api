"""Entity and browse pages fit a phone without sideways scrolling."""

from page_support import PAGES, PageBrowserCase


class PageWidthBrowserTests(PageBrowserCase):
    async def test_pages_fit_narrow_screens(self):
        if not self.tailwind:
            self.skipTest("Page layout requires FOLIO_BROWSER_TAILWIND")
        for width in (320, 390, 768):
            for path in PAGES:
                with self.subTest(path=path, width=width):
                    await self.open(path, width)
                    content = await self.page.evaluate(
                        "document.documentElement.scrollWidth"
                    )
                    self.assertLessEqual(content, width)
