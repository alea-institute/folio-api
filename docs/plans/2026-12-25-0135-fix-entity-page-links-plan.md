---
title: Point entity links at pages that exist
type: fix
date: 2026-12-25
artifact_contract: ce-unified-plan/v1
product_contract_source: ce-plan-bootstrap
execution: code
---

# Point entity links at pages that exist

## Goal Capsule

Every entity link on a FOLIO page opens that entity on the server that rendered the page.

## Product Contract

### Problem Frame

The explorer's class panel links each property to `/https://folio…/html`, which is a 404. The other pages link to the absolute production address, so a local or staging server sends readers away. A property borrowed from another vocabulary, such as `rdfs:locatedIn`, opens a page on w3.org, and the property list cuts its address at `#`.

### Requirements

- R1. Link a FOLIO entity to `/{id}/html` on the current server.
- R2. Link a borrowed entity to the explorer with its full IRI encoded.
- R3. Apply the rule in templates, the header search, and the class and property graphs.
- R4. Leave IRIs in displayed text, copied text, JSON, and other data formats unchanged.

## Planning Contract

KTD1. Add an `entity_href` template filter and a matching JavaScript function. Rejected: repairing each template by hand, which produced the present differences.

KTD2. Use a relative link. Rejected: absolute production links, which work only in production.

KTD3. Change the panel test that expected the broken address. It recorded the defect rather than a requirement.

## Implementation Units

### U1. Reproduce

Follow the links on five kinds of page in `tests/routes/test_page_links.py`, and choose header search results in `tests/browser/entity_links_browser.py`.

### U2. Share the link rule

Add `entity_href` in `folio_api/ontologies.py`, register it in `folio_api/api.py`, and use it in the templates and scripts.

## Verification Contract

Run the new tests against the original source first and record the failures. Then run the full API suite, the history browser modules, and the entity graph browser modules on the pushed commit.

## Definition of Done

No sampled link leaves the server or returns an error.
