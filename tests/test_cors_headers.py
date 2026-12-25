"""A page on another origin can read the headers that tell it to slow down."""

from starlette.applications import Starlette
from starlette.testclient import TestClient

from folio_api.rate_limit import RateLimitConfig, RateLimitMiddleware


def test_a_browser_can_read_the_rate_limit_headers(client):
    limited = TestClient(
        RateLimitMiddleware(
            Starlette(), RateLimitConfig({"tiers": {"default": ["1/minute"]}})
        )
    )
    limited.get("/a")
    rejection = limited.get("/a")
    assert rejection.status_code == 429
    advice = {
        name for name in rejection.headers if name.startswith(("x-ratelimit", "retry"))
    }
    assert "retry-after" in advice

    response = client.get(
        "/R8pNPutX0TN6DlEqkyZuxSw", headers={"Origin": "https://app.example"}
    )
    assert response.headers["access-control-allow-origin"] == "*"
    exposed = response.headers.get("access-control-expose-headers", "").lower()
    assert advice <= {name.strip() for name in exposed.split(",")}
