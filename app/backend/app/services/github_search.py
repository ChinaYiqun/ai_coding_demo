"""GitHub repository search + metadata enrichment."""
from __future__ import annotations

import asyncio
import base64
import logging
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional

import httpx

from ..config import get_settings
from ..models import CandidateProject, ParsedRequirement
from ..repository import _new_id

logger = logging.getLogger(__name__)

GITHUB_API = "https://api.github.com"


def build_query(parsed: ParsedRequirement) -> str:
    keywords = parsed.search_keywords[:3] or ["AI app"]
    quoted = [f'"{k}"' if " " in k else k for k in keywords]
    base = " OR ".join(quoted)
    return f"{base} stars:>5 fork:false"


def _gh_headers() -> Dict[str, str]:
    s = get_settings()
    headers = {
        "Accept": "application/vnd.github+json",
        "X-GitHub-Api-Version": "2022-11-28",
        "User-Agent": "ai-coding-navigator/0.1",
    }
    if s.github_token:
        headers["Authorization"] = f"Bearer {s.github_token}"
    return headers


async def _fetch_readme(client: httpx.AsyncClient, full_name: str) -> str:
    try:
        r = await client.get(
            f"{GITHUB_API}/repos/{full_name}/readme",
            headers=_gh_headers(),
        )
        if r.status_code != 200:
            return ""
        data = r.json()
        if data.get("encoding") == "base64" and data.get("content"):
            try:
                return base64.b64decode(data["content"]).decode("utf-8", errors="ignore")
            except Exception:
                return ""
    except httpx.HTTPError as exc:
        logger.debug("readme fetch fail %s: %s", full_name, exc)
    return ""


async def _fetch_root_files(client: httpx.AsyncClient, full_name: str) -> List[str]:
    try:
        r = await client.get(
            f"{GITHUB_API}/repos/{full_name}/contents/",
            headers=_gh_headers(),
        )
        if r.status_code != 200:
            return []
        items = r.json()
        if isinstance(items, list):
            return [it.get("name", "") for it in items]
    except httpx.HTTPError as exc:
        logger.debug("contents fetch fail %s: %s", full_name, exc)
    return []


def _detect_stack(language: str, topics: List[str], files: List[str]) -> List[str]:
    stack: List[str] = []
    if language:
        stack.append(language)
    file_set = {f.lower() for f in files}
    if "package.json" in file_set:
        stack.append("Node.js")
    if "requirements.txt" in file_set or "pyproject.toml" in file_set:
        stack.append("Python")
    if "go.mod" in file_set:
        stack.append("Go")
    if "cargo.toml" in file_set:
        stack.append("Rust")
    for t in topics:
        tl = t.lower()
        if tl in {"nextjs", "next-js", "next"}:
            stack.append("Next.js")
        elif tl in {"fastapi"}:
            stack.append("FastAPI")
        elif tl in {"react"}:
            stack.append("React")
        elif tl in {"postgres", "postgresql"}:
            stack.append("PostgreSQL")
        elif tl in {"mongodb"}:
            stack.append("MongoDB")
        elif tl in {"redis"}:
            stack.append("Redis")
    seen = set()
    out = []
    for s in stack:
        if s not in seen:
            seen.add(s)
            out.append(s)
    return out


def _parse_iso(s: Optional[str]) -> Optional[datetime]:
    if not s:
        return None
    try:
        # GitHub timestamps end with Z
        return datetime.fromisoformat(s.replace("Z", "+00:00"))
    except ValueError:
        return None


def _readme_summary(readme: str, *, max_chars: int = 1600) -> str:
    """Trim a README to a readable preview while preserving Markdown structure.

    - Drops repetitive badge / shield image lines and HTML comments
    - Keeps headings, lists, and the first paragraphs
    - Stops at the first table of contents / installation section heading once
      we already have a useful intro, so the preview reads like a teaser
    """
    import re

    raw_lines = readme.splitlines()
    cleaned: List[str] = []
    in_html_comment = False
    skipped_top_blank = False
    for ln in raw_lines:
        stripped = ln.strip()

        if "<!--" in stripped and "-->" not in stripped:
            in_html_comment = True
            continue
        if in_html_comment:
            if "-->" in stripped:
                in_html_comment = False
            continue
        if stripped.startswith("<!--") and stripped.endswith("-->"):
            continue

        # Drop pure badge / image-only lines and raw HTML blocks (<p>, <div>, <img>)
        if re.fullmatch(r"(\[!\[[^\]]*\]\([^)]*\)\]\([^)]*\)\s*)+", stripped):
            continue
        if re.fullmatch(r"(!\[[^\]]*\]\([^)]*\)\s*)+", stripped):
            continue
        if stripped.startswith("<") and (
            stripped.startswith("<p")
            or stripped.startswith("<div")
            or stripped.startswith("<img")
            or stripped.startswith("<a ")
            or stripped.startswith("</")
        ):
            continue

        if not stripped and not skipped_top_blank and not cleaned:
            continue
        skipped_top_blank = True
        cleaned.append(ln.rstrip())

    # collapse 3+ blank lines into 1
    collapsed: List[str] = []
    blank_run = 0
    for ln in cleaned:
        if ln.strip():
            blank_run = 0
            collapsed.append(ln)
        else:
            blank_run += 1
            if blank_run <= 1:
                collapsed.append("")

    # Trim to max_chars, but cut at a heading / paragraph boundary.
    text = "\n".join(collapsed).strip()
    if len(text) <= max_chars:
        return text

    cut = text.rfind("\n\n", 0, max_chars)
    if cut < max_chars * 0.5:
        cut = max_chars
    return text[:cut].rstrip() + "\n\n…"


async def _enrich_one(
    client: httpx.AsyncClient,
    repo: Dict[str, Any],
    idea_id: str,
) -> CandidateProject:
    full_name = repo.get("full_name") or f"{repo.get('owner', {}).get('login', '')}/{repo.get('name', '')}"
    readme_task = asyncio.create_task(_fetch_readme(client, full_name))
    files_task = asyncio.create_task(_fetch_root_files(client, full_name))
    readme, files = await asyncio.gather(readme_task, files_task)

    topics = repo.get("topics") or []
    language = repo.get("language") or ""
    license_obj = repo.get("license") or {}
    license_name = ""
    if isinstance(license_obj, dict):
        license_name = license_obj.get("spdx_id") or license_obj.get("name") or ""

    has_dockerfile = any(f.lower() == "dockerfile" for f in files)
    has_compose = any(
        f.lower() in {"docker-compose.yml", "docker-compose.yaml", "compose.yml", "compose.yaml"}
        for f in files
    )

    summary = ""
    readme_len = 0
    if readme:
        summary = _readme_summary(readme)
        readme_len = len(summary)  # Use actual summary length for scoring

    return CandidateProject(
        id=_new_id("proj"),
        idea_id=idea_id,
        name=full_name,
        url=repo.get("html_url", ""),
        description=repo.get("description") or "",
        stars=repo.get("stargazers_count", 0) or 0,
        forks=repo.get("forks_count", 0) or 0,
        last_updated_at=_parse_iso(repo.get("pushed_at") or repo.get("updated_at")),
        primary_language=language,
        tech_stack=_detect_stack(language, topics, files),
        license=license_name,
        has_dockerfile=has_dockerfile,
        has_compose=has_compose,
        has_demo=bool(repo.get("homepage")),
        readme_summary=summary,
        readme_length=readme_len,
        topics=list(topics),
    )


async def search_github(
    parsed: ParsedRequirement,
    *,
    max_results: int = 10,
    client: Optional[httpx.AsyncClient] = None,
) -> List[CandidateProject]:
    """Search GitHub and enrich each repo. Returns 0..max_results candidates."""
    own = client is None
    if own:
        client = httpx.AsyncClient(timeout=get_settings().request_timeout)
    try:
        q = build_query(parsed)
        r = await client.get(
            f"{GITHUB_API}/search/repositories",
            params={"q": q, "sort": "stars", "order": "desc", "per_page": 20},
            headers=_gh_headers(),
        )
        r.raise_for_status()
        items = r.json().get("items", [])

        # de-dup by html_url
        seen = set()
        unique: List[Dict[str, Any]] = []
        for it in items:
            url = it.get("html_url")
            if url and url not in seen:
                seen.add(url)
                unique.append(it)

        # enrich up to max_results+5 then trim later
        target = unique[: min(len(unique), max_results + 5)]
        results = await asyncio.gather(
            *[_enrich_one(client, repo, parsed.idea_id) for repo in target]
        )
        return list(results)[:max_results]
    finally:
        if own and client is not None:
            await client.aclose()
