"""
Search results as a page, for browsers that do not run JavaScript.
"""

# imports
from pathlib import Path

# packages
from fastapi import APIRouter, Request, status
from starlette.responses import Response

# project
from folio_api.folio_compat import classes_by_definition
from folio_api.routes.search import query_length_check, search_prefix

# API router
router = APIRouter()

# Classes shown, and separately properties shown
MAX_RESULTS = 50


@router.get("/search", include_in_schema=False)
async def search_page(request: Request, q: str = "") -> Response:
    """Render the matches of ``/search/prefix`` for the form in the page header."""
    query = q.strip()
    searched = query_length_check(query)
    classes, properties = [], []
    by_definition = False
    if searched:
        # One more than the page holds tells whether it leaves any out.
        found = await search_prefix(request, query, limit=MAX_RESULTS + 1)
        classes, properties = found.classes, found.properties
        if not classes and not properties:
            # The visitor may know the meaning and not the name.
            by_definition = True
            classes = classes_by_definition(request.app.state.folio, query)

    typeahead_js_path = (
        Path(__file__).parent.parent / "static" / "js" / "typeahead_search.js"
    )
    return request.app.state.templates.TemplateResponse(
        request,
        "search/results.html",
        {
            "query": query,
            "searched": searched,
            "by_definition": by_definition,
            "classes": classes[:MAX_RESULTS],
            "more_classes": len(classes) > MAX_RESULTS,
            "properties": properties[:MAX_RESULTS],
            "more_properties": len(properties) > MAX_RESULTS,
            "config": request.app.state.config,
            "typeahead_js_source": typeahead_js_path.read_text(encoding="utf-8"),
        },
        status_code=(
            status.HTTP_200_OK
            if searched or not query
            else status.HTTP_400_BAD_REQUEST
        ),
    )
