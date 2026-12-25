---
title: Answer HEAD wherever GET works
type: fix
date: 2026-12-25
artifact_contract: ce-unified-plan/v1
product_contract_source: ce-plan-bootstrap
execution: code
---

# Answer HEAD wherever GET works

## Goal Capsule

Link checkers, uptime monitors, and `curl -I` get the status and headers of a page instead of an error.

## Product Contract

### Problem Frame

FastAPI registers a GET route for GET alone. A `HEAD` request to any page, entity, or search returns 405, though `/docs` and static files answer it. HTTP asks a server to support both methods, and tools read the 405 as a broken link.

### Requirements

- R1. Return the status and headers that GET returns, `Content-Length` included, and no body.
- R2. Cover pages, JSON routes, redirects, and 404 answers.
- R3. Count a `HEAD` request against the same rate limit, and use the same response cache.
- R4. Leave `/mcp`, whose methods its protocol defines, and `/search/llm/`, where each request can cost money.

## Planning Contract

KTD1. Turn HEAD into GET in one small middleware. Rejected: adding HEAD to about seventy route decorators, which a new route would forget, and which would list every operation twice in the OpenAPI document.

KTD2. Place it outside the response cache and inside the rate limiter.

## Implementation Units

### U1. Reproduce

Compare HEAD with GET in `tests/test_head_requests.py`.

### U2. Add the middleware

Add `folio_api/head_requests.py`, and register it in `folio_api/api.py`.

## Verification Contract

Run the new tests against the original source first and record the failures. Run the full API and browser suites, and check HEAD against the running server.

## Definition of Done

HEAD and GET agree on every sampled address.
