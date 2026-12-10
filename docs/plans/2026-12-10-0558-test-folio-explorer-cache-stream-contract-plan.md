---
title: Explorer Cache Streaming Contract
type: test
date: 2026-12-10
artifact_contract: ce-unified-plan/v1
product_contract_source: ce-plan-bootstrap
execution: code
---

# Explorer Cache Streaming Contract

## Goal Capsule

Pin the explorer cache's existing streaming behavior with offline tests that run directly against the ASGI middleware.

## Product Contract

### Summary

Exercise response replay, the cumulative per-entry size limit, and the final-frame requirement.

### Problem Frame

`ResponseCacheMiddleware` buffers body frames and stores the response at its final frame. The size tests in `tests/test_response_cache.py` and `tests/test_response_cache_directives.py` use single-body responses and leave those streaming boundaries uncovered on `main` at `c61ac24`.

### Requirements

- R1. Repeating a GET after a complete multi-chunk response replays the same body bytes, status, and headers from cache.
- R2. A complete stream whose body totals exactly the per-entry limit remains cacheable.
- R3. Chunks smaller than the limit individually pass through even when their cumulative size exceeds it. The cache stores no entry.
- R4. If the app returns without a final body frame, the next GET for the same key reaches the app.

## Planning Contract

### Key Technical Decisions

- KTD1. Capture raw ASGI messages with async receive and send doubles. This exposes frame boundaries and allows an incomplete stream to return without waiting for a client to assemble an HTTP response.
- KTD2. Give each underlying render a distinct header and keep the request key constant. This makes cache reuse observable alongside the middleware's hit and miss counters.

## Implementation Units

### U1. Add direct ASGI streaming coverage

**File** `tests/test_response_cache_streaming.py`

**Execution note** Start with characterization tests for R1–R4. Follow the async pytest and in-process middleware patterns in `tests/test_response_cache_directives.py`.

- Send two four-byte chunks and an empty final frame. With limits of nine and eight bytes, assert that the repeat preserves status, raw headers, and joined bytes and hits the cache.
- Run the same stream with a seven-byte limit. Check that repeated GETs forward every frame, render twice, and leave the cache empty.
- Omit the final frame from the first response. Verify the next GET renders again and that the completed second response can be replayed.

## Verification Contract

Run the new module with `--noconftest` in the installed Python environment. Run focused cache tests serially. CI owns the documented full API suite and JUnit report check.

## Definition of Done

The focused tests pass. The plan and test file are committed on the assigned branch, and the worker report records the commands, counts, and pending CI verification.
