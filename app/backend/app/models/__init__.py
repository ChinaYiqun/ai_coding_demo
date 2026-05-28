"""Pydantic v2 domain models. See docs/04-data-and-api/01-domain-model.md."""
from __future__ import annotations

from datetime import datetime, timezone
from enum import Enum
from typing import Any, Dict, List, Optional

from pydantic import BaseModel, Field


def _now() -> datetime:
    return datetime.now(timezone.utc)


# --------------------------- Idea ---------------------------


class IdeaCreate(BaseModel):
    idea_text: str = Field(min_length=1, max_length=5000)
    preferred_stack: List[str] = Field(default_factory=list)
    prefer_open_source: bool = True
    need_docker: bool = True


class Idea(BaseModel):
    id: str
    user_id: str = "anonymous"
    idea_text: str
    preferred_stack: List[str] = Field(default_factory=list)
    prefer_open_source: bool = True
    need_docker: bool = True
    created_at: datetime = Field(default_factory=_now)

    # status machine + cross-references
    status: str = "draft_idea"
    parsed_requirement_id: Optional[str] = None
    candidate_ids: List[str] = Field(default_factory=list)
    score_ids: List[str] = Field(default_factory=list)
    decision_id: Optional[str] = None


# --------------------------- ParsedRequirement ---------------------------


class ParsedRequirement(BaseModel):
    id: str
    idea_id: str
    product_type: List[str] = Field(default_factory=list)
    target_users: List[str] = Field(default_factory=list)
    core_objects: List[str] = Field(default_factory=list)
    core_features: List[str] = Field(default_factory=list)
    ai_capabilities: List[str] = Field(default_factory=list)
    possible_stack: List[str] = Field(default_factory=list)
    search_keywords: List[str] = Field(default_factory=list)
    assumptions: List[str] = Field(default_factory=list)
    created_at: datetime = Field(default_factory=_now)


# --------------------------- CandidateProject ---------------------------


class CandidateProject(BaseModel):
    id: str
    idea_id: str
    name: str
    url: str
    description: str = ""
    stars: int = 0
    forks: int = 0
    last_updated_at: Optional[datetime] = None
    primary_language: str = ""
    tech_stack: List[str] = Field(default_factory=list)
    license: str = ""
    has_dockerfile: bool = False
    has_compose: bool = False
    has_demo: bool = False
    readme_summary: str = ""
    readme_length: int = 0
    topics: List[str] = Field(default_factory=list)


# --------------------------- ProjectScore ---------------------------


class ProjectScore(BaseModel):
    id: str
    project_id: str
    idea_id: str
    total_score: float = 0
    feature_match: float = 0
    activity: float = 0
    community: float = 0
    license_score: float = 0
    docker_score: float = 0
    docs_score: float = 0
    stack_match: float = 0
    complexity: float = 0
    recommendation: str = ""
    tags: List[str] = Field(default_factory=list)
    reasons: List[str] = Field(default_factory=list)
    risks: List[str] = Field(default_factory=list)


# --------------------------- UserDecision ---------------------------


class DecisionPath(str, Enum):
    try_directly = "try_directly"
    fork_and_customize = "fork_and_customize"
    build_from_scratch = "build_from_scratch"


class DecisionCreate(BaseModel):
    selected_project_id: Optional[str] = None
    path: DecisionPath
    reason: str = ""


class UserDecision(BaseModel):
    id: str
    idea_id: str
    selected_project_id: Optional[str] = None
    path: DecisionPath
    reason: str = ""
    created_at: datetime = Field(default_factory=_now)


# --------------------------- RefinedRequirement ---------------------------


class RefinedRequirement(BaseModel):
    id: str
    decision_id: str
    idea_id: str
    prd_markdown: str = ""
    feature_list: List[str] = Field(default_factory=list)
    user_flows: List[str] = Field(default_factory=list)
    pages: List[str] = Field(default_factory=list)
    api_draft: List[Dict[str, str]] = Field(default_factory=list)
    db_models: List[Dict[str, Any]] = Field(default_factory=list)
    tasks: List[Dict[str, Any]] = Field(default_factory=list)
    acceptance_criteria: List[str] = Field(default_factory=list)
    acceptance: List[str] = Field(default_factory=list)
    gap_analysis: List[str] = Field(default_factory=list)  # only used in fork path
    gap_analysis_existing: List[str] = Field(default_factory=list)
    gap_analysis_missing: List[str] = Field(default_factory=list)
    modules_to_modify: List[str] = Field(default_factory=list)
    modules_to_add: List[str] = Field(default_factory=list)
    risks: List[str] = Field(default_factory=list)
    iteration_plan: Dict[str, List[str]] = Field(
        default_factory=lambda: {"mvp": [], "p1": [], "p2": []}
    )
    defaults_applied: List[str] = Field(default_factory=list)
    created_at: datetime = Field(default_factory=_now)


# --------------------------- Handoff ---------------------------


class Handoff(BaseModel):
    id: str
    decision_id: str
    refined_requirement_id: Optional[str] = None
    claude_code_prompt: str = ""
    cursor_tasks: List[str] = Field(default_factory=list)
    issues_md: str = ""
    implementation_plan_md: str = ""
    created_at: datetime = Field(default_factory=_now)


# --------------------------- DeploymentPlan ---------------------------


class DeploymentTarget(str, Enum):
    local = "local"
    vps = "vps"
    cloud = "cloud"


class DeploymentPlan(BaseModel):
    id: str
    decision_id: Optional[str] = None
    project_id: Optional[str] = None
    detected_stack: List[str] = Field(default_factory=list)
    dockerfile: str = ""
    docker_compose: str = ""
    env_example: str = ""
    deploy_readme: str = ""
    nginx_conf: str = ""
    target: DeploymentTarget = DeploymentTarget.local
    notes: List[str] = Field(default_factory=list)
    has_existing_dockerfile: bool = False
    has_existing_compose: bool = False
    start_command: str = "docker compose up -d --build"
    stop_command: str = "docker compose down"
    logs_command: str = "docker compose logs -f"
    troubleshooting: List[str] = Field(default_factory=list)
    legal_notice: str = "License 评估只是风险提示，不构成法律意见。"
    created_at: datetime = Field(default_factory=_now)


# --------------------------- Job (async tasks) ---------------------------


class JobStatus(str, Enum):
    queued = "queued"
    running = "running"
    completed = "completed"
    failed = "failed"


class Job(BaseModel):
    id: str
    kind: str  # "search" or "score"
    idea_id: str
    status: JobStatus = JobStatus.queued
    result_ref: Optional[str] = None
    error: Optional[str] = None
    progress: List[str] = Field(default_factory=list)
    created_at: datetime = Field(default_factory=_now)
    updated_at: datetime = Field(default_factory=_now)


# --------------------------- Report ---------------------------


class CandidateReport(BaseModel):
    idea_id: str = ""
    summary: str
    recommended_project_id: Optional[str] = None
    projects: List[Dict[str, Any]] = Field(default_factory=list)
    comparison_table: List[Dict[str, Any]] = Field(default_factory=list)
    next_actions: List[str] = Field(default_factory=list)
    notices: List[str] = Field(default_factory=list)
    legal_notice: str = "License 评估只是风险提示，不构成法律意见。"
