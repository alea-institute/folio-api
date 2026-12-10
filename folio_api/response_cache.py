"""In-process cache of rendered responses for the explorer's read-only routes.

Every route listed in ``CACHED_PREFIXES`` is a pure function of the request
URL and the ontologies loaded at startup (which never change while the
process runs), but each response is rebuilt on the event loop per request:
``/taxonomy/tree/search`` with a short query is ~75 ms locally (several
hundred ms on prod), and a large ``class-details`` fragment ~8 ms. When a
presenter says "now search for *contract*", every attendee sends the same
URL, so caching the finished bytes turns repeats into a dict lookup.

Safety rules:
  * GET only; only ``200`` responses without ``Set-Cookie`` are stored.
    Cache-Control directives ``private``, ``no-store``, and ``no-cache`` prevent
    storage, as do ``Vary: *`` and Vary fields absent from the key.
  * The key is (Host, path, raw query string, canon load state), so a
    response rendered while Canon was still loading is never served after.
  * LRU bounded by entry count and total body bytes. Bodies over
    ``max_entry_bytes`` are not stored. ``max_bytes = 0`` disables the cache.
  * Pure ASGI (no ``BaseHTTPMiddleware``), registered innermost so rate
    limiting and CORS still apply to cache hits; it is single-threaded on
    the event loop, so no locking is needed.
"""

from __future__ import annotations

from collections import OrderedDict
from collections.abc import Iterable
from typing import Any
from urllib.request import parse_http_list

from starlette.types import ASGIApp, Message, Receive, Scope, Send

CACHED_PREFIXES: tuple[str, ...] = (
    "/taxonomy/tree/",  # data, node, path, search
    "/taxonomy/class-details/",
    "/properties/tree/",  # data, node, path, search
    "/properties/property-details/",
    "/explore/api/entity-graph/",
    "/search/prefix",
)

DEFAULT_MAX_BYTES = 64 * 1024 * 1024
DEFAULT_MAX_ENTRY_BYTES = 8 * 1024 * 1024
DEFAULT_MAX_ENTRIES = 1024
_NO_STORAGE_DIRECTIVES = frozenset({"private", "no-store", "no-cache"})

# (status, headers, body, debug message or None)
_Entry = tuple[int, list[tuple[bytes, bytes]], bytes, "Message | None"]


def _headers_allow_storage(headers: Iterable[tuple[bytes, bytes]]) -> bool:
    for name, value in headers:
        name = name.lower()
        if name == b"set-cookie":
            return False
        if name == b"cache-control" and any(
            directive.partition("=")[0].strip().lower() in _NO_STORAGE_DIRECTIVES
            for directive in parse_http_list(value.decode("latin-1"))
        ):
            return False
        # Host is the only request header represented in the cache key.
        if name == b"vary" and any(
            field.strip() not in (b"", b"host") for field in value.lower().split(b",")
        ):
            return False
    return True


class ResponseCacheMiddleware:
    def __init__(
        self,
        app: ASGIApp,
        max_bytes: int = DEFAULT_MAX_BYTES,
        max_entry_bytes: int = DEFAULT_MAX_ENTRY_BYTES,
        prefixes: tuple[str, ...] = CACHED_PREFIXES,
        *,
        max_entries: int = DEFAULT_MAX_ENTRIES,
    ) -> None:
        self.app = app
        self.max_bytes = max_bytes
        self.max_entry_bytes = min(max_entry_bytes, max_bytes)
        self.max_entries = max_entries
        self.prefixes = prefixes
        self._entries: "OrderedDict[tuple, _Entry]" = OrderedDict()
        self._bytes = 0
        self.hits = 0
        self.misses = 0

    def _key(self, scope: Scope) -> tuple | None:
        if scope["type"] != "http" or scope["method"] != "GET" or self.max_bytes <= 0:
            return None
        path: str = scope["path"]
        if not path.startswith(self.prefixes):
            return None
        host = next((v for k, v in scope["headers"] if k == b"host"), b"")
        app = scope.get("app")
        registry = getattr(getattr(app, "state", None), "ontologies", None)
        canon_state = getattr(registry, "canon_state", None)
        return (host, path, scope.get("query_string", b""), canon_state)

    async def __call__(self, scope: Scope, receive: Receive, send: Send) -> None:
        key = self._key(scope)
        if key is None:
            await self.app(scope, receive, send)
            return

        entry = self._entries.get(key)
        if entry is not None:
            self._entries.move_to_end(key)
            self.hits += 1
            status, headers, body, debug = entry
            if debug is not None:
                # Test clients' template introspection (only sent when the
                # server advertises the "http.response.debug" extension).
                await send(debug)
            await send({"type": "http.response.start", "status": status, "headers": headers})
            await send({"type": "http.response.body", "body": body})
            return

        self.misses += 1
        start: dict[str, Any] = {}
        debug: Message | None = None
        chunks: list[bytes] = []
        size = 0
        cacheable = True

        async def capture(message: Message) -> None:
            nonlocal size, cacheable, debug
            if message["type"] == "http.response.debug":
                debug = message
            elif message["type"] == "http.response.start":
                start.update(message)
                headers = message.get("headers", [])
                cacheable = message["status"] == 200 and _headers_allow_storage(headers)
            elif message["type"] == "http.response.body" and cacheable:
                body = message.get("body", b"")
                size += len(body)
                if size > self.max_entry_bytes:
                    cacheable = False
                    chunks.clear()
                else:
                    chunks.append(body)
                if not message.get("more_body", False) and cacheable:
                    self._store(
                        key, start["status"], list(start.get("headers", [])), b"".join(chunks), debug
                    )
            await send(message)

        await self.app(scope, receive, capture)

    def _store(
        self, key: tuple, status: int, headers: list, body: bytes, debug: Message | None
    ) -> None:
        old = self._entries.pop(key, None)
        if old is not None:
            self._bytes -= len(old[2])
        self._entries[key] = (status, headers, body, debug)
        self._bytes += len(body)
        while self._entries and (
            self._bytes > self.max_bytes or len(self._entries) > self.max_entries
        ):
            _, (_, _, evicted, _) = self._entries.popitem(last=False)
            self._bytes -= len(evicted)
