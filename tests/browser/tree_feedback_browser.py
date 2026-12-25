"""The explorer tells the reader what happened, and arrow keys follow what is shown."""

from playwright.async_api import expect
from support import ORIGIN, ExplorerBrowserCase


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

    async def test_words_of_a_definition_find_a_class(self):
        await self.open()
        field = self.page.locator("#explore-search-input")
        await field.fill("meaning")
        await field.press("Enter")
        await self.settled()
        await expect(self.page.locator("#search-match-count")).to_have_text(
            "No name matches “meaning”. Closest definitions: 1"
        )
        await self.selected("c-beta")
        await self.page.reload()
        await self.settled()
        await self.search("alpha")
        await self.selected("c-alpha")
        await expect(self.page.locator("#search-match-count")).not_to_contain_text("definitions")

    async def test_a_slow_first_load_says_so(self):
        roots = self.fixtures.hold("/taxonomy/tree/data")
        await self.page.goto(f"{ORIGIN}/explore/tree")
        notice = self.page.get_by_role("status").filter(has_text="Loading...")
        await expect(notice).to_be_visible()
        await roots.wait()
        await expect(notice).to_be_visible()
        roots.release()
        await self.settled()
        await expect(notice).to_be_hidden()

    async def test_the_page_says_it_is_loading_before_its_scripts_arrive(self):
        await self.page.route("**/unified_tree.js*", lambda route: route.abort())
        await self.page.goto(f"{ORIGIN}/explore/tree")
        await expect(
            self.page.get_by_role("status").filter(has_text="Loading...")
        ).to_be_visible()

    async def test_a_slow_search_says_so_until_it_ends(self):
        await self.open()
        answer = self.fixtures.hold("/taxonomy/tree/search")
        field = self.page.locator("#explore-search-input")
        await field.fill("alpha")
        await field.press("Enter")
        notice = self.page.get_by_role("status").filter(has_text="Searching...")
        await expect(notice).to_be_visible()
        answer.release()
        await self.settled()
        await expect(notice).to_be_hidden()
        await expect(self.node("c-alpha")).to_be_visible()

    async def test_a_slow_search_without_matches_keeps_that_message(self):
        await self.open()
        answer = self.fixtures.hold("/taxonomy/tree/search")
        field = self.page.locator("#explore-search-input")
        await field.fill("nothing")
        await field.press("Enter")
        status = self.page.locator("#tree-history-notice")
        await expect(status).to_have_text("Searching...")
        answer.release()
        await self.settled()
        await expect(status).to_have_text(
            "No matches for “nothing”. The full tree is shown."
        )

    async def test_a_failed_first_load_keeps_its_message_and_retry(self):
        self.fixtures.fail_next("/taxonomy/tree/data")
        await self.page.goto(f"{ORIGIN}/explore/tree")
        notice = self.page.locator("#tree-history-notice")
        await expect(notice).to_contain_text("This view could not be restored.")
        # Longer than the delay before a busy message.
        await self.page.wait_for_timeout(600)
        await expect(notice).to_contain_text("This view could not be restored.")
        await notice.get_by_role("button", name="Retry").click()
        await self.settled()
        await expect(notice).to_be_hidden()
        await expect(self.node("c-root")).to_be_visible()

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
