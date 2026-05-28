"""Pytest fixtures and global mocks."""
from __future__ import annotations

import json
from typing import Any, Dict, List

import pytest
import respx
from httpx import Response

from app.config import reset_settings
from app.repository import reset_repo


@pytest.fixture(autouse=True)
def reset_state(monkeypatch):
    """Ensure each test gets fresh in-memory state and no real keys."""
    # Force LLM disabled by default; tests can re-enable per-test.
    monkeypatch.setenv("OPENAI_API_KEY", "")
    monkeypatch.setenv("OPENAI_BASE_URL", "https://api.openai.com/v1")
    monkeypatch.setenv("OPENAI_MODEL", "gpt-4o-mini")
    monkeypatch.setenv("GITHUB_TOKEN", "")
    reset_settings()
    reset_repo()
    yield
    reset_repo()
    reset_settings()


def make_repo_item(
    name: str,
    *,
    description: str = "",
    stars: int = 100,
    license_id: str = "MIT",
    has_dockerfile: bool = True,
    has_compose: bool = False,
    topics: List[str] | None = None,
    language: str = "Python",
    pushed_at: str = "2025-12-01T00:00:00Z",
) -> Dict[str, Any]:
    owner, _, repo_name = name.partition("/")
    return {
        "full_name": name,
        "name": repo_name or name,
        "owner": {"login": owner or "owner"},
        "html_url": f"https://github.com/{name}",
        "description": description,
        "stargazers_count": stars,
        "forks_count": stars // 10,
        "pushed_at": pushed_at,
        "updated_at": pushed_at,
        "language": language,
        "topics": topics or [],
        "license": {"spdx_id": license_id, "name": license_id},
        "homepage": "",
        "_files": (["Dockerfile"] if has_dockerfile else []) + (["docker-compose.yml"] if has_compose else []),
    }


@pytest.fixture
def github_mock():
    """Mock GitHub Search and per-repo readme/contents endpoints."""
    with respx.mock(assert_all_called=False) as router:
        # default: empty search
        router.get("https://api.github.com/search/repositories").mock(
            return_value=Response(200, json={"items": []})
        )

        def configure(items: List[Dict[str, Any]]) -> None:
            router.get("https://api.github.com/search/repositories").mock(
                return_value=Response(200, json={"items": items})
            )
            for item in items:
                full = item["full_name"]
                files = item.pop("_files", [])
                # readme endpoint
                router.get(f"https://api.github.com/repos/{full}/readme").mock(
                    return_value=Response(
                        200,
                        json={
                            "encoding": "base64",
                            "content": _b64(
                                f"# {full}\n\n{item.get('description','')}\n\n"
                                + ("Use docker compose up to run.\n" * 60)
                            ),
                        },
                    )
                )
                # contents/ endpoint
                router.get(f"https://api.github.com/repos/{full}/contents/").mock(
                    return_value=Response(
                        200,
                        json=[{"name": f, "type": "file"} for f in files],
                    )
                )

        router.configure = configure  # type: ignore[attr-defined]
        yield router


def _b64(s: str) -> str:
    import base64
    return base64.b64encode(s.encode("utf-8")).decode("ascii")
