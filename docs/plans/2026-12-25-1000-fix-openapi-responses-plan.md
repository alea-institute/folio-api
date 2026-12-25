---
title: Make the OpenAPI document match the routes
type: fix
date: 2026-12-25
artifact_contract: ce-unified-plan/v1
product_contract_source: ce-plan-bootstrap
execution: code
---

# Make the OpenAPI document match the routes

## Goal Capsule

A client generated from `/openapi.json` meets no status code, media type, or parameter that the document leaves out.

## Product Contract

### Problem Frame

A probe of every documented path found routes that answer with an undocumented 404 or 301, pages and exports documented as JSON, an `ontology` parameter that the document never mentions, and a rate limit it never mentions. The example for an entity uses two fields that do not exist. The branch list promises concept counts, but returns the number of top-level concepts. An unknown entity's XML answer holds JSON with no content type.

### Requirements

- R1. Document each status and media type that a route returns.
- R2. Document `ontology` on the routes that read it, with its 404 and 503 answers.
- R3. Document the 429 answer of the rate limiter.
- R4. Give examples that match real answers.
- R5. Change no path, field, or status. Only the missing content type of the XML 404 changes.

## Planning Contract

KTD1. Keep the shared descriptions in one module. Rejected: a copy on each route.

KTD2. Keep the branch numbers and correct their description. The MCP server documents the same numbers as top-level counts, and clients may store them.

KTD3. Describe `ontology` without declaring it as a function argument, so that parsing stays as it is.

## Implementation Units

### U1. Reproduce

Compare real answers with the document in `tests/test_openapi_contract.py`.

### U2. Correct the document

Add `folio_api/openapi_docs.py`, and use it in the taxonomy, properties, explore, connections, and root routes and in `folio_api/api.py`.

## Verification Contract

Run the new tests against the original source first and record the failures. Compare the two documents, and confirm that no path, parameter, or schema disappears. Run the full API and browser suites.

## Definition of Done

Every sampled answer appears in the document with its status and media type.
