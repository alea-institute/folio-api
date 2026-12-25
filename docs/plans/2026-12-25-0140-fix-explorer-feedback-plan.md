---
title: Tell explorer readers what happened
type: fix
date: 2026-12-25
artifact_contract: ce-unified-plan/v1
product_contract_source: ce-plan-bootstrap
execution: code
---

# Tell explorer readers what happened

## Goal Capsule

The explorer explains an empty search, offers one retry for a failed branch, and moves the selection only through rows that are on screen.

## Product Contract

### Problem Frame

A search with no matches clears the box and restores the tree without a word. Each failed expansion adds another “Error loading” line and no way to retry in place. Arrow keys select rows hidden inside collapsed branches. A highlighted preferred label loses its own parentheses.

### Requirements

- R1. Say when a search finds nothing, and name the query.
- R2. Keep the existing return to the full tree, with an empty box and no selection.
- R3. Show at most one error per branch, with a Retry button.
- R4. Move to the next or previous visible row, also when the selected row sits inside a collapsed branch.
- R5. Keep parentheses that belong to a preferred label.

## Planning Contract

KTD1. Show the message in the existing status notice, which screen readers announce. Rejected: an alert dialog, which interrupts typing.

KTD2. Share the filtered tree's Retry row. Rejected: a second style of error.

KTD3. Test for a rendered box to find visible rows. Rejected: checking each ancestor's class, which misses collapsed sections.

## Implementation Units

### U1. Reproduce

Add `tests/browser/tree_feedback_browser.py` with one case per requirement.

### U2. Correct the script

Edit `folio_api/static/js/unified_tree.js`.

## Verification Contract

Run the new tests against the original source first and record the failures. Then run the full API suite, the history browser modules, and the entity graph browser modules on the pushed commit.

## Definition of Done

All five browser cases fail on `main` and pass here.
