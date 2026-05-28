#!/usr/bin/env python3
"""End-to-end smoke test for the ai_coding backend.

Drives the FastAPI server through a full pipeline using only the standard
library. Intended to be run after starting the backend (e.g. uvicorn app.main:app).

Usage:
    python scripts/e2e_smoke.py --base http://localhost:8000

The script exits with code 0 only if every step succeeds. Failures print a
clear message and exit 1. The script never hangs: every HTTP call has a
timeout, and polling is bounded.
"""
from __future__ import annotations

import argparse
import json
import sys
import time
import urllib.error
import urllib.request
from typing import Any, Dict, Optional, Tuple

DEFAULT_BASE = "http://localhost:8000"
HTTP_TIMEOUT = 90.0  # seconds for each HTTP request
POLL_INTERVAL = 1.0  # seconds between job polls
POLL_MAX_TRIES = 60  # 60 * 1s = 60s

# Reconfigure stdout/stderr to utf-8 if possible (Windows consoles default to gbk
# and would otherwise crash on the unicode status marks below).
for _stream in (sys.stdout, sys.stderr):
    try:
        _stream.reconfigure(encoding="utf-8")  # type: ignore[attr-defined]
    except Exception:
        pass

if (sys.stdout.encoding or "").lower().replace("-", "") in {"utf8", "utf16", "utf16le", "utf16be"}:
    OK = "✓"
    FAIL = "✗"
else:
    OK = "OK"
    FAIL = "FAIL"


class SmokeError(RuntimeError):
    """Raised when a step cannot continue."""


def _request(
    method: str,
    url: str,
    body: Optional[Dict[str, Any]] = None,
) -> Tuple[int, Dict[str, Any]]:
    data = None
    headers = {"Accept": "application/json"}
    if body is not None:
        data = json.dumps(body).encode("utf-8")
        headers["Content-Type"] = "application/json"
    req = urllib.request.Request(url=url, data=data, method=method, headers=headers)
    try:
        with urllib.request.urlopen(req, timeout=HTTP_TIMEOUT) as resp:
            raw = resp.read().decode("utf-8") or "{}"
            try:
                return resp.status, json.loads(raw)
            except json.JSONDecodeError:
                return resp.status, {"_raw": raw}
    except urllib.error.HTTPError as e:
        raw = e.read().decode("utf-8", errors="replace") if e.fp else ""
        try:
            payload = json.loads(raw) if raw else {}
        except json.JSONDecodeError:
            payload = {"_raw": raw}
        return e.code, payload
    except urllib.error.URLError as e:
        raise SmokeError(f"connection failed for {method} {url}: {e.reason}") from e
    except TimeoutError as e:
        raise SmokeError(f"timeout for {method} {url}") from e


def _expect_ok(step: str, status: int, payload: Dict[str, Any]) -> Dict[str, Any]:
    if 200 <= status < 300:
        return payload
    raise SmokeError(f"{step} failed: HTTP {status} body={payload}")


def _print_step(idx: int, label: str, ok: bool, detail: str = "") -> None:
    mark = OK if ok else FAIL
    line = f"  [{idx}] {mark} {label}"
    if detail:
        line += f"  -- {detail}"
    print(line)


def _poll_job(base: str, job_id: str) -> Dict[str, Any]:
    """Poll /api/jobs/{job_id} up to POLL_MAX_TRIES times."""
    last: Dict[str, Any] = {}
    for _ in range(POLL_MAX_TRIES):
        status, payload = _request("GET", f"{base}/api/jobs/{job_id}")
        last = _expect_ok("poll job", status, payload)
        state = last.get("status")
        if state == "completed":
            return last
        if state == "failed":
            raise SmokeError(f"job {job_id} failed: {last.get('error')}")
        time.sleep(POLL_INTERVAL)
    raise SmokeError(
        f"job {job_id} did not complete within {POLL_MAX_TRIES * POLL_INTERVAL:.0f}s; "
        f"last status={last.get('status')!r}"
    )


def run(base: str) -> int:
    base = base.rstrip("/")
    print(f"E2E smoke test against {base}")
    print(f"HTTP timeout: {HTTP_TIMEOUT:.0f}s, poll budget: {POLL_MAX_TRIES * POLL_INTERVAL:.0f}s")

    # 1. POST /api/ideas
    try:
        status, payload = _request(
            "POST",
            f"{base}/api/ideas",
            {
                "idea_text": "一个面向独立开发者的待办清单与每日复盘工具，支持本地部署。",
                "preferred_stack": ["python", "fastapi", "react"],
                "prefer_open_source": True,
                "need_docker": True,
            },
        )
        idea = _expect_ok("create idea", status, payload)
        idea_id = idea.get("idea_id") or idea.get("id")
        if not idea_id:
            raise SmokeError(f"create idea: missing idea_id in {idea}")
        _print_step(1, "POST /api/ideas", True, f"idea_id={idea_id}")
    except SmokeError as e:
        _print_step(1, "POST /api/ideas", False, str(e))
        return 1

    # 2. POST /api/ideas/{id}/parse
    try:
        status, payload = _request("POST", f"{base}/api/ideas/{idea_id}/parse")
        parsed = _expect_ok("parse idea", status, payload)
        parsed_id = parsed.get("id")
        _print_step(2, "POST /api/ideas/{id}/parse", True, f"parsed_id={parsed_id}")
    except SmokeError as e:
        _print_step(2, "POST /api/ideas/{id}/parse", False, str(e))
        return 1

    # 3. POST /api/ideas/{id}/search + poll
    try:
        status, payload = _request("POST", f"{base}/api/ideas/{idea_id}/search")
        job = _expect_ok("start search", status, payload)
        job_id = job.get("job_id")
        if not job_id:
            raise SmokeError(f"missing job_id in {job}")
        result = _poll_job(base, job_id)
        _print_step(3, "POST /api/ideas/{id}/search", True, f"job={job_id} status={result.get('status')}")
    except SmokeError as e:
        _print_step(3, "POST /api/ideas/{id}/search", False, str(e))
        # If GitHub is unreachable / rate-limited, surface this clearly so the
        # caller can distinguish network failures from real bugs.
        if "rate" in str(e).lower() or "github" in str(e).lower() or "403" in str(e):
            print("    hint: GitHub may be unreachable or rate-limited. "
                  "Set GITHUB_TOKEN or check the network.")
        return 1

    # 4. GET /api/ideas/{id}/candidates
    try:
        status, payload = _request("GET", f"{base}/api/ideas/{idea_id}/candidates")
        cands = _expect_ok("list candidates", status, payload)
        items = cands.get("items", [])
        _print_step(4, "GET /api/ideas/{id}/candidates", True, f"count={len(items)}")
        if not items:
            print("    note: 0 candidates returned. Likely network/rate-limit on GitHub search; "
                  "later steps may still succeed against a stub recommended_project.")
    except SmokeError as e:
        _print_step(4, "GET /api/ideas/{id}/candidates", False, str(e))
        return 1

    # 5. POST /api/ideas/{id}/score + poll
    try:
        status, payload = _request("POST", f"{base}/api/ideas/{idea_id}/score")
        job = _expect_ok("start score", status, payload)
        job_id = job.get("job_id")
        if not job_id:
            raise SmokeError(f"missing job_id in {job}")
        result = _poll_job(base, job_id)
        _print_step(5, "POST /api/ideas/{id}/score", True, f"job={job_id} status={result.get('status')}")
    except SmokeError as e:
        _print_step(5, "POST /api/ideas/{id}/score", False, str(e))
        return 1

    # 6. GET /api/ideas/{id}/report
    try:
        status, payload = _request("GET", f"{base}/api/ideas/{idea_id}/report")
        report = _expect_ok("get report", status, payload)
        projects = report.get("projects") or []
        recommended = report.get("recommended_project_id")
        _print_step(
            6, "GET /api/ideas/{id}/report", True,
            f"projects={len(projects)} recommended={recommended or 'none'}",
        )
    except SmokeError as e:
        _print_step(6, "GET /api/ideas/{id}/report", False, str(e))
        return 1

    # 7. POST /api/ideas/{id}/decision (first project, fork_and_customize)
    selected_project_id: Optional[str] = None
    if projects:
        first = projects[0]
        proj = first.get("project") if isinstance(first, dict) else None
        if isinstance(proj, dict):
            selected_project_id = proj.get("id")
        else:
            selected_project_id = first.get("id") if isinstance(first, dict) else None
    try:
        status, payload = _request(
            "POST",
            f"{base}/api/ideas/{idea_id}/decision",
            {
                "selected_project_id": selected_project_id,
                "path": "fork_and_customize",
                "reason": "smoke",
            },
        )
        decision = _expect_ok("decide", status, payload)
        decision_id = decision.get("decision_id") or decision.get("id")
        if not decision_id:
            raise SmokeError(f"missing decision id in {decision}")
        _print_step(
            7, "POST /api/ideas/{id}/decision", True,
            f"decision_id={decision_id} project={selected_project_id or 'none'}",
        )
    except SmokeError as e:
        _print_step(7, "POST /api/ideas/{id}/decision", False, str(e))
        return 1

    # 8. POST /api/decisions/{decision_id}/refine
    try:
        status, payload = _request("POST", f"{base}/api/decisions/{decision_id}/refine")
        refined = _expect_ok("refine", status, payload)
        tasks = refined.get("tasks", [])
        refined_id = refined.get("refined_requirement_id") or refined.get("id")
        _print_step(
            8, "POST /api/decisions/{decision_id}/refine", True,
            f"refined_id={refined_id or 'n/a'} tasks={len(tasks)} features={len(refined.get('feature_list', []))}",
        )
    except SmokeError as e:
        _print_step(8, "POST /api/decisions/{decision_id}/refine", False, str(e))
        return 1

    # 9. POST /api/decisions/{decision_id}/handoff
    try:
        status, payload = _request("POST", f"{base}/api/decisions/{decision_id}/handoff")
        handoff = _expect_ok("handoff", status, payload)
        handoff_id = handoff.get("handoff_id") or handoff.get("id")
        _print_step(
            9, "POST /api/decisions/{decision_id}/handoff", True,
            f"handoff_id={handoff_id or 'n/a'}",
        )
    except SmokeError as e:
        _print_step(9, "POST /api/decisions/{decision_id}/handoff", False, str(e))
        return 1

    # 10. POST /api/decisions/{decision_id}/deployment-plan target=local
    try:
        status, payload = _request(
            "POST",
            f"{base}/api/decisions/{decision_id}/deployment-plan",
            {"target": "local"},
        )
        plan = _expect_ok("deployment plan", status, payload)
        _print_step(
            10, "POST /api/decisions/{decision_id}/deployment-plan", True,
            f"plan_id={plan.get('id')} stack={','.join(plan.get('detected_stack', []))}",
        )
    except SmokeError as e:
        _print_step(10, "POST /api/decisions/{decision_id}/deployment-plan", False, str(e))
        return 1

    print("")
    print(f"All 10 steps passed {OK}")
    print(f"  idea_id     = {idea_id}")
    print(f"  decision_id = {decision_id}")
    return 0


def main(argv: Optional[list] = None) -> int:
    parser = argparse.ArgumentParser(description="Run an end-to-end smoke test against the backend.")
    parser.add_argument("--base", default=DEFAULT_BASE, help="Backend base URL (default %(default)s)")
    args = parser.parse_args(argv)
    try:
        return run(args.base)
    except SmokeError as e:
        print(f"ABORT: {e}", file=sys.stderr)
        return 1
    except KeyboardInterrupt:
        print("interrupted", file=sys.stderr)
        return 130


if __name__ == "__main__":
    sys.exit(main())
