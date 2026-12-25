---
title: A schema for every JSON answer
date: 2026-12-25
type: docs
---

# A schema for every JSON answer

## Problem

Thirteen JSON routes build their answers by hand, so `/openapi.json` gave them an empty schema. A generated client could not type them. Three examples showed identifiers that the ontology lacks, the health examples broke their own schema, and one 422 example showed a format that the server no longer sends.

## Change

1. Describe each hand-built answer with a model in `folio_api/models/answers.py`. The routes still build and send the same JSON; nothing validates it at run time.
2. Replace the invented identifiers with real entries, and correct the health examples.
3. Drop the outdated 422 example. FastAPI already documents that answer.

## Checks

- `tests/test_openapi_schemas.py` requires a schema for every JSON answer, checks every example against its schema, looks up every entity shown, and checks real answers field by field.
