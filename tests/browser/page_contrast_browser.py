"""Text on the browsing pages meets the WCAG AA contrast minimum."""

from page_support import PAGES, PageBrowserCase
from playwright.async_api import expect

LOW_CONTRAST = """() => {
    const channels = (color) => (color.match(/[\\d.]+/g) || []).map(Number);
    const light = ([r, g, b]) => {
        const [x, y, z] = [r, g, b].map((value) => {
            const part = value / 255;
            return part <= 0.04045 ? part / 12.92 : ((part + 0.055) / 1.055) ** 2.4;
        });
        return 0.2126 * x + 0.7152 * y + 0.0722 * z;
    };
    const background = (element) => {
        for (let node = element; node; node = node.parentElement) {
            const color = channels(getComputedStyle(node).backgroundColor);
            if (color.length === 3 || color[3] === 1) return color;
        }
        return [255, 255, 255];
    };
    const faint = [];
    const walker = document.createTreeWalker(document.body, NodeFilter.SHOW_TEXT);
    while (walker.nextNode()) {
        const element = walker.currentNode.parentElement;
        const text = walker.currentNode.textContent.trim();
        // Letters and digits only: bullets and arrows decorate.
        if (!/[\\p{L}\\p{N}]/u.test(text) || !element.checkVisibility()) continue;
        const style = getComputedStyle(element);
        const [high, low] = [light(channels(style.color)), light(background(element))]
            .sort((a, b) => b - a);
        const ratio = (high + 0.05) / (low + 0.05);
        const large = parseFloat(style.fontSize) >= 24;
        if (ratio < (large ? 3 : 4.5)) faint.push(`${ratio.toFixed(2)} ${text.slice(0, 40)}`);
    }
    return [...new Set(faint)];
}"""


class PageContrastBrowserTests(PageBrowserCase):
    def setUp(self):
        if not self.tailwind:
            self.skipTest("Page colors require FOLIO_BROWSER_TAILWIND")

    async def test_text_meets_the_contrast_minimum(self):
        for width in (390, 1280):
            for path in PAGES:
                with self.subTest(path=path, width=width):
                    await self.open(path, width)
                    self.assertEqual(await self.page.evaluate(LOW_CONTRAST), [])

    async def test_search_suggestions_meet_the_contrast_minimum(self):
        for width in (390, 1280):
            with self.subTest(width=width):
                await self.open("/taxonomy/browse", width)
                await self.page.locator("#search-input").press_sequentially("synth")
                option = self.page.locator(".tt-suggestion").first
                await expect(option).to_contain_text("/RPage")
                self.assertEqual(await self.page.evaluate(LOW_CONTRAST), [])

    async def test_links_inside_a_sentence_are_underlined(self):
        for path in ("/taxonomy/browse", "/properties/browse"):
            with self.subTest(path=path):
                await self.open(path)
                link = self.page.locator("p a", has_text="FOLIO Python Library")
                self.assertEqual(
                    await link.evaluate("a => getComputedStyle(a).textDecorationLine"),
                    "underline",
                )
