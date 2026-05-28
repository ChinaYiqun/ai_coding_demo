"""End-to-end test: idea -> parse -> search -> score -> report -> decision -> refine -> handoff -> deployment."""
from __future__ import annotations

import asyncio

import pytest
from httpx import ASGITransport, AsyncClient

from app.main import app


@pytest.mark.asyncio
async def test_full_flow(github_mock):
    items = [
        {**_repo("acme/meeting-ai", stars=1500, has_dockerfile=True, has_compose=True,
                 description="open source meeting transcription with summary")},
        {**_repo("foo/whisper-app", stars=600, has_dockerfile=True,
                 description="whisper based speech to text")},
        {**_repo("bar/zoom-bot", stars=120, license_id="GPL-3.0",
                 description="meeting bot")},
    ]
    github_mock.configure(items)

    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
        # 1. create idea
        r = await client.post("/api/ideas", json={
            "idea_text": "我想做一个 AI 会议纪要工具，支持自动转写和总结",
            "preferred_stack": ["Next.js", "PostgreSQL"],
            "prefer_open_source": True,
            "need_docker": True,
        })
        assert r.status_code == 200, r.text
        idea_id = r.json()["idea_id"]

        # 2. parse
        r = await client.post(f"/api/ideas/{idea_id}/parse")
        assert r.status_code == 200
        body = r.json()
        assert len(body["search_keywords"]) >= 4
        assert len(body["core_features"]) >= 3

        # 3. search
        r = await client.post(f"/api/ideas/{idea_id}/search")
        assert r.status_code == 200
        search_job = r.json()["job_id"]
        # background tasks run after response in TestClient/AsyncClient with ASGI
        await _wait_job(client, search_job)

        # 4. candidates
        r = await client.get(f"/api/ideas/{idea_id}/candidates")
        assert r.status_code == 200
        cands = r.json()["items"]
        assert len(cands) == 3
        first = cands[0]
        assert "stars" in first
        # selected to use later
        chosen_project_id = cands[0]["id"]

        # 5. score
        r = await client.post(f"/api/ideas/{idea_id}/score")
        assert r.status_code == 200
        score_job = r.json()["job_id"]
        await _wait_job(client, score_job)

        # 6. report
        r = await client.get(f"/api/ideas/{idea_id}/report")
        assert r.status_code == 200
        report = r.json()
        assert report["recommended_project_id"]
        assert len(report["projects"]) == 3
        assert any("License 评估" in n for n in report["notices"])

        # 7. decision
        r = await client.post(f"/api/ideas/{idea_id}/decision", json={
            "selected_project_id": chosen_project_id,
            "path": "fork_and_customize",
            "reason": "看起来匹配度高",
        })
        assert r.status_code == 200, r.text
        decision_id = r.json()["decision_id"]

        # 8. refine
        r = await client.post(f"/api/decisions/{decision_id}/refine")
        assert r.status_code == 200
        refined_id = r.json()["refined_requirement_id"]

        r = await client.get(f"/api/refined-requirements/{refined_id}/export?format=markdown")
        assert r.status_code == 200
        assert "## 任务拆分" in r.text or "# 产品需求文档" in r.text

        # 9. handoff
        r = await client.post(f"/api/decisions/{decision_id}/handoff")
        assert r.status_code == 200
        handoff_id = r.json()["handoff_id"]

        for f in ("claude_prompt", "cursor", "issues", "plan"):
            r = await client.get(f"/api/handoffs/{handoff_id}/export?file={f}")
            assert r.status_code == 200, f"export {f} failed"
            assert r.text.strip() != ""

        # 10. deployment plan
        r = await client.post(
            f"/api/decisions/{decision_id}/deployment-plan",
            json={"target": "local"},
        )
        assert r.status_code == 200, r.text
        plan_body = r.json()
        plan_id = plan_body.get("id") or plan_body.get("deployment_plan_id")
        assert plan_id, plan_body
        assert plan_body["dockerfile"]
        assert plan_body["docker_compose"]
        assert "changeme-please" in plan_body["env_example"]
        # mock returned a Dockerfile entry on the project, so the planner should detect it
        assert plan_body["has_existing_dockerfile"] is True

        r = await client.get(f"/api/deployment-plans/{plan_id}")
        assert r.status_code == 200
        plan = r.json()
        assert plan["dockerfile"]
        assert plan["docker_compose"]
        assert "changeme-please" in plan["env_example"]

        for f in ("dockerfile", "compose", "env_example", "readme", "dockerignore"):
            r = await client.get(f"/api/deployment-plans/{plan_id}/files/{f}")
            assert r.status_code == 200


# helpers

def _repo(full_name, *, stars=100, license_id="MIT", has_dockerfile=False, has_compose=False, description=""):
    owner, _, name = full_name.partition("/")
    return {
        "full_name": full_name,
        "name": name,
        "owner": {"login": owner},
        "html_url": f"https://github.com/{full_name}",
        "description": description,
        "stargazers_count": stars,
        "forks_count": stars // 10,
        "pushed_at": "2025-12-01T00:00:00Z",
        "updated_at": "2025-12-01T00:00:00Z",
        "language": "TypeScript",
        "topics": ["nextjs"],
        "license": {"spdx_id": license_id, "name": license_id},
        "homepage": "",
        "_files": (["Dockerfile"] if has_dockerfile else []) + (["docker-compose.yml"] if has_compose else []),
    }


async def _wait_job(client: AsyncClient, job_id: str, *, attempts: int = 50) -> None:
    for _ in range(attempts):
        r = await client.get(f"/api/jobs/{job_id}")
        if r.status_code == 200 and r.json().get("status") in {"completed", "failed"}:
            assert r.json()["status"] == "completed", r.json()
            return
        await asyncio.sleep(0.05)
    raise AssertionError(f"job {job_id} did not complete in time")
