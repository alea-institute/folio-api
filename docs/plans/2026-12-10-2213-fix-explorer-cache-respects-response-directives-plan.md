---
title: Honor Explorer Response Cache Directives - Plan
type: fix
date: 2026-12-10
artifact_contract: ce-unified-plan/v1
product_contract_source: ce-plan-bootstrap
execution: code
---

# Honor Explorer Response Cache Directives - Plan

## Goal Capsule

Honor the origin response's storage policy when the Explorer serves repeated requests from the shared in-process cache. Deliver one implementation unit with async regression coverage on the assigned branch for the orchestrator to review.

## Product Contract

### Problem Frame

On verified upstream `1874905`, `folio_api/response_cache.py` admits successful Explorer GET responses based on status, cookies, and size. It can replay a response that directs a shared cache to bypass storage or that depends on a request header absent from the cache key.

### Requirements

- R1. Bypass storage for responses with `private`, `no-store`, or `no-cache` Cache-Control directives, including qualified forms.
- R2. Bypass storage when any Vary field names an input the existing key cannot represent or contains `*`.
- R3. Preserve eligible GET hits, Set-Cookie exclusion, body budgets, and the effects of outer rate limiting and CORS.

## Planning Contract

### Key Technical Decisions

- KTD1. Check each Cache-Control and Vary field line at response start, before buffering the body. Match case-insensitive directive names and respect quoted Cache-Control values when finding list boundaries. Apply R1 to the whole response because the cache replays stored bytes directly. [RFC 9111, section 5.2](https://www.rfc-editor.org/rfc/rfc9111.html#section-5.2)
- KTD2. Allow Vary on Host, the sole request header in the key. Every nominated field must be represented to reuse a response safely. [RFC 9111, section 4.1](https://www.rfc-editor.org/rfc/rfc9111.html#section-4.1)

## Implementation Units

### U1. Apply response policy before cache storage

**Goal** Satisfy R1–R3 through the existing ASGI middleware.

**Dependencies** The installed Python 3.13 environment and existing test dependencies.

**Files** Modify `folio_api/response_cache.py` and add `tests/test_response_cache_directives.py`. The new tests exercise the middleware through HTTPX ASGITransport using a tiny app. Real ontology routes remain covered by the existing API suite.

**Approach** Add the eligibility decision at the existing response-start check following KTD1 and KTD2. Follow the existing cache test's handler call-count pattern and exercise the stack order declared in `folio_api/api.py`.

**Execution note** Run the new assertions against the base behavior before changing the middleware.

**Test scenarios**

- Repeat a GET for each restricted directive. Use mixed-case names, comma lists, repeated fields, and a qualified directive across the cases. Each request reaches the handler.
- Repeat a GET for Vary wildcard and unrepresented request fields. Include an unrepresented field after Host in a comma list and in a later Vary field line.
- Repeat ordinary public GETs and a Host-only variant. Each pair reuses the first response. Quoted extension text containing a restricted directive name still permits a hit.
- Repeat GETs for Set-Cookie responses and over-budget bodies. Each request reaches the handler.
- Send two requests with different permitted origins and a third over the rate limit. The second request hits the cache and receives its own CORS headers. The third receives a CORS-visible 429.

**Verification** The focused test proves the regression and passes after the fix.

## Verification Contract

Run the full API suite and JUnit checker documented in `README.md` before each commit using the installed interpreter. Compare any failures against the base with the same environment. Record any browser or server checks that need a host run.

## Definition of Done

The branch contains the plan, middleware change, and regression tests in focused commits. The untracked worker report records commit SHAs, test results, base failures, and host verification commands.
