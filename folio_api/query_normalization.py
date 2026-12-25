"""Read accented letters in a query string alike, however the client encodes them.

``é`` is one character (NFC) or ``e`` plus a combining accent (NFD). Labels use the
first form; text copied from macOS file names or some PDFs uses the second, and
would match nothing.
"""

import re
import unicodedata
from urllib.parse import quote, unquote

from starlette.types import ASGIApp, Receive, Scope, Send

# Longer query strings pass through as they are. No label comes near this length, and
# converting a long run of accents takes quadratic time.
MAX_QUERY_STRING_BYTES = 16 * 1024

# Runs of escaped non-ASCII bytes with the ASCII character that an accent may follow
_ESCAPED_TEXT = re.compile(
    r"(?:[A-Za-z]|%[4-7][0-9A-Fa-f])?(?:%[89A-Fa-f][0-9A-Fa-f])+"
)


def _compose(match: re.Match) -> str:
    escaped = match.group()
    try:
        text = unquote(escaped, errors="strict")
    except UnicodeDecodeError:
        return escaped
    composed = unicodedata.normalize("NFC", text)
    return escaped if composed == text else quote(composed, safe="")


class QueryNormalizationMiddleware:
    """Pure-ASGI middleware that converts the query string to NFC."""

    def __init__(self, app: ASGIApp) -> None:
        self.app = app

    async def __call__(self, scope: Scope, receive: Receive, send: Send) -> None:
        if (
            scope["type"] == "http"
            and b"%" in scope["query_string"]
            and len(scope["query_string"]) <= MAX_QUERY_STRING_BYTES
        ):
            query = scope["query_string"].decode("latin-1")
            composed = _ESCAPED_TEXT.sub(_compose, query)
            scope = {**scope, "query_string": composed.encode("latin-1")}
        await self.app(scope, receive, send)
