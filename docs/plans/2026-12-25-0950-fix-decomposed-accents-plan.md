---
title: Find accented names however the accent is encoded
type: fix
date: 2026-12-25
artifact_contract: ce-unified-plan/v1
product_contract_source: ce-plan-bootstrap
execution: code
---

# Find accented names however the accent is encoded

## Goal Capsule

A search for a name with accents finds it, whichever of the two Unicode encodings the client sends.

## Product Contract

### Problem Frame

Unicode writes `é` as one character or as `e` plus a combining accent. The two look alike. Text copied from macOS file names and from some PDF files uses the second form. FOLIO stores nearly every label in the first form, so such a search returns nothing. More than five thousand classes carry an accented name. A few labels are stored in the second form, and ordinary typing cannot find those.

### Requirements

- R1. Return the same results for both forms on every search route.
- R2. Find the labels that the ontology stores in the second form.
- R3. Keep every result that a search returns today.

## Planning Contract

KTD1. Convert the query string to the composed form (NFC) once, in a small middleware. Rejected: converting in each of more than thirty search routes, which a new route would forget.

KTD2. Index the composed form of a label next to the stored form. Rejected: replacing the stored form, which would drop results.

KTD3. Leave paths alone. They hold identifiers, not names.

## Implementation Units

### U1. Reproduce

Compare both forms on each search route in `tests/test_query_normalization.py`.

### U2. Convert queries and index labels

Add `folio_api/query_normalization.py`, register it in `folio_api/api.py`, and add composed labels in `folio_api/label_index.py`.

## Verification Contract

Run the new tests against the original source first and record the failures. Compare the results of a few hundred queries before and after. Run the full API and browser suites.

## Definition of Done

Both forms return equal responses on every sampled route.
