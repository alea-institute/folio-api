"""Exercise the explorer cache through an in-process ASGI client."""

import asyncio
from contextlib import suppress

import httpx
import pytest
from starlette.middleware.cors import CORSMiddleware
from starlette.responses import PlainTextResponse

from folio_api.rate_limit import RateLimitConfig, RateLimitMiddleware
from folio_api.response_cache import ResponseCacheMiddleware

SEARCH_URL = "/taxonomy/tree/search?query=contract"


def _make_cache(headers=(), **cache_options):
    calls = 0

    async def app(scope, receive, send):
        nonlocal calls
        calls += 1
        response = PlainTextResponse(f"render {calls}")
        response.raw_headers.extend(headers)
        await response(scope, receive, send)

    return ResponseCacheMiddleware(app, **cache_options)


@pytest.mark.asyncio
@pytest.mark.parametrize(
    "headers",
    [
        pytest.param([(b"cache-control", b"no-store")], id="no-store"),
        pytest.param(
            [(b"CaChe-CoNtrOl", b'public, \tPrIvAtE="X-User, X-Session"')],
            id="mixed-case-qualified-private",
        ),
        pytest.param(
            [(b"cache-control", b"max-age=60"), (b"CACHE-CONTROL", b"No-CaChE")],
            id="repeated-cache-control",
        ),
        pytest.param([(b"vary", b"*")], id="vary-wildcard"),
        pytest.param([(b"VaRy", b"HOST, \tAcCePt-LaNgUaGe")], id="mixed-vary-list"),
        pytest.param(
            [(b"vary", b"Host"), (b"VARY", b"Cookie")],
            id="repeated-vary",
        ),
        pytest.param([(b"Set-Cookie", b"sid=test")], id="set-cookie"),
    ],
)
async def test_restricted_responses_are_not_cached(headers):
    cache = _make_cache(headers)
    async with httpx.AsyncClient(
        transport=httpx.ASGITransport(app=cache), base_url="http://testserver"
    ) as client:
        first = await client.get(SEARCH_URL)
        second = await client.get(SEARCH_URL)

    assert first.status_code == second.status_code == 200
    assert (first.text, second.text) == ("render 1", "render 2")
    assert (cache.hits, cache.misses) == (0, 2)


@pytest.mark.asyncio
@pytest.mark.parametrize(
    "headers",
    [
        pytest.param([], id="ordinary-get"),
        pytest.param([(b"cache-control", b"public, max-age=60")], id="public-get"),
        pytest.param([(b"vary", b"hOsT")], id="vary-host"),
        pytest.param(
            [(b"cache-control", b'public, example="x, private, no-cache, y"')],
            id="quoted-extension",
        ),
    ],
)
async def test_eligible_responses_keep_cache_hits(headers):
    cache = _make_cache(headers)
    async with httpx.AsyncClient(
        transport=httpx.ASGITransport(app=cache), base_url="http://testserver"
    ) as client:
        first = await client.get(SEARCH_URL)
        second = await client.get(SEARCH_URL)

    assert first.status_code == second.status_code == 200
    assert (first.text, second.text) == ("render 1", "render 1")
    assert second.headers == first.headers
    assert (cache.hits, cache.misses) == (1, 1)


@pytest.mark.asyncio
async def test_oversized_public_responses_are_not_cached():
    cache = _make_cache(max_entry_bytes=7)
    async with httpx.AsyncClient(
        transport=httpx.ASGITransport(app=cache), base_url="http://testserver"
    ) as client:
        first = await client.get(SEARCH_URL)
        second = await client.get(SEARCH_URL)

    assert (first.text, second.text) == ("render 1", "render 2")
    assert (cache.hits, cache.misses) == (0, 2)


@pytest.mark.asyncio
async def test_rate_limiting_and_cors_apply_outside_the_cache():
    cache = _make_cache()
    limiter = RateLimitMiddleware(
        cache,
        config=RateLimitConfig({"tiers": {"/taxonomy/tree/": ["2/minute"]}}),
    )
    first_origin = "https://first.example"
    second_origin = "https://second.example"
    app = CORSMiddleware(limiter, allow_origins=[first_origin, second_origin])

    try:
        async with httpx.AsyncClient(
            transport=httpx.ASGITransport(app=app), base_url="http://testserver"
        ) as client:
            first = await client.get(SEARCH_URL, headers={"Origin": first_origin})
            second = await client.get(SEARCH_URL, headers={"Origin": second_origin})
            limited = await client.get(SEARCH_URL, headers={"Origin": second_origin})
    finally:
        # ASGITransport does not manage the in-memory storage's expiry task.
        timer = limiter.storage.timer
        if timer is not None:
            timer.cancel()
            with suppress(asyncio.CancelledError):
                await timer

    statuses = first.status_code, second.status_code, limited.status_code
    assert statuses == (200, 200, 429)
    assert (first.text, second.text) == ("render 1", "render 1")
    assert first.headers["access-control-allow-origin"] == first_origin
    assert second.headers["access-control-allow-origin"] == second_origin
    assert limited.headers["access-control-allow-origin"] == second_origin
    assert (cache.hits, cache.misses) == (1, 1)
