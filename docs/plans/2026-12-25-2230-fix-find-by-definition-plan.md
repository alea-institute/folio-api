---
title: Find a concept by its definition
date: 2026-12-25
type: fix
---

# Find a concept by its definition

## Problem

A visitor who knows what a concept means, but not its name, finds nothing. In the explorer and on the search page, "leases or lets a property", copied from the definition of Lessor, has no matches. The API ranks definitions at `/search/definition`, but no page uses it.

## Change

1. Give `/taxonomy/tree/search` an `in_definitions` option. Without it, the route answers as before.
2. When no name matches, the explorer asks for definitions, says so, and selects the best one.
3. The search page does the same, and the suggestion list says that Enter searches definitions.
4. Leave single letters out of that search, because they match unrelated definitions.

## Checks

- `tests/routes/test_tree_search.py` and `tests/routes/test_basic_search.py` search for words that only definitions hold.
- `tests/browser/tree_feedback_browser.py` checks the message, the selection, and the next search.
