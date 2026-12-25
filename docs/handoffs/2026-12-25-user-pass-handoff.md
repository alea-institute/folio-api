# User pass handoff, 2026-12-25

Public path: `docs/handoffs/2026-12-25-user-pass-handoff.md`. There is no private companion.

## State

After pull requests #59 to #96 merged, this pass used the whole as a developer and as a reader would. It produced twelve branches, each with one pull request for one cause. A trial merge in this order had no conflicts, and every suite passed on the result.

1. `claude/fix-error-detail`: every JSON error's text in `detail`
2. `claude/docs-answer-schemas`: a schema for every JSON answer; stacks on 1
3. `claude/docs-search-limits`: every parameter explained, and search summaries that match the server; stacks on 2
4. `claude/fix-graph-short-id`: the entity graph by every documented identifier; stacks on 3
5. `claude/fix-cors-rate-headers`: rate-limit headers that a browser client can read
6. `claude/perf-source-tree`: resident memory after startup from 510 to 344 MB
7. `claude/fix-suggestion-iri`: a visible address on each search suggestion
8. `claude/fix-search-enter`: Enter in the header search; stacks on 7
9. `claude/fix-copy-feedback`: one copy button that confirms
10. `claude/fix-download-links`: download buttons that stay on the same server
11. `claude/fix-explorer-loading`: progress messages in the Explorer
12. `claude/fix-explorer-title`: the open entry's name in the browser tab

## Measurements

One server process with both ontologies, on four processors:

- Startup takes 4.3 to 4.7 seconds. Reading the FOLIO file and warming the search index take about half of it.
- The slowest routes are the widest searches. `/taxonomy/tree/search?query=an` takes about 120 ms and returns 5.5 MB. `/search/prefix?query=an` takes about 60 ms and returns 9.1 MB. Writing the JSON takes about a quarter of the first and most of the second. No single step stood out as waste.
- Looking up an unknown identifier scans every entry. A faster scan saved about 2 ms of 5, too little for a pull request.

## Constraints

- Merge each parent branch before the branch that stacks on it. Check that GitHub has moved the child's base to `main`.
- The repository squashes merges. A child may then show its parent's changes as a conflict; merge `main` into the child, and do not rewrite its history.
- Public addresses, existing fields, types, defaults, and limits stay as they are.
- The accessible graph controls, the minimap, pull request #51, issues #17 and #67, and accent-blind search wait for the owner.

## Not reached

- A search in the Explorer is not in the address, so it cannot be shared by link.
- After a reload, the Explorer shows Details even if the Entity Graph tab was open.
- `/search/query` has no way to ask for the next page; a client can only raise `limit`.
- The header search suggestions expose no list or option roles to a screen reader.
- Entity pages skip a heading level, and `/favicon.ico` returns 404.
- `/connections` returns 404 for a subject address that ends in a slash.
- The site has no dark theme. Under a dark system setting the pages stay light.
- No test used a real screen reader, a real LLM provider, or a real phone.

## Next step

Merge the twelve pull requests in the order above, then compare the server's memory before and after the deploy.
