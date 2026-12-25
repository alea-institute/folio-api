# Weekly drain handoff, 2026-12-25

Public path: `docs/handoffs/2026-12-25-weekly-drain-handoff.md`. There is no private companion.

## State

Ten branches, each with one focused pull request against `main` at `b37029b`. Merge them in this order; a trial merge in this order had no conflicts.

1. `claude/drain-1224-docs-examples`: README paths, settings, and examples
2. `claude/drain-1224-property-xml`: escaped property XML
3. `claude/drain-1224-unknown-identifiers`: 404 for partial identifiers
4. `claude/drain-1224-not-found-page`: readable 404 page for `/html`
5. `claude/drain-1224-page-links`: entity links that reach a page
6. `claude/drain-1224-tree-paths`: class paths that start at a visible root
7. `claude/drain-1224-branch-duplicates`: one row per branch class
8. `claude/drain-1224-search-errors`: 422 and 503 for searches that cannot run
9. `claude/drain-1224-fuzzy-query`: batched fuzzy search
10. `claude/drain-1224-explorer-feedback`: explorer messages, retry, and arrow keys

## Constraints

- Documented response shapes stay as they are.
- The accessible graph controls, the minimap, and pull request #51 wait for the owner, as do issues #17 and #67.

## Not reached

- `GET /{id}` returns a property in the class shape and drops its domain, range, and parents. A fix changes a documented shape, so the owner decides.
- `/taxonomy/branches` counts direct children only, though its description says concept counts.
- Tree search is the next slowest cold endpoint: 96 ms and 4.1 MB for `co` before the cache holds it.
- On a phone, choosing a term updates details below the fold.
- The search form for browsers without JavaScript posts to `/search`, which does not exist.
- `LabelIndex` would go stale if a future change refreshed the ontology in place. Nothing does so today.

## Next step

Review and merge in the order above. After each merge, let CI finish on the next pull request.
