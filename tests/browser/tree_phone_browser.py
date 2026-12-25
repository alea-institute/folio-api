"""On a phone the details sit below the tree, so choosing a term must show them."""

from playwright.async_api import expect
from support import ExplorerBrowserCase

PHONE = {"width": 390, "height": 844}


class TreePhoneBrowserTests(ExplorerBrowserCase):
    async def open_on_phone(self):
        await self.page.set_viewport_size(PHONE)
        await self.open()
        # Real terms fill the tree's 400px maximum and need more than one screen of text.
        await self.page.add_style_tag(
            content="#explore-tree { min-height: 400px } #class-details { min-height: 900px }"
        )

    async def scrolled_to_details(self, expected=True):
        """Wait for scrolling to end, then compare the details with the viewport."""
        top = await self.page.evaluate(
            """async () => {
                const box = document.getElementById('detail-container');
                let last, still = 0;
                while (still < 12) {
                    await new Promise(requestAnimationFrame);
                    const top = box.getBoundingClientRect().top;
                    still = top === last ? still + 1 : 0;
                    last = top;
                }
                return last;
            }"""
        )
        if expected:
            self.assertLess(top, PHONE["height"] / 2)
        else:
            self.assertGreater(top, PHONE["height"] / 2)

    async def test_choosing_a_term_shows_its_details(self):
        await self.open_on_phone()
        await self.scrolled_to_details(False)
        await self.choose("c-other")
        await self.scrolled_to_details()

    async def test_choosing_the_same_term_again_shows_its_details(self):
        await self.open_on_phone()
        await self.choose("c-other")
        await self.scrolled_to_details()
        await self.page.evaluate("scrollTo(0, 0)")
        await self.choose("c-other")
        await self.scrolled_to_details()

    async def test_links_in_the_details_keep_the_details_in_view(self):
        await self.open_on_phone()
        await self.choose("c-other")
        await self.scrolled_to_details()
        # Not yet in the tree: its path is fetched. Then again, now that it is there.
        for _ in range(2):
            await self.page.get_by_role("link", name="Related Beta Relation").click()
            await self.selected("p-beta")
            await self.scrolled_to_details()
        row = self.node("p-beta").locator(":scope > .node-content")
        inside = await row.evaluate(
            """row => {
                const box = document.getElementById('explore-tree').getBoundingClientRect();
                const {top, bottom} = row.getBoundingClientRect();
                return top >= box.top && bottom <= box.bottom;
            }"""
        )
        self.assertTrue(inside)

    async def test_expanding_and_searching_leave_the_tree_in_view(self):
        await self.open_on_phone()
        await self.expand("c-root")
        await expect(self.node("c-alpha")).to_be_visible()
        await self.scrolled_to_details(False)
        await self.search("alpha")
        await self.settled()
        await self.scrolled_to_details(False)

    async def test_side_by_side_layout_does_not_scroll(self):
        await self.open()
        await self.choose("c-other")
        await self.settled()
        self.assertEqual(await self.page.evaluate("scrollY"), 0)
