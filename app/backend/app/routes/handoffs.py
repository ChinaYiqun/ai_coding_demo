"""Handoff (Claude Code prompt / Cursor / issues / plan) endpoints."""
from __future__ import annotations

from typing import Any, Dict, Optional

from fastapi import APIRouter, Depends, HTTPException, Query
from fastapi.responses import PlainTextResponse

from ..repository import Repository, get_repo
from ..services.handoff_builder import build_handoff

router = APIRouter()


@router.post("/api/decisions/{decision_id}/handoff")
async def create_handoff(decision_id: str, repo: Repository = Depends(get_repo)) -> Dict[str, Any]:
    decision = repo.get_decision(decision_id)
    if decision is None:
        raise HTTPException(404, "decision not found")
    idea = repo.get_idea(decision.idea_id)
    if idea is None or not idea.parsed_requirement_id:
        raise HTTPException(400, "idea or parsed_requirement missing")
    parsed = repo.get_parsed(idea.parsed_requirement_id)
    if parsed is None:
        raise HTTPException(400, "parsed_requirement missing")

    # find latest refined for this decision
    refined = None
    for r in repo.refined.values():
        if r.decision_id == decision_id:
            refined = r
    if refined is None:
        raise HTTPException(400, "refined requirement missing; call /refine first")

    selected_project = (
        repo.get_candidate(decision.selected_project_id)
        if decision.selected_project_id
        else None
    )

    handoff = build_handoff(idea, parsed, decision, refined, selected_project)
    repo.save_handoff(handoff)
    idea.status = "implementation_planned"
    repo.save_idea(idea)
    return handoff.model_dump(mode="json")


@router.get("/api/decisions/{decision_id}/handoff")
async def get_handoff_by_decision(decision_id: str, repo: Repository = Depends(get_repo)) -> Dict[str, Any]:
    """Find existing handoff for a decision, or 404."""
    decision = repo.get_decision(decision_id)
    if decision is None:
        raise HTTPException(404, "decision not found")
    handoff = repo.get_handoff_by_decision(decision_id)
    if handoff is None:
        raise HTTPException(404, "no handoff yet; call POST /handoff")
    return handoff.model_dump(mode="json")


@router.get("/api/handoffs/{handoff_id}")
async def get_handoff(handoff_id: str, repo: Repository = Depends(get_repo)) -> Dict[str, Any]:
    h = repo.get_handoff(handoff_id)
    if h is None:
        raise HTTPException(404, "handoff not found")
    return h.model_dump(mode="json")


@router.get("/api/handoffs/{handoff_id}/export")
async def export_handoff(
    handoff_id: str,
    file: str = Query(..., pattern="^(claude_prompt|cursor|issues|plan)$"),
    repo: Repository = Depends(get_repo),
):
    h = repo.get_handoff(handoff_id)
    if h is None:
        raise HTTPException(404, "handoff not found")
    if file == "claude_prompt":
        return PlainTextResponse(h.claude_code_prompt, media_type="text/markdown; charset=utf-8")
    if file == "cursor":
        return PlainTextResponse("\n".join(h.cursor_tasks), media_type="text/plain; charset=utf-8")
    if file == "issues":
        return PlainTextResponse(h.issues_md, media_type="text/markdown; charset=utf-8")
    if file == "plan":
        return PlainTextResponse(h.implementation_plan_md, media_type="text/markdown; charset=utf-8")
    raise HTTPException(400, "unknown file")
