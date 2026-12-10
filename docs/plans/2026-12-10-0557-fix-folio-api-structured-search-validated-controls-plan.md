---
title: Validate Structured Search Controls - Plan
type: fix
date: 2026-12-10
artifact_contract: ce-unified-plan/v1
product_contract_source: ce-plan-bootstrap
execution: code
---

# Validate Structured Search Controls - Plan

## Goal Capsule

Reject invalid structured search controls before the request reaches the graph. Use FastAPI query validation for both existing routes.

## Product Contract

### Problem Frame

Both structured search routes pass arbitrary mode strings and integer limits to the graph. Clients need consistent request validation for these controls.

### Requirements

- R1. Both routes accept `substring`, `exact`, `regex`, and `fuzzy`, with `substring` as the default.
- R2. Both routes accept positive integer limits and default to 20. Unsupported modes and nonpositive limits return FastAPI's HTTP 422 validation response without a graph call.
- R3. Existing filters still reach the same graph method, and successful responses retain their current payloads.

## Planning Contract

Define one shared string literal type for the modes in `folio_api/routes/search.py`. Use the positive lower bound already used by the prefix route in the same file. The graph receives ordinary strings and integers, and FastAPI generates the error response and query schema.

## Implementation Units

### U1. Exercise and validate both routes (R1–R3)

**Files** — Add `tests/test_structured_search_controls.py` and update `folio_api/routes/search.py`.

**Approach** — Write the tests first and run them against the existing handlers. Mount only the search router on a FastAPI app and use HTTPX's ASGI transport with a recording graph stub. Then apply the shared mode type and positive limit validation.

**Test scenarios**

- Each route returns HTTP 422 for an unknown mode and for limits of zero and minus one. Assert the query field in the validation detail and an empty graph call log.
- Each route forwards all four supported modes and a limit of one to its graph method. Capture all existing filters, including parsed booleans, and check a populated response.
- Omitting the controls forwards `substring` and 20 on both routes and preserves the successful response shape.

## Verification Contract

Run `tests/test_structured_search_controls.py` with the prepared Python interpreter. Before each commit, run the API suite and JUnit result checker documented in `README.md` with the same environment. Replay failures on the base and record the results. Use the host for any browser checks documented in `tests/browser/README.md` and `browser_tests/README.md`.

## Definition of Done

Both routes pass the focused regression test. Record suite results and any base failures in the worker report. Commit the plan and implementation by explicit path.
