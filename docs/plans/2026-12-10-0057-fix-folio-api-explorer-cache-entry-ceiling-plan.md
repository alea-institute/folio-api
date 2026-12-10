---
title: Bound the Explorer Response Cache Entry Count - Plan
type: fix
date: 2026-12-10
artifact_contract: ce-unified-plan/v1
product_contract_source: ce-plan-bootstrap
execution: code
---

# Bound the Explorer Response Cache Entry Count - Plan

## Goal Capsule

Bound how many rendered responses each Explorer process retains. Verify the count and byte limits through the ASGI middleware and deliver local commits for orchestrator review.

## Product Contract

### Summary

Apply a count limit alongside the existing body-byte budget in the Explorer cache.

### Problem Frame

On `e31c09a10`, the cache charges only body bytes. Empty responses can retain distinct keys and headers indefinitely, and small responses can retain many entries before reaching the byte budget.

### Requirements

- R1. Bound the number of retained responses, including empty bodies, independently of the body-byte budget.
- R2. Preserve least-recently-used eviction, hit promotion, replacement byte accounting, and zero-byte-budget bypass.
- R3. Verify cacheable and restricted responses through the existing in-process HTTPX ASGI transport.

## Planning Contract

### Key Technical Decisions

- KTD1. Give `ResponseCacheMiddleware` a keyword-only count limit so tests can set a small ceiling and current positional callers retain their argument meanings.
- KTD2. Enforce both limits in the existing eviction loop. Keep the ordered map as the source of the count and the existing counter as the source of body-byte usage.

### Assumptions

- Use 1,024 entries per middleware instance. At the default 64 MiB body budget, the limits meet at an average of 64 KiB per entry. The count ceiling protects the small-response workload.

## Implementation Units

### U1. Enforce both limits in the Explorer middleware

**Covers** R1–R3.

**Files** `folio_api/response_cache.py` and `tests/test_response_cache_directives.py`. The focused ASGI tests exercise real middleware dispatch and response capture. The documented API suite covers the full app stack.

**Approach** Follow KTD1 and KTD2 in the middleware's current storage path. Use the directive tests' synthetic response stub and render markers to distinguish cached hits from fresh renders.

**Execution note** Establish failing count regressions with the original middleware before changing production code.

**Test scenarios**

- Fill a small cache with empty responses for distinct queries, then hit the oldest entry before inserting another. The promoted entry stays cached, the least recently used entry renders again, and stored body bytes remain zero.
- Mix empty and nonempty bodies under separate count and byte constraints. Verify each constraint can evict independently and that an insertion can evict multiple older entries to meet the byte budget.
- Let two misses for the same key finish in a controlled order and render different body lengths. The last completed body is replayed, the old body is subtracted, and the unrelated entry stays cached.
- Repeat requests with a zero byte budget and verify the app renders each time. Re-run the existing successful and restricted response cases through the same ASGI transport.

## Verification Contract

Run the focused offline directive acceptance check and the full API test and JUnit validation commands documented in `README.md`. Use the installed interpreter without changes to its environment. Compare full-suite failures on the base and candidate under the same conditions.

## Definition of Done

The plan and verified middleware change are in local commits. The untracked worker report records the results and any remaining host verification.
