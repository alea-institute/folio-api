---
title: Accept listed branch names in structured search
type: fix
date: 2026-12-25
artifact_contract: ce-unified-plan/v1
product_contract_source: ce-plan-bootstrap
execution: code
---

# Accept listed branch names in structured search

## Goal Capsule

A branch name copied from `/taxonomy/branches` works as the `branch` filter on `/search/query`.

## Product Contract

### Problem Frame

`/taxonomy/branches` lists names such as `areas_of_law`. `/search/query` knows only `AREA_OF_LAW` and "Area of Law". It answers all but four of the listed names with an empty result and status 200, which reads as "no such concepts".

### Requirements

- R1. Accept each listed name, in any case, in every match mode.
- R2. Keep the accepted names and their results.
- R3. Keep the empty answer for an unknown branch, since clients may rely on it.

## Planning Contract

KTD1. Map the listed names to the library's names in one table beside the query code. Rejected: importing the name table from `folio-mcp`, a private module of another package.

KTD2. Hold the table to the route with a test. Rejected: moving the route's own table, which two open pull requests touch.

## Implementation Units

### U1. Reproduce

Query every listed branch in `tests/routes/test_query_branch_names.py`.

### U2. Map the names

Add `BRANCH_NAMES` in `folio_api/structured_query.py`, and name both forms in the route's description in `folio_api/routes/search.py`.

## Verification Contract

Run the new tests against the original source first and record the failures. Then run the full API suite and the browser suites on the pushed commit.

## Definition of Done

Every listed branch returns its own children.
