# Visitor pass handoff, 2026-12-25

Public path: `docs/handoffs/2026-12-25-visitor-pass-handoff.md`. There is no private companion.

## State

After pull requests #97 to #112 merged, this pass walked the site as a visitor who knows law but not ontologies, and compared every documented example with a live answer. Each branch holds one cause. All of them merged together without a conflict in a trial.

1. `claude/fix-graph-load-error`: a damaged download no longer blames the server, and Retry recovers
2. `claude/fix-find-by-definition`: a search with no matching name shows the closest definitions
3. `claude/fix-top-level-parent`: no unnamed parent above top-level concepts
4. `claude/fix-explorer-download`: named files to download from every view of a concept
5. `claude/fix-tree-link`: the Tree button opens the tree at the concept
6. `claude/fix-link-api-docs`: a footer link to the API documentation
7. `claude/fix-keyboard-to-details`: a skip link past the tree, and a focus that stays in place
8. `claude/fix-field-examples`: no model argument that the next major Pydantic release removes
9. `claude/fix-api-examples`: documented examples that match live answers; stacks on 8
10. `claude/fix-route-descriptions`: route descriptions written for callers; stacks on 9
11. `claude/fix-readme-local-address`: the address where a local copy answers
12. `claude/fix-docker-provider-keys`: every documented provider key reaches the container
13. `claude/fix-vllm-without-key`: a vLLM server that needs no key
14. `claude/format-routes`: Black on seven route modules; merge last

## The graph load error

A reviewer once saw "The server returned an error" although the server had answered 200. That exact failure did not come back in 96 graph loads across eight throttled browsers, 24 repeats of the failing test, or five concurrent suite runs. A slow connection alone does not cause it: at slow 3G the graph took 37 seconds and then appeared. A damaged or interrupted download of the graph or of its layout script does show that message, and a damaged script also left Retry without effect. Branch 1 fixes both. It is the likely cause, not a proven one.

## Types

mypy reported 36 errors. Thirteen of them pointed at one real fault, which branch 8 fixes. The other 23 are loose annotations, such as a parameter that accepts `None` without saying so; the code handles each case.

## Constraints

- Merge 8, 9, and 10 in that order, and 14 last. The others merge in any order.
- If another change reaches the seven route modules first, run Black 24.10.0 on them again rather than resolving conflicts by hand.
- Accent-blind search, the accessible graph controls, the minimap, pull request #51, and issues #17 and #67 wait for the owner.

## Not reached

- 47 other Python files, mostly tests, are not in Black's format.
- The items under "Not reached" in the user pass handoff still stand.
- No test used a real screen reader, a real phone, a real LLM provider, or a running Docker daemon.

## Next step

Merge the pull requests in the order above. Then search the live explorer for "leases or lets a property" and download Lessor from its details.
