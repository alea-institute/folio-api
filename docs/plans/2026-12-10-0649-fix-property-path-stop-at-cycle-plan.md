---
title: Stop property ancestor paths at repeated nodes
type: fix
date: 2026-12-10
artifact_contract: ce-unified-plan/v1
product_contract_source: ce-plan-bootstrap
execution: code
---

# Stop property ancestor paths at repeated nodes

## Goal Capsule

The property breadcrumb endpoint returns the unique portion of the ancestor path when a first-parent chain loops. The worker implements this on the assigned branch and leaves delivery to the orchestrator.

## Product Contract

### Problem Frame

On `origin/main` (`cd02886` in the worker checkout), `get_property_path` follows the first parent until it encounters a root marker or a missing parent. If that chain visits the same property again, the request keeps running.

### Requirements

- R1. Stop at the first repeated property IRI and return the accumulated path with the highest reached ancestor first.
- R2. Preserve the first-parent traversal, the normal termination at a missing parent or the OWL top object property, and the existing response with `iri`, `label`, and `id` for each node.

## Planning Contract

KTD1. Seed a request-local visited set with the selected property's IRI. Check each resolved parent's IRI before adding its node. The sibling hidden-branch traversal in `folio_api/routes/properties.py` also uses a request-local set.

## Implementation Units

### U1. Reproduce the loop through the endpoint

Add cases to `tests/routes/test_synthetic_tree_graph.py` using the existing synthetic ontology and in-process HTTP client. Assert the exact successful JSON response for a self-parent, a leaf leading into a two-node loop, and an acyclic path reaching the OWL root marker. Limit calls to the real property lookup during each request so the regression fails promptly. Run the cases against the original route before editing it. Covers R1 and R2.

### U2. Stop on a repeated IRI

Apply KTD1 in `folio_api/routes/properties.py` and return the existing partial path response when the next resolved parent has already appeared. U2 follows U1. Covers R1 and R2.

## Verification Contract

Before committing, run the synthetic topology file and focused tests that exercise the changed module, serially using the installed environment and the offline scout helper. Compare any test failure with the base. The orchestrator runs the full API suite and JUnit check documented in `README.md` on the final commit.

## Definition of Done

The cyclic cases fail promptly on the original route and pass after the fix, and the acyclic case passes in both runs. Commit the plan, fix, and regression locally. Record the commands, results, and host verification in the untracked worker report.
