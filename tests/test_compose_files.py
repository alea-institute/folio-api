"""The Compose files hand the container what README tells readers to set."""

import re
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
README = (ROOT / "README.md").read_text(encoding="utf-8")
PROVIDER_KEYS = re.findall(r"^- `(\w+_API_KEY)`", README, re.M)


@pytest.mark.parametrize("name", ["docker-compose.yml", "docker-compose.dev.yml"])
def test_each_documented_provider_key_reaches_the_api(name):
    compose = (ROOT / name).read_text(encoding="utf-8")
    api = compose[compose.index("  api:") : compose.index("  caddy:")]
    passed = re.findall(r"^\s+- (\w+)=\$\{\1\b", api, re.M)
    assert len(PROVIDER_KEYS) >= 5
    assert [key for key in PROVIDER_KEYS if key not in passed] == []
