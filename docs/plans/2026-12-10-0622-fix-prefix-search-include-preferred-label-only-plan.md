---
title: Find Classes by Preferred or Alternate Label in Prefix Search - Plan
type: fix
date: 2026-12-10
artifact_contract: ce-unified-plan/v1
product_contract_source: ce-plan-bootstrap
execution: code
---

# Find Classes by Preferred or Alternate Label in Prefix Search - Plan

## Goal Capsule

Let callers find classes by their preferred or alternate labels when the prefix provider supplies no match.

## Product Contract

### Summary

Admit classes to the shared substring index when they have any usable label. Return the original label fields in `/search/prefix` responses.

### Problem Frame

`folio_api/label_index.py` extracts ordinary, preferred, and alternate labels, but its class admission rule requires an ordinary label. This prevents the substring fallback from finding classes whose only usable labels come from the other fields.

### Requirements

- R1. Index classes with at least one usable label and exclude classes whose label fields are all absent or empty.
- R2. Return matching classes with their original `label`, `preferred_label`, and `alternative_labels` fields.
- R3. Preserve prefix priority, index order, IRI deduplication, and the independent result caps.

## Planning Contract

### Key Technical Decisions

- KTD1. Use the extracted fields to decide class admission at construction time. This keeps eligibility and matching aligned and extracts fields once per class. Keep the property index's existing admission policy.
- KTD2. Keep matching and result collection in the shared index. The route already returns the original class model, and taxonomy search already uses the same class index.

## Implementation Units

### U1. Admit classes with usable labels

**Covers** R1–R3.

**Files** `folio_api/label_index.py`, `tests/test_label_index.py`, and `tests/routes/test_prefix_bounded_scan.py`.

**Execution note** Run the new tests against the existing implementation before changing production code. Update the index parity oracle to match the supported class fields.

**Test scenarios**

- Mount the search router with a synthetic ontology whose prefix provider returns no hits. Query an interior substring shared by a preferred-label-only class and an alternate-label-only class. Verify response order and the original label fields through HTTP serialization.
- Build a class index containing a record with only empty or missing label fields and verify the index excludes it.
- Re-run the existing prefix-limit and index parity coverage for ordering, duplicate IRIs, caps, and matching with and without the per-field fallback.

## Verification Contract

Use the main checkout's installed Python environment with source imports from the assigned worktree. Run focused tests serially before committing. Compare environment failures with the base using the same invocation. The worker's resource limit defers the full documented API suite to the orchestrator.

## Definition of Done

Commit the plan, fix, and tests locally and record the regression, verification results, and host gate in `WORKER-REPORT.md`.
