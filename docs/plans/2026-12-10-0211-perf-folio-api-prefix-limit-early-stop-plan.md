---
title: Short-Circuit Capped FOLIO API Autocomplete Scans - Plan
type: perf
date: 2026-12-10
artifact_contract: ce-unified-plan/v1
product_contract_source: ce-plan-bootstrap
execution: code
---

# Short-Circuit Capped FOLIO API Autocomplete Scans - Plan

## Goal Capsule

Reduce work for capped autocomplete requests and keep their existing results. Deliver local commits and verification evidence in the assigned worktree for orchestrator review.

## Product Contract

### Problem Frame

`folio_api/routes/search.py` collects every prefix and substring result before slicing the class and property lists. Small autocomplete caps can therefore trigger scans of the entire label index.

### Requirements

- R1. Skip the indexed class scan when ranked prefix matches fill the class quota. Otherwise stop the class scan when enough new class IRIs have been accepted.
- R2. Stop the property scan at its own quota and preserve index order and duplicate property entries.
- R3. Keep capped results equal to independently sliced uncapped arrays. Preserve case-variant prefix priority, class deduplication, the uncapped response, and limit validation.

## Planning Contract

- KTD1. Keep the current ranked prefix merge. Slice the merged list first for a capped request, then pass its unfilled quota into the class matcher and the original cap into the property matcher.
- KTD2. Bound consumption of the lazy matches in `folio_api/label_index.py` after optional IRI deduplication. Apply the same bound to the indexed and per-field predicates. An omitted bound keeps the shared taxonomy caller's scan behavior.

## Implementation Units

### U1. Bound the two label scans

**Covers** R1–R3.

**Files** `tests/routes/test_prefix_bounded_scan.py`, `folio_api/routes/search.py`, and `folio_api/label_index.py`.

**Execution note** Add the route tests before changing production code. Confirm the existing scans read past the quota.

**Test scenarios**

- Mount the search router on a small FastAPI application with a synthetic ontology. Count entries visited in both cached label-index collections across uncapped and capped requests.
- Cap classes below or at the ranked prefix count and verify that zero index entries are read for classes while the property scan fills its own cap.
- Leave room after the prefix matches. Put nonmatches, prefix duplicates, and duplicate substring IRIs ahead of the cutoff, followed by a tail. Verify the class scan stops at the last distinct accepted match and the property scan stops at its independent quota.
- Exercise an oversized cap and the per-field fallback for a query containing a NUL. Compare full response objects with uncapped slices and check order and counts.

## Verification Contract

Run the focused test with the installed interpreter and this worktree on `PYTHONPATH`.

```bash
python -m pytest -q -p no:cacheprovider --noconftest tests/routes/test_prefix_bounded_scan.py
```

Run the full API suite and JUnit validation documented in `README.md` with the same installed environment. Compare failures with the branch base under equivalent conditions.

## Definition of Done

The plan, implementation, and focused tests are committed locally. The untracked worker report lists the test results and any remaining orchestrator verification.
