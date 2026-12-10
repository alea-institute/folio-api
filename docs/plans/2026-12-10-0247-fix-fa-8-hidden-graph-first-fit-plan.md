---
title: "fa-8: Verify the Graph’s First Fit on Reveal - Plan"
type: fix
date: 2026-12-10
artifact_contract: ce-unified-plan/v1
product_contract_source: ce-plan-bootstrap
execution: code
---

# fa-8: Verify the Graph’s First Fit on Reveal - Plan

## Goal Capsule

Give Explorer users the accessible graph from PR #51 with a reliable regression test for the first fit when they open a graph that loaded in a hidden pane. The worker prepares one replacement branch from `origin/main`. The orchestrator runs the browser gates, publishes the branch, and supersedes PR #51. Stop if main already contains the change or if an active stop request covers the work.

## Product Contract

### Summary

Replay PR #51’s graph controls, minimap, history integration, and browser coverage on current main, with a correction to the failing hidden-graph test.

### Problem Frame

Main at `e60837a` predates all 13 commits in the fetched PR #51 range ending at `ade2d70`. It lacks the graph-controls suite and the failing case. On reveal, the cached mount can update the overview synchronously and queue Fit for an animation frame. The existing test accepts “3 of 3 nodes visible” even if the camera is still at its initial transform, then checks the camera immediately.

### Requirements

- R1. Replay the fetched PR range in order while preserving current-main Explorer history and the archived status of its GSD records.
- R2. Prove the graph stays unfitted while hidden, fits on its first reveal, and retains the fitted camera on resize while updating the minimap.
- R3. Run the documented API suite before each local commit. Record browser commands and pending host evidence in the untracked worker report.

## Planning Contract

### Key Technical Decisions

- KTD1. Preserve source commit boundaries and authorship. Carry forward graph, test, and planning evidence while omitting transient GSD handoff files and archived status edits. Those edits do not affect the final graph, and main marked `.planning/` as archived in #52.
- KTD2. Wait for the applied camera transform before reading the overview on reveal. A visible-node count can already match at the original camera. Keep the pre-reveal identity check and the post-resize camera and minimap assertions.
- KTD3. Use the existing Playwright fixture and bounded condition waits. The application already guards fitting on a measurable viewport and schedules the pending fit on reveal. Keep the fix at the test seam unless inspection shows an application defect.

### Assumptions

The summary can match before the first fit at the fixture’s viewport size. The host run must confirm the regression passes with Chromium because the worker sandbox prohibits browser launches.

## Implementation Units

### U1. Restore PR #51 from its fetched head

**Goal** Bring the graph controls and both browser harnesses onto the current main base (R1, R3, KTD1).

**Dependencies** `origin/main` and `origin/pr/51`.

**Files** `folio_api/static/`, `folio_api/templates/jinja2/explore/tree.html`, `tests/browser/`, `browser_tests/`, `.github/workflows/graph-browser-tests.yml`, `pyproject.toml`, `uv.lock`, and the graph plans and evidence in `docs/plans/`.

**Approach** Replay the PR range in order and verify the resulting tree against the fetched head. Stage only the paths belonging to each commit.

**Test scenarios** The API suite runs at each commit boundary. On the host, browser traversal must preserve controls, focus, and minimap behavior as Explorer restores selections.

**Verification** The replay accounts for every source commit and retains the existing API and browser coverage.

### U2. Wait for the first applied fit

**Goal** Make the hidden-graph regression wait for the state it asserts (R2, R3, KTD2, KTD3).

**Dependencies** U1.

**Files** `browser_tests/entity_graph_controls.py`. This test covers the real tab switch, graph mount, and camera update in Chromium with a held synthetic graph response.

**Approach** Ensure the held response mounts into the hidden pane. Reopen the Graph tab, wait until the camera departs from its initial transform, and then verify the overview and resize behavior.

**Test scenarios** A response released after switching to Details leaves the mounted camera at identity. Returning to Graph applies the first fit. Resizing preserves that transform and draws the updated overview.

**Verification** The test collects in the worker and passes alongside both browser harnesses on the host.

## Verification Contract

Use the API test command and JUnit checker documented in `README.md`. Check JavaScript syntax, Python browser source and collection, graph workflow shell syntax, and the final diff. Use the targeted graph regression and both browser gates from `.github/workflows/graph-browser-tests.yml` on the supported host.

## Definition of Done

The branch contains the reviewed replay and focused regression fix, each local commit ends with the requested co-author trailer, and the untracked worker report records source and replacement SHAs, test evidence, the browser gate, and the handoff for superseding PR #51.
