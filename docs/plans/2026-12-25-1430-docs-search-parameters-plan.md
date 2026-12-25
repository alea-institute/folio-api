---
title: Say what each parameter does
date: 2026-12-25
type: docs
---

# Say what each parameter does

## Problem

- `/openapi.json` explained 12 of 115 parameters.
- It said that `/search/label` and `/search/definition` return classes that contain the text. Both return at most ten ranked classes, and a result need not contain the text.
- It offered `max_depth` on `/taxonomy/tree/data`, which the route ignores.
- It never said that `exact` matching minds case, or that `limit` can cut a list short.

## Change

1. Describe the parameters that many routes share once, in `folio_api/parameters.py`, and the others in place.
2. Correct the summaries of the four search routes that need it.
3. Mark the ignored `max_depth` as deprecated. It stays accepted.

No type, default, or limit changes.

## Checks

- `tests/test_openapi_parameters.py` requires a description for every parameter, and compares the corrected statements with real answers.
