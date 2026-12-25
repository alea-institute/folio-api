---
title: Lead class tree paths to a visible root
type: fix
date: 2026-12-25
artifact_contract: ce-unified-plan/v1
product_contract_source: ce-plan-bootstrap
execution: code
---

# Lead class tree paths to a visible root

## Goal Capsule

`GET /taxonomy/tree/path/{iri}` returns a path the explorer can open, for every class that has one, and always finishes.

## Product Contract

### Problem Frame

The route follows the first stored parent at each step. Ten FOLIO classes, including Employment Law and Municipal Law, list a parent from the hidden sandbox branch first. Their path starts at a root the tree never shows, so the explorer cannot reveal them. The same loop never ends if a class's parents form a cycle; #66 fixed that case for properties only.

### Requirements

- R1. Return a path that starts at a root shown in the tree whenever any parent chain reaches one.
- R2. Keep the first-parent path whenever it already reaches a visible root, and for classes with no visible root.
- R3. Finish on parent cycles and visit each class at most once.
- R4. Keep the response shape: `path`, a root-first array of `iri`, `label`, and `id`.

## Planning Contract

KTD1. Search parents depth first in stored order. The first-parent chain is the first one tried, so existing paths stay the same. Rejected: breadth-first search for the shortest path, which would move classes that already open correctly.

KTD2. Fall back to the first-parent chain for retired and draft classes. Rejected: a 404, which would break clients that read those paths today.

## Implementation Units

### U1. Reproduce

Add cycle, hidden-root, and two-parent cases to the synthetic graph tests, and real-ontology checks in `tests/routes/test_tree_paths.py`.

### U2. Search parents

Move the walk into `_path_from_root` in `folio_api/routes/taxonomy.py`.

## Verification Contract

Run the new tests against the original source first and record the failures. Then run the full API suite, the history browser modules, and the entity graph browser modules on the pushed commit.

## Definition of Done

The new cases fail on `main` and pass here. The explorer opens Employment Law in a real browser.
