"""The explorer tells the reader what happened, and arrow keys follow what is shown."""

from playwright.async_api import expect
from support import ExplorerBrowserCase


class TreeFeedbackBrowserTests(ExplorerBrowserCase):
    async def focused_node(self, name):
        await self.settled()
        await self.choose(name)
        await self.page.evaluate("document.activeElement.blur()")

    async def test_arrow_keys_skip_a_collapsed_branch(self):
        await self.open()
        await self.expand("c-root")
        await expect(self.node("c-alpha")).to_be_visible()
        await self.expand("c-root")
        await expect(self.node("c-alpha")).to_be_hidden()
        await self.focused_node("c-root")
        await self.page.keyboard.press("ArrowDown")
        await self.selected("c-other")
        await self.page.keyboard.press("ArrowUp")
        await self.selected("c-root")

    async def test_arrow_keys_leave_a_selection_inside_a_collapsed_branch(self):
        await self.open()
        await self.expand("c-root")
        await self.focused_node("c-alpha")
        await self.expand("c-root")
        await expect(self.node("c-alpha")).to_be_hidden()
        await self.page.evaluate("document.activeElement.blur()")
        await self.page.keyboard.press("ArrowDown")
        await self.selected("c-other")

    async def test_search_without_matches_says_so_until_the_next_search(self):
        await self.open()
        field = self.page.locator("#explore-search-input")
        await field.fill("no <b>matches</b>")
        await field.press("Enter")
        await self.settled()
        notice = self.page.get_by_role("status").filter(has_text="No matches")
        await expect(notice).to_have_text(
            "No matches for “no <b>matches</b>”. The full tree is shown."
        )
        await expect(self.page.locator("#class-tree-root > .tree-node")).to_have_count(2)
        await self.search("alpha")
        await expect(notice).to_have_count(0)

    async def test_failed_branch_shows_one_error_and_retries_in_place(self):
        await self.open()
        branch = "/taxonomy/tree/data"
        errors = self.node("c-root").locator(".tree-error-row")
        self.fixtures.fail_next(branch)
        await self.expand("c-root")
        await expect(errors).to_have_count(1)
        await self.expand("c-root")
        self.fixtures.fail_next(branch)
        await self.expand("c-root")
        await expect(errors).to_have_count(1)
        await errors.get_by_role("button", name="Retry").click()
        await expect(self.node("c-alpha")).to_be_visible()
        await expect(errors).to_have_count(0)

    async def test_highlighted_preferred_label_keeps_its_own_parentheses(self):
        await self.open()
        hit = self.fixtures.iri("c-alpha")
        search = self.fixtures.search

        def with_preferred_label(query, section):
            result = search(query, section)
            if section == "class" and hit in result["tree"]["nodes"]:
                result["tree"]["nodes"][hit].update(
                    preferred_label="Alpha (common law)", match_field="preferred_label"
                )
            return result

        self.fixtures.search = with_preferred_label
        await self.search("alpha")
        await expect(self.node("c-alpha").locator(".preflabel-annotation")).to_have_text(
            "(Alpha (common law))"
        )

    async def test_the_tab_names_the_open_entity(self):
        await self.open()
        await expect(self.page).to_have_title("FOLIO Ontology Explorer")
        await self.expand("c-root")
        for name, title in (
            ("c-alpha", "Alpha Concept - FOLIO Ontology Explorer"),
            ("p-root", "Relation Topics - FOLIO Ontology Explorer"),
        ):
            await self.choose(name)
            await expect(self.page).to_have_title(title)
        await self.page.go_back()
        await expect(self.page).to_have_title("Alpha Concept - FOLIO Ontology Explorer")
        await self.page.reload()
        await expect(self.page).to_have_title("Alpha Concept - FOLIO Ontology Explorer")
        await self.settled()
        await self.page.go_back()
        await expect(self.page).to_have_title("FOLIO Ontology Explorer")
