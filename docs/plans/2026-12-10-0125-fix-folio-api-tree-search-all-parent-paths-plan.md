---
title: Keep all visible ancestor paths in tree search
type: fix
date: 2026-12-10
artifact_contract: ce-unified-plan/v1
product_contract_source: ce-plan-bootstrap
execution: code
---

# Keep all visible ancestor paths in tree search

## Goal Capsule

An exact search for a leaf with multiple parents shows each visible route from a root to the leaf. The worker delivers local commits and test evidence in the assigned worktree. The orchestrator owns publication.

## Product Contract

The taxonomy and property tree-search routes stop at the first resolvable parent. The existing synthetic search for `signal` masks the problem because both parents match independently.

### Requirements

- R1. Both tree-search routes return all resolvable visible ancestor paths for the shared leaf.
- R2. The direct hit alone has match metadata for an exact leaf query. Keep the current payload, alphabetical child order, full child counts, and hidden-root counts.
- R3. Property matches and ancestors respect the existing hidden-branch policy.

## Planning Contract

- KTD1. Walk parent links iteratively from the search results and track visited IRIs across the traversal. A converging branch can reuse an ancestor node while the existing edge-building pass retains each parent-child relationship.
- KTD2. Keep search matching, visibility rules, and tree serialization in their existing routes. Skip OWL sentinel roots and unresolved parents during traversal.

## Implementation Units

### U1. Cover and retain both parent paths

- **Files** `tests/routes/test_synthetic_tree_graph.py`, `folio_api/routes/taxonomy.py`, and `folio_api/routes/properties.py`.
- **Execution note** Add the exact `shared signal` cases first and demonstrate the missing parent on the unchanged routes.
- **Approach** Apply KTD1 and KTD2 to satisfy R1–R3.
- **Test scenarios** Both exact queries return one match, one common root with both parents in label order, and the shared leaf under each parent. Assert match fields, child counts, the omitted-root count, and pruning of the unrelated sibling. Retain the broad-query assertions that also exercise hidden properties.

## Verification Contract

Run the synthetic suite and the README's full offline API suite and JUnit checker with the existing interpreter. Record test counts and exit statuses, and compare any unexpected failures with the base.

## Definition of Done

The exact-match cases fail on the base and pass with the fix. The committed changes are limited to the plan, the synthetic test, and the two tree-search routes. The untracked worker report records the commits and verification results.
