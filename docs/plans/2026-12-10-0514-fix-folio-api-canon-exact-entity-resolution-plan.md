---
title: Resolve Canon entities by complete identifiers
type: fix
date: 2026-12-10
artifact_contract: ce-unified-plan/v1
product_contract_source: ce-plan-bootstrap
execution: code
---

# Resolve Canon entities by complete identifiers

## Goal Capsule

Ensure Canon class and property lookups select an entity only when the supplied identifier identifies it exactly.

## Product Contract

### Problem Frame

At `origin/main` (`00ef994`), `folio_api/ontologies.py` lets Canon reach a shared suffix scan after indexed lookups miss. A caller can select an unintended entity by supplying a fragment of its identifier or a longer qualified string ending in its IRI.

### Requirements

- R1. Resolve a full indexed IRI or a complete bare identifier under the Canon base for either entity type.
- R2. Return `None` for a partial suffix or an unrelated qualified string that shares a suffix.
- R3. Preserve the FOLIO behavior covered by the existing resolver tests.

## Planning Contract

Use the existing class and property indexes and return the Canon lookup result before the FOLIO compatibility fallbacks. This keeps Canon lookups local to the selected entity index and avoids scanning the collection on misses.

## Implementation Units

### U1. Limit Canon resolution to indexed matches

**Files** `tests/test_ontologies.py` and `folio_api/ontologies.py`.

**Execution note** Add synthetic class and property cases first and confirm the suffix cases fail on the original resolver. Build the fixture in memory and call both public resolver functions directly.

**Test scenarios**

- R1. For each resolver, pass the exact indexed Canon IRI and the complete bare identifier. Both calls return the indexed object.
- R2. For each resolver, pass a two-character suffix, a foreign IRI with the same local identifier, and a qualified string ending in the full Canon IRI. Each call returns `None`.
- R3. Run the existing FOLIO legacy assertions with the full API suite.

## Verification Contract

Run the selector and `canon_exact_resolution` gate offline with the installed main-checkout interpreter. Run the README's full API suite and JUnit report checker before each commit. Compare unsuccessful results against the clean base and document any host-only verification.

## Definition of Done

Both Canon resolvers pass the synthetic cases. The plan and fix are committed in the assigned worktree, and the untracked worker report records the verification and any remaining orchestrator actions.
