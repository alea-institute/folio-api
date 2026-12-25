---
title: One shape for JSON errors
date: 2026-12-25
type: fix
---

# One shape for JSON errors

## Problem

A client must look in three places for an error's text. FastAPI's own errors, the rate limiter, and the search routes use `detail`. The tree, graph, and connection routes use `error`. The entity routes use `message`. The OpenAPI document declares no schema for any of them.

## Change

1. Build the nine `error` and `message` answers in one helper that also sets `detail`.
2. Keep the older field, so existing clients still work.
3. Declare the shape on every documented JSON error.

## Out of scope

- The 422 answer keeps FastAPI's list in `detail`.
- `/info/health` keeps its own 503 body, which reports a state.
- `/{iri}/markdown` answers 404 in plain text, and `/{iri}/html` answers it with a page.

## Checks

- `tests/routes/test_error_shape.py` calls each kind of error and reads the OpenAPI document.
- Three older tests compare whole bodies. They now expect `detail` as well.
