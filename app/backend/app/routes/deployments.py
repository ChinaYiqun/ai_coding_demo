"""Deployment plan endpoints (decision-level and project-level)."""
from __future__ import annotations

from typing import Any, Dict, Optional

from fastapi import APIRouter, Body, Depends, HTTPException
from fastapi.responses import PlainTextResponse

from ..models import DeploymentTarget
from ..repository import Repository, get_repo
from ..services.docker_planner import build_deployment_plan, get_dockerignore

router = APIRouter()


def _parse_target(payload: Optional[Dict[str, Any]]) -> DeploymentTarget:
    if not payload:
        return DeploymentTarget.local
    raw = payload.get("target", "local")
    try:
        return DeploymentTarget(raw)
    except ValueError:
        raise HTTPException(400, f"invalid target '{raw}'; expected one of {[t.value for t in DeploymentTarget]}")


@router.post("/api/decisions/{decision_id}/deployment-plan")
async def create_deployment_plan(
    decision_id: str,
    payload: Optional[Dict[str, Any]] = Body(default=None),
    repo: Repository = Depends(get_repo),
) -> Dict[str, Any]:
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
    target = _parse_target(payload)
    plan = build_deployment_plan(
        decision_id=decision_id,
        parsed=parsed,
        selected_project=selected_project,
        target=target,
    )
    repo.save_deployment(plan)
    idea.status = "deployment_generated"
    repo.save_idea(idea)
    return plan.model_dump(mode="json")


@router.post("/api/projects/{project_id}/deployment-plan")
async def create_deployment_plan_for_project(
    project_id: str,
    payload: Optional[Dict[str, Any]] = Body(default=None),
    repo: Repository = Depends(get_repo),
) -> Dict[str, Any]:
    candidate = repo.get_candidate(project_id)
    if candidate is None:
        raise HTTPException(404, "project not found")
    idea = repo.get_idea(candidate.idea_id)
    if idea is None or not idea.parsed_requirement_id:
        raise HTTPException(400, "idea or parsed_requirement missing")
    parsed = repo.get_parsed(idea.parsed_requirement_id)
    if parsed is None:
        raise HTTPException(400, "parsed_requirement missing")
    target = _parse_target(payload)
    plan = build_deployment_plan(
        decision_id=None,
        parsed=parsed,
        selected_project=candidate,
        target=target,
    )
    repo.save_deployment(plan)
    return plan.model_dump(mode="json")


@router.get("/api/deployment-plans/{plan_id}")
async def get_plan(plan_id: str, repo: Repository = Depends(get_repo)) -> Dict[str, Any]:
    plan = repo.get_deployment(plan_id)
    if plan is None:
        raise HTTPException(404, "deployment plan not found")
    return plan.model_dump(mode="json")


@router.get("/api/decisions/{decision_id}/deployment-plan")
async def get_plan_by_decision(
    decision_id: str,
    target: str = "local",
    repo: Repository = Depends(get_repo),
) -> Dict[str, Any]:
    """Find existing deployment plan for a decision and target, or 404."""
    decision = repo.get_decision(decision_id)
    if decision is None:
        raise HTTPException(404, "decision not found")
    plan = repo.get_deployment_by_decision(decision_id, target)
    if plan is None:
        raise HTTPException(404, "no deployment plan yet; call POST /deployment-plan")
    return plan.model_dump(mode="json")


@router.get("/api/projects/{project_id}/deployment-plan")
async def get_plan_by_project(
    project_id: str,
    target: str = "local",
    repo: Repository = Depends(get_repo),
) -> Dict[str, Any]:
    """Find existing deployment plan for a project (no decision) and target, or 404."""
    plan = repo.get_deployment_by_project(project_id, target)
    if plan is None:
        raise HTTPException(404, "no deployment plan yet; call POST /deployment-plan")
    return plan.model_dump(mode="json")


_FILENAME_MAP = {
    "dockerfile": ("Dockerfile", "text/plain; charset=utf-8"),
    "compose": ("docker-compose.yml", "application/yaml; charset=utf-8"),
    "env_example": (".env.example", "text/plain; charset=utf-8"),
    "readme": ("README_DEPLOY.md", "text/markdown; charset=utf-8"),
    "dockerignore": (".dockerignore", "text/plain; charset=utf-8"),
    "nginx": ("nginx.conf", "text/plain; charset=utf-8"),
}


@router.get("/api/deployment-plans/{plan_id}/files/{filename}")
async def get_plan_file(
    plan_id: str,
    filename: str,
    repo: Repository = Depends(get_repo),
):
    plan = repo.get_deployment(plan_id)
    if plan is None:
        raise HTTPException(404, "deployment plan not found")
    if filename not in _FILENAME_MAP:
        raise HTTPException(400, f"unknown filename; expected one of {list(_FILENAME_MAP)}")
    download_name, media = _FILENAME_MAP[filename]
    if filename == "dockerfile":
        content = plan.dockerfile
    elif filename == "compose":
        content = plan.docker_compose
    elif filename == "env_example":
        content = plan.env_example
    elif filename == "readme":
        content = plan.deploy_readme
    elif filename == "nginx":
        content = plan.nginx_conf
    else:  # dockerignore
        content = get_dockerignore()
    headers = {"Content-Disposition": f'attachment; filename="{download_name}"'}
    return PlainTextResponse(content, media_type=media, headers=headers)
