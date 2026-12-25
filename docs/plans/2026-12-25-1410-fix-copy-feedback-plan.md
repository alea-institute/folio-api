---
title: One copy button that confirms
date: 2026-12-25
type: fix
---

# One copy button that confirms

## Problem

Four places copy an entity's address in three ways. The explorer's button says nothing, whether the copy works or fails. The entity pages open a browser alert, which takes the keyboard focus, and log a failure to the console alone. A shared script with better feedback exists, but each page overrides it.

## Change

1. Make `copy_iri.js` the only copy code.
2. Swap the icon for a check mark for two seconds, and announce the result to screen readers.
3. Show a message when the copy fails, as it must on a page without HTTPS.

## Checks

- `tests/browser/page_copy_browser.py` presses the button in all four places, with and without a clipboard.
