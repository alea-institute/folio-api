"""Answer HEAD with the status and headers that GET would return.

FastAPI routes accept only the methods they name, so a ``HEAD`` request to a GET
route was a 405. This middleware runs the GET and drops the body.
"""

from starlette.types import ASGIApp, Message, Receive, Scope, Send

# MCP defines its own methods, and each LLM search can cost money.
EXCLUDED_PREFIXES = ("/mcp", "/search/llm/")


class HeadRequestMiddleware:
    """Pure-ASGI middleware that serves HEAD through the matching GET route."""

    def __init__(self, app: ASGIApp) -> None:
        self.app = app

    async def __call__(self, scope: Scope, receive: Receive, send: Send) -> None:
        if (
            scope["type"] != "http"
            or scope["method"] != "HEAD"
            or scope["path"].startswith(EXCLUDED_PREFIXES)
        ):
            await self.app(scope, receive, send)
            return

        async def send_without_body(message: Message) -> None:
            if message["type"] == "http.response.body":
                message = {**message, "body": b""}
            await send(message)

        await self.app({**scope, "method": "GET"}, receive, send_without_body)
