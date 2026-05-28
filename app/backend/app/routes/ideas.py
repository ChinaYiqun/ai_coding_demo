"""Idea + parse + search + score + report + decision routes."""
from __future__ import annotations

from typing import Any, Dict

from fastapi import APIRouter, BackgroundTasks, Depends, HTTPException

from ..models import (
    DecisionCreate,
    Idea,
    IdeaCreate,
    Job,
    JobStatus,
    ParsedRequirement,
    UserDecision,
)
from ..repository import Repository, _new_id, get_repo
from ..services.idea_parser import parse_idea
from ..services.jobs import make_job, run_score_job, run_search_job
from ..services.llm_provider import LLMProvider
from ..services.report_builder import build_report

router = APIRouter()


@router.post("/api/ideas")
async def create_idea(payload: IdeaCreate, repo: Repository = Depends(get_repo)) -> Dict[str, Any]:
    idea = Idea(
        id=_new_id("idea"),
        idea_text=payload.idea_text,
        preferred_stack=payload.preferred_stack,
        prefer_open_source=payload.prefer_open_source,
        need_docker=payload.need_docker,
    )
    repo.save_idea(idea)
    return {"idea_id": idea.id, "status": idea.status}


@router.get("/api/ideas/{idea_id}")
async def get_idea(idea_id: str, repo: Repository = Depends(get_repo)) -> Dict[str, Any]:
    idea = repo.get_idea(idea_id)
    if idea is None:
        raise HTTPException(404, "idea not found")
    return idea.model_dump(mode="json")


@router.get("/api/ideas/{idea_id}/parsed-requirement")
async def get_parsed_requirement(idea_id: str, repo: Repository = Depends(get_repo)) -> Dict[str, Any]:
    """Get existing parsed requirement for an idea, or 404 if not parsed yet."""
    idea = repo.get_idea(idea_id)
    if idea is None:
        raise HTTPException(404, "idea not found")
    parsed = None
    if idea.parsed_requirement_id:
        parsed = repo.get_parsed(idea.parsed_requirement_id)
    if parsed is None:
        parsed = repo.get_parsed_by_idea(idea_id)
    if parsed is None:
        raise HTTPException(404, "parsed_requirement not found; call /parse first")
    return parsed.model_dump(mode="json")


@router.get("/api/ideas/{idea_id}/decision")
async def get_idea_decision(idea_id: str, repo: Repository = Depends(get_repo)) -> Dict[str, Any]:
    """Get the latest decision for an idea, or 404."""
    idea = repo.get_idea(idea_id)
    if idea is None:
        raise HTTPException(404, "idea not found")
    decision = repo.get_decision_by_idea(idea_id)
    if decision is None:
        raise HTTPException(404, "no decision yet")
    return decision.model_dump(mode="json")


@router.post("/api/ideas/{idea_id}/parse")
async def parse(idea_id: str, repo: Repository = Depends(get_repo)) -> Dict[str, Any]:
    idea = repo.get_idea(idea_id)
    if idea is None:
        raise HTTPException(404, "idea not found")
    llm = LLMProvider()
    try:
        parsed = await parse_idea(idea, llm)
    finally:
        await llm.aclose()
    repo.save_parsed(parsed)
    idea.parsed_requirement_id = parsed.id
    idea.status = "parsed_requirement"
    repo.save_idea(idea)
    return {
        "parsed_requirement_id": parsed.id,
        "product_type": parsed.product_type,
        "target_users": parsed.target_users,
        "core_features": parsed.core_features,
        "search_keywords": parsed.search_keywords,
        "ai_capabilities": parsed.ai_capabilities,
        "possible_stack": parsed.possible_stack,
        "assumptions": parsed.assumptions,
    }


@router.post("/api/ideas/{idea_id}/search")
async def search(
    idea_id: str,
    background_tasks: BackgroundTasks,
    repo: Repository = Depends(get_repo),
) -> Dict[str, Any]:
    idea = repo.get_idea(idea_id)
    if idea is None:
        raise HTTPException(404, "idea not found")
    if not idea.parsed_requirement_id:
        raise HTTPException(400, "parse the idea first")
    job = make_job(idea_id, "search")
    repo.save_job(job)
    idea.status = "searching_projects"
    repo.save_idea(idea)
    background_tasks.add_task(run_search_job, job.id, idea_id, repo)
    return {"job_id": job.id, "status": job.status.value}


_PARSED_EDITABLE_FIELDS = {
    "product_type",
    "target_users",
    "core_objects",
    "core_features",
    "ai_capabilities",
    "possible_stack",
    "search_keywords",
    "assumptions",
}


@router.put("/api/ideas/{idea_id}/parsed-requirement")
async def update_parsed(
    idea_id: str,
    payload: Dict[str, Any],
    repo: Repository = Depends(get_repo),
) -> Dict[str, Any]:
    idea = repo.get_idea(idea_id)
    if idea is None:
        raise HTTPException(404, "idea not found")
    if not idea.parsed_requirement_id:
        raise HTTPException(400, "parse the idea first")
    parsed = repo.get_parsed(idea.parsed_requirement_id)
    if parsed is None:
        raise HTTPException(400, "parsed_requirement missing")

    for key, value in payload.items():
        if key not in _PARSED_EDITABLE_FIELDS:
            continue
        if not isinstance(value, list):
            raise HTTPException(400, f"field '{key}' must be a list of strings")
        clean: list = []
        for item in value:
            if not isinstance(item, str):
                raise HTTPException(400, f"field '{key}' must contain only strings")
            stripped = item.strip()
            if stripped:
                clean.append(stripped)
        setattr(parsed, key, clean)

    repo.save_parsed(parsed)
    return parsed.model_dump(mode="json")


@router.get("/api/ideas/{idea_id}/candidates")
async def list_candidates(idea_id: str, repo: Repository = Depends(get_repo)) -> Dict[str, Any]:
    idea = repo.get_idea(idea_id)
    if idea is None:
        raise HTTPException(404, "idea not found")
    items = repo.list_candidates(idea_id)
    return {"items": [c.model_dump(mode="json") for c in items]}


@router.post("/api/ideas/{idea_id}/score")
async def score(
    idea_id: str,
    background_tasks: BackgroundTasks,
    repo: Repository = Depends(get_repo),
) -> Dict[str, Any]:
    idea = repo.get_idea(idea_id)
    if idea is None:
        raise HTTPException(404, "idea not found")
    if not repo.list_candidates(idea_id):
        raise HTTPException(400, "no candidates yet; run /search first")
    job = make_job(idea_id, "score")
    repo.save_job(job)
    background_tasks.add_task(run_score_job, job.id, idea_id, repo)
    return {"job_id": job.id, "status": job.status.value}


@router.get("/api/ideas/{idea_id}/report")
async def get_report(idea_id: str, repo: Repository = Depends(get_repo)) -> Dict[str, Any]:
    idea = repo.get_idea(idea_id)
    if idea is None:
        raise HTTPException(404, "idea not found")
    candidates = repo.list_candidates(idea_id)
    scores = repo.list_scores(idea_id)
    if not scores:
        raise HTTPException(400, "no scores yet; run /score first")
    report = build_report(candidates, scores, idea_id=idea_id)
    return report.model_dump(mode="json")


@router.post("/api/ideas/{idea_id}/decision")
async def make_decision(
    idea_id: str,
    payload: DecisionCreate,
    repo: Repository = Depends(get_repo),
) -> Dict[str, Any]:
    idea = repo.get_idea(idea_id)
    if idea is None:
        raise HTTPException(404, "idea not found")
    if payload.selected_project_id and not repo.get_candidate(payload.selected_project_id):
        raise HTTPException(400, "selected_project_id does not match a known candidate")
    decision = UserDecision(
        id=_new_id("decision"),
        idea_id=idea_id,
        selected_project_id=payload.selected_project_id,
        path=payload.path,
        reason=payload.reason,
    )
    repo.save_decision(decision)
    idea.decision_id = decision.id
    idea.status = "decision_selected"
    repo.save_idea(idea)
    return {"decision_id": decision.id, "next_step": "refine_requirement"}
