---
title: Hide property search results with any hidden ancestor
type: fix
date: 2026-12-10
artifact_contract: ce-unified-plan/v1
product_contract_source: ce-plan-bootstrap
execution: code
---

# Hide property search results with any hidden ancestor

## Goal Capsule

**Objective** Property tree search omits a property whenever any of its ancestors is a configured hidden root.

**Means** Walk all reachable parent branches using KTD1.

**Delivery** Implement and test in the assigned worktree. The worker commits locally and the orchestrator owns full-suite verification and delivery. Stop if GitHub main already contains the fix.

## Product Contract

### Summary

Property tree search respects hidden roots regardless of parent order and returns results when the parent graph contains a cycle.

### Problem Frame

On main at `4603de1`, `_is_in_hidden_branch` in `folio_api/routes/properties.py` follows the first resolved parent and abandons the others. A matching property can then appear in the tree despite also descending from a hidden root.

### Requirements

- R1. Exclude a matching property from the matches and tree when either of its two direct parents leads to a configured hidden root.
- R2. Retain a visible neighboring match and the existing visible paths for matches with multiple visible parents.
- R3. Complete the search when a reachable parent chain contains a cycle.

## Planning Contract

### Key Technical Decisions

- KTD1. Use an iterative walk and track visited IRIs per property check so cycles and shared ancestors terminate. Keep the existing OWL top-property exception and skip unresolved parents while honoring configured hidden IRIs.
- KTD2. Exercise the HTTP route with the existing offline OWL graph and set parent order explicitly on the parsed test property. This makes the regression independent of RDF statement order.

## Implementation Units

### U1. Cover hidden ancestry and fix traversal

**Requirements** R1–R3. This is a single unit with no implementation dependencies.

**Files** `tests/routes/test_synthetic_tree_graph.py`, `tests/fixtures/synthetic_tree_graph.owl`, `folio_api/routes/properties.py`.

**Approach** Add a two-parent property and a visible neighbor that match the same query. Add a cycle to the visible parent branch in a test case. Update the hidden-root predicate using KTD1 and use the existing visible-path assertions to verify R2.

**Execution note** Run the new regression cases against the unchanged predicate before editing it.

**Test scenarios**

- Search with the visible parent first and then the hidden branch first. The visible neighbor appears, and the mixed-ancestry property is absent from both results and tree nodes.
- Search with a cycle on the visible branch and check that the HTTP response completes with the same visibility results.
- Run the existing exact-leaf search and check that a match with two visible parents appears under both.

## Verification Contract

Run the synthetic tree and graph test module serially with the installed interpreter and local fixture. Record the expected failure on the unchanged predicate and the focused pass before committing. The orchestrator runs the full API suite documented in `README.md`.

## Definition of Done

Both parent orders and cyclic input pass the route assertions, the existing synthetic route cases remain green, and the worker report records both local commits and the pending full-suite gate.
