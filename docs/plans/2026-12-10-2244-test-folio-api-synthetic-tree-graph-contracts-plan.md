---
title: Pin Explorer Tree and Graph Topology Contracts
type: test
date: 2026-12-10
artifact_contract: ce-unified-plan/v1
product_contract_source: ce-plan-bootstrap
execution: code
---

# Pin Explorer Tree and Graph Topology Contracts

## Goal Capsule

Give graph and tree payloads deterministic regression coverage on the assigned worker branch. Use a local ontology and in-process requests so the focused gate can run offline. The orchestrator owns integration.

## Product Contract

### Problem Frame

Verified upstream `5e4182f` still selects test cases from the FOLIO snapshot in `tests/routes/test_entity_graph.py` and `tests/routes/test_tree_search.py`. Those cases can skip when the snapshot lacks the needed topology. They also depend on application startup through a threaded client.

### Requirements

- R1. Exercise graph ancestors and children mode for classes and properties, including both routes through a shared descendant and exact direct-child counts.
- R2. Exercise search tree pruning, hidden-root accounting and class and property node counts. Check property child order with mixed-case labels.
- R3. Check the graph's missing-entity response and the class and property path endpoints' type-specific errors.
- R4. Keep existing snapshot tests and use the production routers for the new tests without application startup.

## Planning Contract

### Key Technical Decisions

- KTD1. Parse a small RDF/XML fixture with the installed FOLIO parser. Override only the OWL loader in the fixture, reuse the production property index builder, and declare curated class roots and hidden property roots in an ontology entry.
- KTD2. Mount the production Explorer, taxonomy and property routers on a small FastAPI app. Put the entry in its ontology registry for tree requests and expose the same ontology and property index through the graph handler's app state. Follow the async HTTPX transport pattern in `tests/test_response_cache_directives.py`.

## Implementation Units

### U1. Add deterministic topology cases

**Files** Add `tests/routes/test_synthetic_tree_graph.py` and `tests/fixtures/synthetic_tree_graph.owl`.

**Dependencies** Existing Python test environment, including pytest-asyncio, FastAPI, HTTPX and folio-python.

**Approach** Write the route assertions first, then supply the matching OWL fixture and client setup. Make both parents of the shared descendant search hits so the search trees include and link both parents. Give one parent an unrelated child and include a root outside the matching branch. Add a designated hidden property root with matching content to distinguish exclusion from the count of omitted visible roots.

**Test scenarios**

- R1. Fetch a shared descendant's graph and assert the exact directed ancestor edges, entity type, root marker and selected child count. Expand the matching branch and verify the returned direct children and counts.
- R2. Search each tree and assert the exact matches, visible nodes and edges, root count, and per-node counts. Expand the property root and assert the declared case-insensitive order and expandability.
- R3. Request a missing graph entity and use a real IRI of the opposite type on each tree path endpoint. Assert JSON payloads and HTTP 404.

## Verification Contract

Run the focused scout gate and the README's full API tests and JUnit checker with the installed interpreter before committing. Compare failures against the same upstream baseline, recording any documented browser or server gates that need a host.

## Definition of Done

The focused cases pass without skips. The plan and test changes are committed on the worker branch, and the untracked report records verification and remaining host actions.
