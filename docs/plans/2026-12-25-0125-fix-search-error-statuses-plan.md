---
title: Answer bad and unavailable searches with the right status
type: fix
date: 2026-12-25
artifact_contract: ce-unified-plan/v1
product_contract_source: ce-plan-bootstrap
execution: code
---

# Answer bad and unavailable searches with the right status

## Goal Capsule

A search that cannot run tells the caller why, with a 4xx or 503 rather than a 500.

## Product Contract

### Problem Frame

Structured search passes the pattern straight to `re`, so `match_mode=regex` with an unclosed bracket returns 500. A server with no LLM provider answers every `/search/llm/*` branch route with 500.

### Requirements

- R1. Return 422 in FastAPI's standard error shape for an invalid regular expression, and name the parameter.
- R2. Return 503 with a plain explanation when no LLM provider is configured.
- R3. Keep the documented empty result for queries outside the length limits.
- R4. Change no successful response.

## Planning Contract

KTD1. Check for the LLM in a router dependency. Rejected: a check in each of 19 routes, which a new route could omit.

KTD2. Use 503. Rejected: an empty 200, which reads as no match.

KTD3. Raise `RequestValidationError` for a bad pattern. Rejected: a 400 with a new body, which clients would need to parse separately.

## Implementation Units

### U1. Reproduce

Cover both failures, the length limits, and valid patterns in `tests/test_search_errors.py`.

### U2. Check first

Add `require_llm`, `llm_router`, and `check_patterns` in `folio_api/routes/search.py`.

## Verification Contract

Run the new tests against the original source first and record the failures. Then run the full API suite, the history browser modules, and the entity graph browser modules on the pushed commit. Compare the OpenAPI document with `main`; only 503 responses may differ.

## Definition of Done

No tested input returns 500, and the OpenAPI difference is limited to the new 503 entries.
