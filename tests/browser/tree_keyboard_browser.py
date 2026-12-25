"""The explorer tree works from the keyboard and describes itself to screen readers."""

from playwright.async_api import expect
from support import ExplorerBrowserCase


class TreeKeyboardBrowserTests(ExplorerBrowserCase):
    def item(self, name):
        return self.page.get_by_role("treeitem", name=name, exact=True)

    async def press(self, *keys):
        for key in keys:
            await self.page.keyboard.press(key)

    async def test_each_tree_is_one_tab_stop(self):
        await self.open()
        await self.page.locator("#class-section .section-header").focus()
        await self.press("Tab")
        await expect(self.item("Concept Topics")).to_be_focused()
        await self.press("Tab")
        await expect(self.page.locator("#property-section .section-header")).to_be_focused()
        await self.press("Tab")
        await expect(self.item("Relation Topics")).to_be_focused()
        await self.press("Tab")
        await expect(self.page.locator("#tab-details")).to_be_focused()

    async def test_a_reader_can_open_and_choose_without_a_mouse(self):
        await self.open()
        await self.item("Concept Topics").focus()
        await self.press("ArrowRight")
        await expect(self.node("c-alpha")).to_be_visible()
        await expect(self.item("Concept Topics")).to_have_attribute("aria-expanded", "true")
        await expect(self.page.locator(".tree-node.selected")).to_have_count(0)
        await self.press("Enter")
        await self.selected("c-root")
        await self.press("ArrowRight")
        await self.selected("c-alpha")
        await expect(self.item("Alpha Concept")).to_be_focused()
        await expect(self.item("Alpha Concept")).to_have_attribute("aria-selected", "true")
        await self.press("ArrowDown")
        await self.selected("c-context")
        await expect(self.item("Context Concept")).to_be_focused()
        await expect(self.item("Alpha Concept")).to_have_attribute("aria-selected", "false")

    async def test_left_closes_a_branch_or_returns_to_its_parent(self):
        await self.open()
        await self.expand("c-root")
        await self.item("Alpha Concept").focus()
        await self.press("ArrowLeft")
        await expect(self.item("Concept Topics")).to_be_focused()
        await self.selected("c-root")
        await self.press("ArrowLeft")
        await expect(self.node("c-alpha")).to_be_hidden()
        await expect(self.item("Concept Topics")).to_have_attribute("aria-expanded", "false")

    async def test_a_reader_can_skip_the_tree_to_reach_the_details(self):
        await self.open()
        await self.search("alpha")
        address = self.page.url
        skip = self.page.get_by_role("link", name="Skip to details")
        await self.page.locator("#class-section .section-header").focus()
        await self.press("Shift+Tab")
        await expect(skip).to_be_focused()
        box = await skip.bounding_box()
        self.assertGreater(box["height"], 20)
        await self.press("Enter")
        await expect(self.page.locator("#tab-details")).to_be_focused()
        await expect(self.page.locator("#tab-details")).to_be_in_viewport()
        self.assertEqual(self.page.url, address)
        box = await skip.bounding_box()
        self.assertLessEqual(box["height"], 1)
        await self.press("Tab")
        await expect(self.page.locator("#class-details :focus")).to_have_count(1)

    async def test_showing_siblings_keeps_the_focus(self):
        await self.open()
        await self.search("alpha")
        button = self.page.locator("#class-tree-root .siblings-toggle").first
        await button.focus()
        await self.press("Enter")
        await expect(button).to_have_text("Hide siblings")
        await expect(button).to_be_focused()
        await self.press("Enter")
        await expect(button).to_contain_text("siblings")
        await expect(button).to_be_focused()

    async def test_home_end_and_space(self):
        await self.open()
        await self.item("Other Concept Topics").focus()
        await self.press("Home")
        await expect(self.item("Concept Topics")).to_be_focused()
        await self.press("End")
        await expect(self.item("Other Relation Topics")).to_be_focused()
        await self.press("Space")
        await expect(self.item("Beta Relation")).to_be_visible()

    async def test_moving_scrolls_the_row_into_view(self):
        await self.open()
        await self.page.add_style_tag(
            content="#explore-tree { max-height: 90px !important; flex-grow: 0 !important }"
        )
        await self.item("Concept Topics").focus()
        await self.press("End")
        await expect(self.node("p-other").locator(".node-content")).to_be_in_viewport()

    async def test_closing_a_branch_keeps_the_tree_in_the_tab_order(self):
        await self.open()
        await self.expand("c-root")
        await self.choose("c-alpha")
        await self.expand("c-root")
        await expect(self.node("c-alpha")).to_be_hidden()
        await self.page.locator("#class-section .section-header").focus()
        await self.press("Tab")
        await expect(self.item("Concept Topics")).to_be_focused()

    async def test_search_results_are_a_tree_too(self):
        await self.open()
        await expect(self.page.get_by_role("searchbox")).to_have_accessible_name(
            "Search FOLIO's nouns and verbs"
        )
        await self.search("alpha")
        await expect(
            self.page.get_by_role("status").filter(has_text="2 matches")
        ).to_be_visible()
        await expect(self.item("Alpha Concept")).to_have_attribute("aria-selected", "true")
        await expect(self.item("Alpha Concept")).to_have_attribute("aria-expanded", "false")
        await self.item("Alpha Concept").focus()
        await self.press("ArrowRight")
        await expect(self.item("Nested Concept")).to_be_visible()

    async def test_section_headers_are_buttons(self):
        await self.open()
        header = self.page.get_by_role("button", name="NOUNS (Classes) 2")
        await expect(header).to_have_attribute("aria-expanded", "true")
        await header.press("Enter")
        await expect(self.node("c-root")).to_be_hidden()
        await expect(header).to_have_attribute("aria-expanded", "false")
        await header.press("Space")
        await expect(self.node("c-root")).to_be_visible()
        await expect(header).to_have_attribute("aria-expanded", "true")

    async def test_keys_outside_the_tree_keep_their_meaning(self):
        await self.open()
        await self.choose("c-root")
        await self.page.get_by_role("link", name="Related Beta Relation").focus()
        await self.press("ArrowDown", "Space")
        await self.selected("c-root")
        await expect(self.node("c-alpha")).to_have_count(0)

    async def test_browser_shortcuts_pass_through(self):
        await self.open()
        await self.expand("c-root")
        await self.choose("c-root")
        await self.page.evaluate(
            """() => {
                window.taken = [];
                window.addEventListener('keydown', e => taken.push(e.defaultPrevented));
                for (const modifier of ['altKey', 'ctrlKey', 'metaKey'])
                    document.querySelector('.tree-node.selected').dispatchEvent(new KeyboardEvent(
                        'keydown', {key: 'ArrowLeft', [modifier]: true, bubbles: true, cancelable: true}));
            }"""
        )
        self.assertEqual(await self.page.evaluate("taken"), [False] * 3)
        await expect(self.node("c-alpha")).to_be_visible()
