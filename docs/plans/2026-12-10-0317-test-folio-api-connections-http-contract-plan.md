---
title: FOLIO Connections HTTP Contract - Plan
type: test
date: 2026-12-10
artifact_contract: ce-unified-plan/v1
product_contract_source: ce-plan-bootstrap
execution: code
---

# FOLIO Connections HTTP Contract - Plan

## Goal Capsule

Verify the existing `GET /connections` API offline on the assigned branch. Local commits and verification go to the orchestrator for integration.

## Product Contract

### Summary

Add an HTTP-level test for the response and the arguments the route passes to FOLIO.

### Problem Frame

`folio_api/routes/connections.py` resolves full and short subject identifiers and formats semantic triples. The test tree on upstream `ee812a9` has no connections route coverage. `tests/routes/test_synthetic_tree_graph.py` provides an in-process pattern for other routers.

### Requirements

- R1. A full subject IRI and its short identifier each return HTTP 200 and the exact array of triples with subject, property and object IRI and label fields.
- R2. The route passes the canonical subject IRI and optional property and object parameters to FOLIO. A query with no matching connections returns HTTP 200 and an empty array.
- R3. A missing subject returns HTTP 404 and an error naming the original query value.
- R4. The focused suite runs on the installed Python environment without app startup or ontology downloads.

## Planning Contract

### Key Technical Decisions

- KTD1. Mount the real connections router on a minimal FastAPI app and use HTTPX's async ASGI transport, as in the neighboring synthetic router suite.
- KTD2. Put a typed recording FOLIO fixture on app state. Resolve only full IRIs in the fixture so a short identifier exercises the route's prefix fallback. Record lookup and search calls to verify normalization and filter forwarding.

## Implementation Units

### U1. Add the offline HTTP cases

**File** `tests/routes/test_connections_contract.py`.

**Execution note** Write the HTTP assertions first, then add the fixture and router setup.

- Send the same subject by full IRI and short identifier. Assert HTTP 200, the exact JSON triple and the canonical subject passed to FOLIO with both filters omitted.
- Send property and object filters independently and together. Assert the exact forwarded arguments and an empty JSON array for the fixture's empty search result.
- Send an unknown full IRI and unknown short identifier. Assert the status and error body and verify that neither reaches the search method.

## Verification Contract

Run the new test module alongside `tests/routes/test_synthetic_tree_graph.py` with `--noconftest`. Run the full API suite and JUnit checker documented in `README.md` before each commit. Compare any failures with the branch base using the same environment and record host gates that could not run in the worker.

## Definition of Done

The focused cases pass offline. The plan and test are committed on the assigned branch, and the worker report records the test counts, exit statuses and any remaining host checks.
