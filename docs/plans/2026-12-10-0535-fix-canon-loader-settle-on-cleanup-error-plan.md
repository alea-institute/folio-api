---
title: Settle Canon loading when cache cleanup raises - Plan
type: fix
date: 2026-12-10
artifact_contract: ce-unified-plan/v1
product_contract_source: ce-plan-bootstrap
execution: code
---

# Settle Canon loading when cache cleanup raises - Plan

## Goal Capsule

Let callers waiting for Canon get a failure promptly when the build and its cache cleanup both raise.

## Product Contract

### Problem Frame

At the checked-out `origin/main` (`1e8abe7`), the Canon worker calls `remove_canon_cache()` after a build error. If cleanup raises, the worker exits before posting the build error to the event loop, leaving the registry in `loading`.

### Requirements

- R1. Deliver the original build exception to `load_canon()` so the registry enters `failed` and wakes waiters after a cleanup exception.
- R2. Include the cleanup exception in the warning while retaining the original build traceback.
- R3. Keep the existing FOLIO entry accessible.

## Planning Contract

KTD1. Catch ordinary exceptions from the cleanup call inside the worker's build failure handler. Store the cleanup diagnostic in the existing warning context and continue to the existing event-loop delivery.

## Implementation Units

### U1. Handle cleanup errors in the Canon worker

**Files** `tests/test_canon_loader_cleanup.py` and `folio_api/ontologies.py`.

**Execution note** Add the regression and reproduce the timeout on the base before changing the worker.

**Test scenario** Run the pure registry with an in-memory FOLIO entry and two raising stubs. Bound the loader and waiter with a short timeout. Assert that the waiter returns `failed`, Canon is absent, the FOLIO entry is retained, and the warning includes the cleanup error and the original build exception (R1–R3).

## Verification Contract

Run `scout_py "$SCOUT_REPOS/folio-api/.venv/bin/python" --noconftest -o asyncio_mode=auto tests/test_canon_loader_cleanup.py` before the fix and before committing. If the helper is unavailable, run the equivalent isolated pytest command with the installed interpreter and the worktree on `PYTHONPATH`.

The worker runs focused tests serially. The orchestrator can use the documented full API gate in `README.md` with JUnit validation on the exact commit.

## Definition of Done

Commit the verified fix, regression, and plan on the assigned branch. Record test counts, exit statuses, base evidence, and remaining verification in the untracked worker report.
