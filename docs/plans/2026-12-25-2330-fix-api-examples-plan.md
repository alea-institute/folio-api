---
title: Make every documented example a live answer
date: 2026-12-25
type: fix
---

# Make every documented example a live answer

## Problem

The API documentation shows answers that the API never gives. The Lessor example has an invented definition, a short identifier where the API sends a full IRI, a `subClassOf` key that does not exist, and a parent that answers 404. The Markdown example is invented. The health example reports 1,025 classes; the API has 18,323. The property tree routes suggest a class identifier, which they answer with 404. Every route shows a limit of 60 requests a minute, which is right only for `/search/`.

In Swagger UI, required fields start empty, so a first Execute fails.

## Change

1. Replace each wrong example with the live answer for the same entry.
2. Suggest a property's identifier on the property routes.
3. Show each route its own limit, read from the configuration.
4. Give each required parameter an example that Swagger UI fills in. Leave optional filters empty, because an example there would narrow the first answer.

## Checks

- `tests/test_openapi_examples.py` compares each entity, the Markdown, the health answer, and the limits with live answers, and calls each route with its own example.
