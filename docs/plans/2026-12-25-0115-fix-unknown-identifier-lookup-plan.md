---
title: Return 404 for identifiers that name nothing
type: fix
date: 2026-12-25
artifact_contract: ce-unified-plan/v1
product_contract_source: ce-plan-bootstrap
execution: code
---

# Return 404 for identifiers that name nothing

## Goal Capsule

An unknown identifier gets the documented 404 rather than an unrelated entity.

## Product Contract

### Problem Frame

When exact lookups fail, three resolvers accept any IRI that ends with the requested text. `GET /a` answers 200 with whichever class IRI ends in `a`. A typo or truncated identifier returns wrong data that looks right.

### Requirements

- R1. Return the documented 404 for a fragment of an identifier.
- R2. Keep resolving full IRIs, bare identifiers, prefixed names, and IRIs that gained a prefix.
- R3. Apply one rule in the entity, property, and explorer resolvers.

## Planning Contract

KTD1. Keep the suffix match, but require the requested text to cover the IRI's whole final segment. Rejected: removing the suffix match, which would break links that lost their scheme or host.

KTD2. Share one helper in `folio_api/ontologies.py`. Rejected: repairing three copies, which already differ.

## Implementation Units

### U1. Reproduce

Request fragments and valid forms through every affected route in `tests/routes/test_unknown_identifiers.py`.

### U2. Share the rule

Add `find_by_trailing_identifier` and call it from `_resolve`, `_resolve_iri`, and `_find_property`.

## Verification Contract

Run the new tests against the original source first and record the failures. Then run the full API suite, the history browser modules, and the entity graph browser modules on the pushed commit.

## Definition of Done

Fragments return 404 on every route, and each valid form still resolves.
