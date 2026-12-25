---
title: Score fuzzy structured searches in batches
type: perf
date: 2026-12-25
artifact_contract: ce-unified-plan/v1
product_contract_source: ce-plan-bootstrap
execution: code
---

# Score fuzzy structured searches in batches

## Goal Capsule

The slowest endpoint in the full-ontology profile answers sooner, with the same results in the same order.

## Product Contract

### Problem Frame

`/search/query?match_mode=fuzzy` had the highest median in the profile: about 180 ms for an `any_text` filter with few matches. The library calls RapidFuzz once per text field, about 94,000 calls, and holds the event loop throughout.

### Requirements

- R1. Return the same classes in the same order as `FOLIO.query`.
- R2. Keep common queries, which fill their limit early, about as fast as before.
- R3. Leave other match modes and branch, parent, and country filters on the library path.

## Planning Contract

KTD1. Score 512 classes per RapidFuzz call. Rejected: scoring the whole ontology at once, which slows queries that stop early.

KTD2. Rejected: moving the scan to a thread. The scan holds the interpreter lock for much of its time, and the total cost stays.

KTD3. Rejected: a prebuilt lowercase index, which adds memory and must follow every ontology load.

## Implementation Units

### U1. Pin equivalence

Compare the endpoint with `FOLIO.query` over 20 filter sets, and require that scarce matches avoid the per-field path.

### U2. Batch the scan

Add `folio_api/structured_query.py` and call its `query_classes` from the `/search/query` route.

## Verification Contract

Run the new tests against the original source first and record the failures. Then run the full API suite, the history browser modules, and the entity graph browser modules on the pushed commit. Report the median of 21 runs before and after.

## Definition of Done

The equivalence tests pass, and the worst case drops by more than half.
