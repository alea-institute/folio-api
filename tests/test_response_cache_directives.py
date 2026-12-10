"""Exercise the explorer cache through an in-process ASGI client."""

import asyncio
from contextlib import suppress

import httpx
import pytest
from starlette.middleware.cors import CORSMiddleware
from starlette.requests import Request
from starlette.responses import PlainTextResponse

from folio_api.rate_limit import RateLimitConfig, RateLimitMiddleware
from folio_api.response_cache import ResponseCacheMiddleware

SEARCH_URL = "/taxonomy/tree/search?query=contract"


def _client(app):
    return httpx.AsyncClient(transport=httpx.ASGITransport(app=app), base_url="http://testserver")


def _make_cache(headers=(), **cache_options):
    calls = 0

    async def app(scope, receive, send):
        nonlocal calls
        calls += 1
        size = Request(scope).query_params.get("size")
        body = f"render {calls}" if size is None else "x" * int(size)
        response = PlainTextResponse(body, headers={"X-Render": str(calls)})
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
    async with _client(cache) as client:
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
    async with _client(cache) as client:
        first = await client.get(SEARCH_URL)
        second = await client.get(SEARCH_URL)

    assert first.status_code == second.status_code == 200
    assert (first.text, second.text) == ("render 1", "render 1")
    assert second.headers == first.headers
    assert (cache.hits, cache.misses) == (1, 1)


@pytest.mark.asyncio
async def test_oversized_public_responses_are_not_cached():
    cache = _make_cache(max_entry_bytes=7)
    async with _client(cache) as client:
        first = await client.get(SEARCH_URL)
        second = await client.get(SEARCH_URL)

    assert (first.text, second.text) == ("render 1", "render 2")
    assert (cache.hits, cache.misses) == (0, 2)


@pytest.mark.asyncio
@pytest.mark.parametrize(
    ("limit", "cache_options"),
    [pytest.param(1024, {}, id="default"), pytest.param(2, {"max_entries": 2}, id="override")],
)
async def test_empty_responses_respect_entry_limit_and_hit_promotion(limit, cache_options):
    cache = _make_cache(**cache_options)
    first_url = "/taxonomy/tree/search?size=0&query=0"
    second_url = "/taxonomy/tree/search?size=0&query=1"

    async with _client(cache) as client:
        first = await client.get(first_url)
        second = await client.get(second_url)
        for query in range(2, limit):
            await client.get(f"/taxonomy/tree/search?size=0&query={query}")
        promoted = await client.get(first_url)
        overflow = await client.get(f"/taxonomy/tree/search?size=0&query={limit}")
        retained = await client.get(first_url)
        evicted = await client.get(second_url)

    assert first.content == second.content == overflow.content == b""
    assert promoted.headers == retained.headers == first.headers
    assert evicted.headers["x-render"] != second.headers["x-render"]
    assert (cache.hits, cache.misses) == (2, limit + 2)
    assert (len(cache._entries), cache._bytes) == (limit, 0)


@pytest.mark.asyncio
@pytest.mark.parametrize(
    ("max_entries", "max_bytes", "retained_count", "retained_bytes"),
    [pytest.param(2, 8, 2, 5, id="count"), pytest.param(3, 4, 1, 3, id="bytes")],
)
async def test_mixed_sizes_respect_both_cache_limits(max_entries, max_bytes, retained_count, retained_bytes):
    cache = _make_cache(max_entries=max_entries, max_bytes=max_bytes)
    empty_url = "/taxonomy/tree/search?size=0"
    large_url = "/taxonomy/tree/search?size=3"

    async with _client(cache) as client:
        empty = await client.get(empty_url)
        await client.get("/taxonomy/tree/search?size=2")
        large = await client.get(large_url)
        assert (len(cache._entries), cache._bytes) == (retained_count, retained_bytes)
        assert (await client.get(large_url)).headers == large.headers
        assert (await client.get(empty_url)).headers["x-render"] != empty.headers["x-render"]


@pytest.mark.asyncio
async def test_overlapping_misses_replace_one_entry_and_its_body_bytes():
    first_started = asyncio.Event()
    finish_first = asyncio.Event()

    async def app(scope, receive, send):
        if scope["query_string"] != b"query=contract":
            body = "abc"
        elif first_started.is_set():
            body = "ab"
        else:
            first_started.set()
            await finish_first.wait()
            body = "abcde"
        await PlainTextResponse(body)(scope, receive, send)

    cache = ResponseCacheMiddleware(app, max_bytes=8, max_entries=2)
    other_url = "/taxonomy/tree/search?query=other"
    async with _client(cache) as client:
        first = asyncio.create_task(client.get(SEARCH_URL))
        try:
            await asyncio.wait_for(first_started.wait(), timeout=5)
            assert (await client.get(SEARCH_URL)).content == b"ab"
            assert (await client.get(other_url)).content == b"abc"
            assert (len(cache._entries), cache._bytes) == (2, 5)
        finally:
            finish_first.set()
            completed = await first

        assert completed.content == b"abcde"
        assert (len(cache._entries), cache._bytes) == (2, 8)
        assert (await client.get(SEARCH_URL)).content == b"abcde"
        assert (await client.get(other_url)).content == b"abc"
        assert (cache.hits, cache.misses) == (2, 3)


@pytest.mark.asyncio
async def test_zero_byte_budget_bypasses_cache_for_empty_responses():
    cache = _make_cache(max_bytes=0)
    async with _client(cache) as client:
        first = await client.get("/taxonomy/tree/search?size=0")
        second = await client.get("/taxonomy/tree/search?size=0")

    assert first.content == second.content == b""
    assert (first.headers["x-render"], second.headers["x-render"]) == ("1", "2")
    assert (cache.hits, cache.misses) == (0, 0)
    assert not cache._entries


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
        async with _client(app) as client:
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
