---
title: Show a page when an entry does not exist
type: fix
date: 2026-12-25
artifact_contract: ce-unified-plan/v1
product_contract_source: ce-plan-bootstrap
execution: code
---

# Show a page when an entry does not exist

## Goal Capsule

A reader who follows a bad `/html` link sees a page that explains the problem and offers a way on.

## Product Contract

### Problem Frame

`/{iri}/html` answers an unknown identifier with a bare JSON string and no content type, so a browser shows raw text. `/{iri}/xml` sends the same unlabelled JSON.

### Requirements

- R1. Return an HTML page with status 404 from the `/html` route.
- R2. Name the requested identifier, safely escaped, and offer search and browse.
- R3. Keep the JSON message from the XML route, and label it `application/json`.

## Planning Contract

KTD1. Return HTML from `/html` for every client. Rejected: choosing by the `Accept` header, which shared caches would need to vary on.

KTD2. Keep the JSON body for `/xml`, because clients may read it. Rejected: a new XML error format.

## Implementation Units

### U1. Reproduce

Request unknown identifiers in each format in `tests/routes/test_not_found_pages.py`.

### U2. Add the page

Add `errors/not_found.html` and render it from `folio_api/routes/root.py`.

## Verification Contract

Run the new tests against the original source first and record the failures. Then run the full API suite, the history browser modules, and the entity graph browser modules on the pushed commit. Inspect the page at desktop and phone widths.

## Definition of Done

The `/html` route returns a readable 404 page, and the data routes return labelled JSON.
