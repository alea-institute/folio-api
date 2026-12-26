---
title: Download a concept from wherever it is shown
date: 2026-12-25
type: fix
---

# Download a concept from wherever it is shown

## Problem

The site opens in the explorer, whose details panel offers no download and no way to the concept's own page. Property pages offer no download either. On class pages, "Download as" opens raw text in the tab and saves nothing.

## Change

1. Keep one set of download links in `components/download_links.html`, and give each a file name, such as `Lessor.jsonld`.
2. Use it on class pages, on property pages, and in the explorer's details for both kinds.
3. Link the explorer's details to the full page.
4. Leave the Canon view alone: the data routes do not serve Canon entries.

## Checks

- `tests/routes/test_page_links.py` compares file names and addresses in every view, and opens each address.
