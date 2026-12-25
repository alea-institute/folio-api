---
title: Answer the search form used without JavaScript
type: fix
date: 2026-12-25
artifact_contract: ce-unified-plan/v1
product_contract_source: ce-plan-bootstrap
execution: code
---

# Answer the search form used without JavaScript

## Goal Capsule

A reader without JavaScript can search FOLIO and reach every page from the home page.

## Product Contract

### Problem Frame

Each page header holds a form for browsers without JavaScript. It sends its query to `/search`, which no route serves, so the reader gets a JSON 404. The home page, `/explore/tree`, has its own header without that form. Without JavaScript it shows two empty headings and no way on, under a notice that says basic navigation still works.

### Requirements

- R1. Answer `/search?q=` with a page of matching classes and properties.
- R2. Use the matching rules and order of `/search/prefix`.
- R3. Say what to do when the query is missing, too short, or too long, or when nothing matches.
- R4. Bound the page, and say so when it leaves results out.
- R5. Give the explorer a no-JavaScript way to search and browse.
- R6. Do not change any API route or the pages as JavaScript users see them.

## Planning Contract

KTD1. Add `/search` in its own route file. Rejected: pointing the form at `/search/prefix`, which answers with JSON.

KTD2. Call the prefix route's function. Rejected: copying its matching code, which would drift.

KTD3. Leave the page out of the OpenAPI document, as the other rendered fragments are. It is a page for people.

## Implementation Units

### U1. Reproduce

Submit the header's own form in `tests/routes/test_basic_search.py`, and read the explorer with scripts off.

### U2. Add the page

Add `folio_api/routes/search_page.py` and `folio_api/templates/jinja2/search/results.html`, and register the route in `folio_api/api.py`.

### U3. Open the explorer

Add a no-JavaScript block to `folio_api/templates/jinja2/explore/tree.html`, and share the form between it and the header.

## Verification Contract

Run the new tests against the original source first and record the failures. Run the full API and browser suites. Look at the page at 1440 and 390 pixels with JavaScript off, and run axe on it.

## Definition of Done

With JavaScript off, a reader goes from the home page to a search result and its details.
