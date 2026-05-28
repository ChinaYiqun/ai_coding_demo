"""Async background jobs (search and score)."""
from __future__ import annotations

import logging
from datetime import datetime, timezone
from typing import Optional

import httpx

from ..config import get_settings
from ..models import Job, JobStatus
from ..repository import Repository, _new_id
from .github_search import search_github
from .llm_provider import LLMProvider
from .project_scoring import score_projects

logger = logging.getLogger(__name__)


def _now():
    return datetime.now(timezone.utc)


def make_job(idea_id: str, kind: str) -> Job:
    return Job(id=_new_id(f"job_{kind}"), idea_id=idea_id, kind=kind)


async def run_search_job(
    job_id: str,
    idea_id: str,
    repo: Repository,
    *,
    http_client: Optional[httpx.AsyncClient] = None,
) -> None:
    job = repo.get_job(job_id)
    if job is None:
        return
    job.status = JobStatus.running
    job.updated_at = _now()
    repo.save_job(job)

    def log(msg: str):
        job.progress.append(msg)
        job.updated_at = _now()
        repo.save_job(job)

    try:
        idea = repo.get_idea(idea_id)
        parsed_id = idea.parsed_requirement_id if idea else None
        parsed = repo.get_parsed(parsed_id) if parsed_id else None
        if parsed is None:
            raise ValueError("parsed_requirement not found; call /parse first")

        log(f"正在搜索关键词：{', '.join(parsed.search_keywords[:3])}")
        candidates = await search_github(parsed, max_results=20, client=http_client)
        log(f"找到 {len(candidates)} 个候选项目")

        repo.save_candidates(candidates)
        log("已保存候选项目列表")

        if idea is not None:
            idea.candidate_ids = [c.id for c in candidates]
            idea.status = "scored_candidates" if idea.score_ids else "searching_projects"
            repo.save_idea(idea)

        job.status = JobStatus.completed
        job.result_ref = f"/api/ideas/{idea_id}/candidates"
    except Exception as exc:  # noqa: BLE001
        logger.exception("search job failed: %s", exc)
        job.status = JobStatus.failed
        job.error = str(exc)
    finally:
        job.updated_at = _now()
        repo.save_job(job)


async def run_score_job(
    job_id: str,
    idea_id: str,
    repo: Repository,
    *,
    llm: Optional[LLMProvider] = None,
) -> None:
    job = repo.get_job(job_id)
    if job is None:
        return
    job.status = JobStatus.running
    job.updated_at = _now()
    repo.save_job(job)

    def log(msg: str):
        job.progress.append(msg)
        job.updated_at = _now()
        repo.save_job(job)

    own_llm = llm is None
    if llm is None:
        llm = LLMProvider()
    try:
        idea = repo.get_idea(idea_id)
        parsed_id = idea.parsed_requirement_id if idea else None
        parsed = repo.get_parsed(parsed_id) if parsed_id else None
        candidates = repo.list_candidates(idea_id)
        if parsed is None:
            raise ValueError("parsed_requirement missing")
        if not candidates:
            raise ValueError("no candidates to score; run /search first")

        log(f"开始对 {len(candidates)} 个项目按 8 个维度评分")
        preferred = idea.preferred_stack if idea else []
        scores = await score_projects(
            parsed, candidates, preferred_stack=preferred, llm=llm,
            on_progress=log,
        )
        log(f"评分完成，平均分 {sum(s.total_score for s in scores) / len(scores):.1f}")

        repo.save_scores(scores)
        if idea is not None:
            idea.score_ids = [s.id for s in scores]
            idea.status = "scored_candidates"
            repo.save_idea(idea)

        job.status = JobStatus.completed
        job.result_ref = f"/api/ideas/{idea_id}/report"
    except Exception as exc:  # noqa: BLE001
        logger.exception("score job failed: %s", exc)
        job.status = JobStatus.failed
        job.error = str(exc)
    finally:
        if own_llm:
            await llm.aclose()
        job.updated_at = _now()
        repo.save_job(job)
