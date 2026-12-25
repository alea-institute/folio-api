---
title: Make the explorer tree work from the keyboard
type: fix
date: 2026-12-25
artifact_contract: ce-unified-plan/v1
product_contract_source: ce-plan-bootstrap
execution: code
---

# Make the explorer tree work from the keyboard

## Goal Capsule

A reader who uses a keyboard or a screen reader can enter the tree, move through it, open branches, and choose a term.

## Product Contract

### Problem Frame

Tree rows and the two section headers are plain elements with click handlers. Tab skips them, so a keyboard reader cannot choose a first term. Arrow keys work only after a mouse click or a link has selected a row, and they never scroll the row into view. Screen readers hear nested lists with no names, no levels, and no expanded or selected state. The page also takes arrow keys away from everything else: with a term selected, the arrows cannot scroll the details, and Alt+Left cannot go back.

### Requirements

- R1. Put each tree in the tab order as one stop, on the selected row or else the first visible row.
- R2. Support the usual tree keys: Up, Down, Home, End, Right, Left, Enter, and Space. Up and Down keep choosing the row they reach, as today.
- R3. Expose tree, treeitem, group, level, expanded, and selected state, with the row's label as its name.
- R4. Make the section headers buttons that report whether their section is open.
- R5. Name the search field, and announce the match count.
- R6. Leave arrow keys and browser shortcuts alone when focus is outside the tree and the page body.
- R7. Do not change the entity graph's controls.

## Planning Contract

KTD1. Use the ARIA tree pattern with a roving tab stop. Rejected: a button per row, which would add a tab stop for each of up to thousands of rows.

KTD2. Let selection follow Up and Down. Rejected: moving focus alone, which would change what the arrow keys do today.

KTD3. Set the attributes where each row is created, and move the tab stop once per frame. Rejected: rescanning the whole tree after each change, which costs a layout per branch when a reader expands every level.

KTD4. Keep the sibling and retry controls as buttons inside a tree item. Existing tests and readers find them by that role.

## Implementation Units

### U1. Reproduce

Add `tests/browser/tree_keyboard_browser.py`: tab order, each key, roles and states, section buttons, names, Alt+Left, and arrow keys in the details.

### U2. Describe rows

Add one helper in `folio_api/static/js/unified_tree.js` and call it from the three functions that create rows.

### U3. Move focus

Replace the key handler, and hold each tree's tab stop on a visible row.

### U4. Headers and search field

Turn the section headers in `folio_api/templates/jinja2/explore/tree.html` into buttons, and set their state in one function.

## Verification Contract

Run the new tests against the original source first and record the failures. Run the full API suite, the history browser modules, and the entity graph browser modules. Run axe on the explorer, plain and searched, and look at the page at 1440 and 390 pixels.

## Definition of Done

A reader can reach, search, open, and choose any term without a mouse, and axe reports no tree or name violations.
