"""Refined requirement endpoints."""
from __future__ import annotations

from typing import Any, Dict, Optional

from fastapi import APIRouter, Depends, HTTPException, Query
from fastapi.responses import PlainTextResponse

from ..repository import Repository, get_repo
from ..services.llm_provider import LLMProvider
from ..services.requirement_refiner import export_markdown, refine_requirement

router = APIRouter()


@router.post("/api/decisions/{decision_id}/refine")
async def refine(decision_id: str, repo: Repository = Depends(get_repo)) -> Dict[str, Any]:
    decision = repo.get_decision(decision_id)
    if decision is None:
        raise HTTPException(404, "decision not found")
    idea = repo.get_idea(decision.idea_id)
    if idea is None or not idea.parsed_requirement_id:
        raise HTTPException(400, "idea or parsed_requirement missing")
    parsed = repo.get_parsed(idea.parsed_requirement_id)
    if parsed is None:
        raise HTTPException(400, "parsed_requirement missing")

    selected_project = (
        repo.get_candidate(decision.selected_project_id)
        if decision.selected_project_id
        else None
    )
    score = (
        repo.get_score_for_project(decision.selected_project_id)
        if decision.selected_project_id
        else None
    )

    llm = LLMProvider()
    try:
        refined = await refine_requirement(
            idea=idea,
            parsed=parsed,
            decision=decision,
            selected_project=selected_project,
            score=score,
            llm=llm,
        )
    finally:
        await llm.aclose()

    repo.save_refined(refined)
    idea.status = "requirement_refined"
    repo.save_idea(idea)
    return refined.model_dump(mode="json")


@router.get("/api/decisions/{decision_id}/refined")
async def get_refined_by_decision(decision_id: str, repo: Repository = Depends(get_repo)) -> Dict[str, Any]:
    """Find existing refined requirement for a decision, or 404."""
    decision = repo.get_decision(decision_id)
    if decision is None:
        raise HTTPException(404, "decision not found")
    refined = repo.get_refined_by_decision(decision_id)
    if refined is None:
        raise HTTPException(404, "no refined requirement yet; call POST /refine")
    return refined.model_dump(mode="json")


@router.get("/api/refined-requirements/{refined_id}")
async def get_refined(refined_id: str, repo: Repository = Depends(get_repo)) -> Dict[str, Any]:
    refined = repo.get_refined(refined_id)
    if refined is None:
        raise HTTPException(404, "refined requirement not found")
    return refined.model_dump(mode="json")


@router.get("/api/refined-requirements/{refined_id}/export")
async def export_refined(
    refined_id: str,
    format: str = Query("markdown"),
    repo: Repository = Depends(get_repo),
):
    refined = repo.get_refined(refined_id)
    if refined is None:
        raise HTTPException(404, "refined requirement not found")
    if format != "markdown":
        raise HTTPException(400, "only format=markdown supported in MVP")
    return PlainTextResponse(export_markdown(refined), media_type="text/markdown; charset=utf-8")
