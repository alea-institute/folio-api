# Defect pass handoff, 2026-12-25

Public path: `docs/handoffs/2026-12-25-defect-pass-handoff.md`. There is no private companion.

## State

Eighteen branches, each with one pull request for one cause. Most stack on an open `claude/drain-1224-*` branch, because they change a file that it changes. A trial merge of the ten drain branches and then these eighteen, in this order, had no conflicts.

1. `claude/fix-property-json`: a property's relationships in `GET /{id}`
2. `claude/perf-tree-search`: tree search built in one pass, with a fixed order
3. `claude/fix-query-branch-names`: both names of each branch in `/search/query`
4. `claude/fix-phone-details`: details in view after a tap on a phone
5. `claude/fix-tree-keyboard`: explorer tree by keyboard and screen reader
6. `claude/fix-basic-search`: a results page for the form without JavaScript
7. `claude/fix-label-index-refresh`: label index rebuilt after an in-place refresh
8. `claude/fix-head-requests`: `HEAD` answered wherever `GET` works
9. `claude/fix-llm-failure-status`: 503 when the LLM provider fails
10. `claude/fix-health-unavailable`: 503 from the health route without an ontology
11. `claude/fix-connections-filters`: displayed property names in `/connections`
12. `claude/fix-property-jsonld-links`: property relations as links in JSON-LD
13. `claude/fix-decomposed-accents`: accented names in either Unicode form
14. `claude/fix-search-tie-order`: same results for the same label or definition search
15. `claude/fix-openapi-responses`: OpenAPI document that matches the routes
16. `claude/fix-page-phone-width`: property pages that fit a phone
17. `claude/fix-search-hint-label`: search hint hidden from screen readers
18. `claude/fix-text-contrast`: text contrast at WCAG AA

## Constraints

- Merge each parent branch before the branch that stacks on it. Check that GitHub has moved the child's base to `main`.
- The repository squashes merges. A child may then show its parent's changes as a conflict; merge `main` into the child, and do not rewrite its history.
- Public addresses, existing fields, and the numbers in `/taxonomy/branches` stay as they are.
- The accessible graph controls, the minimap, and pull request #51 wait for the owner, as do issues #17 and #67.

## Not reached

- Search does not match "Québec" to "Quebec". Ignoring accents changes what counts as a match, so the owner decides.
- The header search suggestions work from the keyboard, but expose no list or option roles to a screen reader.
- The copy button in the explorer's details gives no feedback, and the entity pages confirm a copy with a browser alert.
- `/connections` returns 404 for a subject address that ends in a slash.
- `/favicon.ico` returns 404.
- Entity pages skip a heading level.
- `/search/llm/expanded` may still order equal scores at random. folio-python should break ties in its search index.
- No test used a real screen reader, a real LLM provider, or a real phone.

## Next step

Merge the ten drain pull requests in their own order, then these eighteen in the order above.
