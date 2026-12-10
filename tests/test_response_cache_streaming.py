"""Exercise explorer cache limits and completion with raw ASGI body frames."""

import pytest
from starlette.types import Message, Receive, Scope, Send

from folio_api.response_cache import ResponseCacheMiddleware

STREAM_FRAMES: tuple[Message, ...] = (
    {"type": "http.response.body", "body": b"\x00abc", "more_body": True},
    {"type": "http.response.body", "body": b"\xffdef", "more_body": True},
)
FINAL_FRAME: Message = {"type": "http.response.body", "body": b"", "more_body": False}


@pytest.fixture
def streaming_cache():
    def make_cache(max_entry_bytes: int, *, incomplete_first: bool = False) -> ResponseCacheMiddleware:
        renders = 0

        async def app(scope: Scope, receive: Receive, send: Send) -> None:
            nonlocal renders
            renders += 1
            await send(
                {
                    "type": "http.response.start",
                    "status": 200,
                    "headers": [
                        (b"content-type", b"application/octet-stream"),
                        (b"x-render", str(renders).encode("ascii")),
                        (b"x-stream", b"first"),
                        (b"x-stream", b"second"),
                    ],
                }
            )
            for frame in STREAM_FRAMES:
                await send(frame.copy())
            if not incomplete_first or renders > 1:
                await send(FINAL_FRAME.copy())

        return ResponseCacheMiddleware(app, max_bytes=64, max_entry_bytes=max_entry_bytes)

    return make_cache


async def _get(cache: ResponseCacheMiddleware) -> list[Message]:
    messages: list[Message] = []
    scope: Scope = {
        "type": "http",
        "method": "GET",
        "path": "/taxonomy/tree/search",
        "query_string": b"query=contract",
        "headers": [(b"host", b"testserver")],
    }

    async def receive() -> Message:
        return {"type": "http.request", "body": b"", "more_body": False}

    async def send(message: Message) -> None:
        messages.append(message)

    await cache(scope, receive, send)
    return messages


@pytest.mark.asyncio
@pytest.mark.parametrize(
    "max_entry_bytes",
    [pytest.param(9, id="below-limit"), pytest.param(8, id="at-limit")],
)
async def test_complete_stream_replays_identical_bytes_and_headers(streaming_cache, max_entry_bytes):
    cache = streaming_cache(max_entry_bytes)

    first = await _get(cache)
    replay = await _get(cache)

    assert first[1:] == [*STREAM_FRAMES, FINAL_FRAME]
    assert replay[0] == first[0]
    assert b"".join(frame["body"] for frame in replay[1:]) == b"\x00abc\xffdef"
    assert not replay[-1].get("more_body", False)
    assert (cache.hits, cache.misses) == (1, 1)


@pytest.mark.asyncio
async def test_stream_over_cumulative_limit_passes_through_without_entry(streaming_cache):
    cache = streaming_cache(7)

    first = await _get(cache)
    assert not cache._entries
    second = await _get(cache)

    assert first[1:] == second[1:] == [*STREAM_FRAMES, FINAL_FRAME]
    assert (b"x-render", b"2") in second[0]["headers"]
    assert (cache.hits, cache.misses) == (0, 2)
    assert not cache._entries
    assert cache._bytes == 0


@pytest.mark.asyncio
async def test_incomplete_stream_does_not_satisfy_next_request(streaming_cache):
    cache = streaming_cache(9, incomplete_first=True)

    incomplete = await _get(cache)
    assert incomplete[1:] == list(STREAM_FRAMES)
    assert not cache._entries

    complete = await _get(cache)
    assert (b"x-render", b"2") in complete[0]["headers"]
    assert complete[1:] == [*STREAM_FRAMES, FINAL_FRAME]
    assert (cache.hits, cache.misses) == (0, 2)

    replay = await _get(cache)
    assert replay[0] == complete[0]
    assert b"".join(frame["body"] for frame in replay[1:]) == b"\x00abc\xffdef"
    assert (cache.hits, cache.misses) == (1, 2)
