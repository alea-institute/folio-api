---
title: List each branch class once
type: fix
date: 2026-12-25
artifact_contract: ce-unified-plan/v1
product_contract_source: ce-plan-bootstrap
execution: code
---

# List each branch class once

## Goal Capsule

Each `/taxonomy/*` branch lists a class once, whatever `max_depth` the caller asks for.

## Product Contract

### Problem Frame

The library's branch getters walk by parent and return a class once per parent path. At `max_depth=16`, `/taxonomy/document_artifact` returns 2,796 rows for 1,539 classes. The semantic search routes send the same repeated classes to the LLM.

### Requirements

- R1. Return each class once, in first-seen order.
- R2. Return the same set of classes as before at every depth.
- R3. Send each class to semantic search once.

## Planning Contract

KTD1. Remove repeats in the API, in `folio_compat.unique_classes`. Rejected: waiting for a library release, because the pinned library keeps the defect.

KTD2. Wrap each call at its route. Rejected: patching the library's getters at startup, which would hide the change from readers.

## Implementation Units

### U1. Reproduce

Compare every branch route at depths 2 and 16 with its set of unique IRIs in `tests/routes/test_branch_duplicates.py`.

### U2. Remove repeats

Wrap 23 taxonomy calls and 19 semantic search calls.

## Verification Contract

Run the new tests against the original source first and record the failures. Then run the full API suite, the history browser modules, and the entity graph browser modules on the pushed commit.

## Definition of Done

No branch route repeats a class, and each keeps its full set.
