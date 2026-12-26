"""Paths and settings that README gives readers work as written."""

import json
import re
from pathlib import Path
from types import SimpleNamespace

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

from folio_api import api

README = (Path(__file__).resolve().parents[1] / "README.md").read_text(encoding="utf-8")

# Complete GET paths in backticks. `/search/` and `/search/llm/` are rate-limit
# prefixes, `*` marks a family of routes, and `/mcp` checks the public host name.
PATHS = sorted(
    path
    for path in set(re.findall(r"`(/[^`\s]+)`", README))
    if not path.endswith("/") and "*" not in path and path != "/mcp"
)


@pytest.fixture(scope="module")
def client(_booted_app):
    """The app's routes without its rate limiter, which other tests share."""
    app = FastAPI()
    app.state = _booted_app.state
    app.router.routes = list(_booted_app.router.routes)
    return TestClient(app)


@pytest.mark.parametrize("path", PATHS)
def test_documented_path_exists(client, path):
    response = client.get(path.replace("{branch}", "industry"))
    # 422 means the route exists and needs a parameter that the prose leaves out.
    assert response.status_code in (200, 422), response.text


def test_documented_connections_example_returns_rows(client):
    example = re.search(r"`(/connections\?[^`]+)`", README)[1]
    assert client.get(example).json()


PROVIDERS = re.findall(r'^- [^\n`]+`(\{"type".*?\})`$', README, re.M)


@pytest.mark.parametrize("llm", PROVIDERS, ids=lambda text: json.loads(text)["type"])
def test_each_provider_example_turns_search_on(monkeypatch, llm):
    settings = {}
    # Stand-ins, because the suite refuses to build a provider's client.
    clients = dict.fromkeys(api._LLM_CLASSES, SimpleNamespace)
    monkeypatch.setattr(api, "_LLM_CLASSES", clients)
    monkeypatch.setattr(api, "FOLIO", lambda **given: settings.update(given))
    for name in ("OPENAI", "ANTHROPIC", "GOOGLE", "XAI"):
        monkeypatch.setenv(f"{name}_API_KEY", "not-a-real-key")
    monkeypatch.delenv("VLLM_API_KEY", raising=False)
    source = {"source": "github", "repository": "owner/name", "branch": "main"}
    api.initialize_folio(source, json.loads(llm))
    assert settings["llm"] is not None


@pytest.mark.parametrize("block", re.findall(r"```json\n(.*?)```", README, re.S))
def test_json_blocks_parse(block):
    json.loads(block)


@pytest.mark.parametrize(
    "mode, compose_file, caddy_file",
    [
        ("Quick Start", "docker-compose.yml", "docker/Caddyfile"),
        ("Development Mode", "docker-compose.dev.yml", "docker/Caddyfile.dev"),
    ],
)
def test_local_addresses_have_a_server(mode, compose_file, caddy_file):
    """A local address needs a published API port, or a Caddy site for localhost."""
    root = Path(__file__).resolve().parents[1]
    section = re.search(rf"^### {mode}\n(.*?)^### ", README, re.S | re.M)[1]
    addresses = re.findall(r"http://localhost(:\d+)?/docs", section)
    assert addresses
    for port in addresses:
        if port:
            compose = (root / compose_file).read_text(encoding="utf-8")
            assert f'"${{PORT:-{port[1:]}}}:' in compose
        else:
            caddy = (root / caddy_file).read_text(encoding="utf-8")
            assert re.search(r"^localhost:80 \{", caddy, re.M)
