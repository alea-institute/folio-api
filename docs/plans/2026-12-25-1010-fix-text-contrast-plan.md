---
title: Make gray and colored text readable
type: fix
date: 2026-12-25
artifact_contract: ce-unified-plan/v1
product_contract_source: ce-plan-bootstrap
execution: code
---

# Make gray and colored text readable

## Goal Capsule

Every word on the browsing pages meets the WCAG 2.2 AA contrast minimum of 4.5 to 1.

## Product Contract

### Problem Frame

An axe audit of the entity, browse, and explorer pages reports text as faint as 2.3 to 1. It covers the "N/A" and "None" values, the "View details" links, the domain and range lines, and the footer links. One link inside a sentence differs from the words around it by color alone.

### Requirements

- R1. Reach 4.5 to 1 for every word on each background it sits on.
- R2. Mark a link inside a sentence by more than color.
- R3. Keep each hue, the layout, and all wording.

## Planning Contract

KTD1. Use the next darker shades of the same Tailwind colors. Rejected: a new palette, which is a design decision for the owner.

KTD2. Leave decorative bullets and icons alone. The rule does not cover them.

KTD3. Measure contrast in the browser. Rejected: a list of forbidden classes, which ignores the background.

## Implementation Units

### U1. Reproduce

Measure each text on each page in `tests/browser/page_contrast_browser.py`.

### U2. Darken the text

Change the color classes in the entity, browse, details, and footer templates, and in the explorer's error message.

## Verification Contract

Run the new test against the original source first and record the failures. Run the full API and browser suites. Run axe on the real pages, and look at them at 1440 and 390 pixels.

## Definition of Done

Axe reports no contrast failure on the sampled pages.
