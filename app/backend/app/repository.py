"""Repository with JSON-file persistence (loads on init, saves on every write)."""
from __future__ import annotations

import asyncio
import uuid
from typing import Dict, List, Optional

from .models import (
    CandidateProject,
    DeploymentPlan,
    Handoff,
    Idea,
    Job,
    ParsedRequirement,
    ProjectScore,
    RefinedRequirement,
    UserDecision,
)
from .services.persistence import load_collection, save_collection


def _new_id(prefix: str) -> str:
    return f"{prefix}_{uuid.uuid4().hex[:12]}"


class Repository:
    def __init__(self) -> None:
        self.ideas: Dict[str, Idea] = load_collection("ideas", Idea)
        self.parsed: Dict[str, ParsedRequirement] = load_collection("parsed", ParsedRequirement)
        self.candidates: Dict[str, CandidateProject] = load_collection("candidates", CandidateProject)
        self.scores: Dict[str, ProjectScore] = load_collection("scores", ProjectScore)
        self.decisions: Dict[str, UserDecision] = load_collection("decisions", UserDecision)
        self.refined: Dict[str, RefinedRequirement] = load_collection("refined", RefinedRequirement)
        self.handoffs: Dict[str, Handoff] = load_collection("handoffs", Handoff)
        self.deployments: Dict[str, DeploymentPlan] = load_collection("deployments", DeploymentPlan)
        self.jobs: Dict[str, Job] = {}  # jobs are runtime-only, not persisted
        self._lock = asyncio.Lock()

    @property
    def lock(self) -> asyncio.Lock:
        return self._lock

    # idea
    def save_idea(self, idea: Idea) -> Idea:
        self.ideas[idea.id] = idea
        save_collection("ideas", self.ideas)
        return idea

    def get_idea(self, idea_id: str) -> Optional[Idea]:
        return self.ideas.get(idea_id)

    # parsed
    def save_parsed(self, parsed: ParsedRequirement) -> ParsedRequirement:
        self.parsed[parsed.id] = parsed
        save_collection("parsed", self.parsed)
        return parsed

    def get_parsed(self, parsed_id: str) -> Optional[ParsedRequirement]:
        return self.parsed.get(parsed_id)

    def get_parsed_by_idea(self, idea_id: str) -> Optional[ParsedRequirement]:
        for p in self.parsed.values():
            if p.idea_id == idea_id:
                return p
        return None

    # candidates
    def save_candidates(self, items: List[CandidateProject]) -> None:
        for c in items:
            self.candidates[c.id] = c
        save_collection("candidates", self.candidates)

    def list_candidates(self, idea_id: str) -> List[CandidateProject]:
        return [c for c in self.candidates.values() if c.idea_id == idea_id]

    def get_candidate(self, project_id: str) -> Optional[CandidateProject]:
        return self.candidates.get(project_id)

    # scores
    def save_scores(self, items: List[ProjectScore]) -> None:
        for s in items:
            self.scores[s.id] = s
        save_collection("scores", self.scores)

    def list_scores(self, idea_id: str) -> List[ProjectScore]:
        return [s for s in self.scores.values() if s.idea_id == idea_id]

    def get_score_for_project(self, project_id: str) -> Optional[ProjectScore]:
        for s in self.scores.values():
            if s.project_id == project_id:
                return s
        return None

    # decisions
    def save_decision(self, decision: UserDecision) -> UserDecision:
        self.decisions[decision.id] = decision
        save_collection("decisions", self.decisions)
        return decision

    def get_decision(self, decision_id: str) -> Optional[UserDecision]:
        return self.decisions.get(decision_id)

    def get_decision_by_idea(self, idea_id: str) -> Optional[UserDecision]:
        latest: Optional[UserDecision] = None
        for d in self.decisions.values():
            if d.idea_id == idea_id:
                if latest is None or d.created_at > latest.created_at:
                    latest = d
        return latest

    # refined
    def save_refined(self, refined: RefinedRequirement) -> RefinedRequirement:
        self.refined[refined.id] = refined
        save_collection("refined", self.refined)
        return refined

    def get_refined(self, refined_id: str) -> Optional[RefinedRequirement]:
        return self.refined.get(refined_id)

    def get_refined_by_decision(self, decision_id: str) -> Optional[RefinedRequirement]:
        for r in self.refined.values():
            if r.decision_id == decision_id:
                return r
        return None

    # handoffs
    def save_handoff(self, h: Handoff) -> Handoff:
        self.handoffs[h.id] = h
        save_collection("handoffs", self.handoffs)
        return h

    def get_handoff(self, handoff_id: str) -> Optional[Handoff]:
        return self.handoffs.get(handoff_id)

    def get_handoff_by_decision(self, decision_id: str) -> Optional[Handoff]:
        for h in self.handoffs.values():
            if h.decision_id == decision_id:
                return h
        return None

    # deployments
    def save_deployment(self, d: DeploymentPlan) -> DeploymentPlan:
        self.deployments[d.id] = d
        save_collection("deployments", self.deployments)
        return d

    def get_deployment(self, deployment_id: str) -> Optional[DeploymentPlan]:
        return self.deployments.get(deployment_id)

    def get_deployment_by_decision(self, decision_id: str, target: str) -> Optional[DeploymentPlan]:
        latest: Optional[DeploymentPlan] = None
        for d in self.deployments.values():
            if d.decision_id == decision_id and d.target.value == target:
                if latest is None or d.created_at > latest.created_at:
                    latest = d
        return latest

    def get_deployment_by_project(self, project_id: str, target: str) -> Optional[DeploymentPlan]:
        latest: Optional[DeploymentPlan] = None
        for d in self.deployments.values():
            if d.project_id == project_id and d.decision_id is None and d.target.value == target:
                if latest is None or d.created_at > latest.created_at:
                    latest = d
        return latest

    # jobs (runtime only)
    def save_job(self, job: Job) -> Job:
        self.jobs[job.id] = job
        return job

    def get_job(self, job_id: str) -> Optional[Job]:
        return self.jobs.get(job_id)


_repo: Repository | None = None


def get_repo() -> Repository:
    global _repo
    if _repo is None:
        _repo = Repository()
    return _repo


def reset_repo() -> None:
    """Test helper."""
    global _repo
    _repo = Repository()
