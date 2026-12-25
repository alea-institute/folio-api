---
title: Return a property's relationships from the entity route
type: fix
date: 2026-12-25
artifact_contract: ce-unified-plan/v1
product_contract_source: ce-plan-bootstrap
execution: code
---

# Return a property's relationships from the entity route

## Goal Capsule

`GET /{id}` returns everything the ontology records about a property, without removing a field that clients read today.

## Product Contract

### Problem Frame

The route serializes every entity through the class model. A property therefore loses `domain`, `range`, `sub_property_of`, and `inverse_of`, and gains empty class fields. The Markdown, JSON-LD, and XML forms of the same property include those relationships.

### Requirements

- R1. Add the four missing fields to a property's JSON.
- R2. Keep every field, value, and position in today's property JSON.
- R3. Leave class JSON byte for byte as it is.
- R4. Describe both shapes in the OpenAPI document.

## Planning Contract

KTD1. Extend the class model with the property fields. Rejected: returning the library's property model, which would remove sixteen class-shaped fields that clients may read.

KTD2. Declare the response as either model. Rejected: adding empty property fields to every class.

## Implementation Units

### U1. Reproduce

Compare the route with the ontology in `tests/routes/test_property_json.py`.

### U2. Add the fields

Add `OWLPropertyEntity` in `folio_api/models/owl.py`, and return it from `folio_api/routes/root.py`.

## Verification Contract

Run the new tests against the original source first and record the failures. Then run the full API suite and the browser suites on the pushed commit.

## Definition of Done

A property's JSON and its Markdown agree on its relationships.
