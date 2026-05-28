"""8-dimension project scoring."""
from __future__ import annotations

import logging
import math
from datetime import datetime, timezone
from typing import Iterable, List, Tuple

from ..models import CandidateProject, ParsedRequirement, ProjectScore
from ..prompts import SCORING_REASONS_SYSTEM, SCORING_REASONS_USER_TEMPLATE
from ..repository import _new_id
from .llm_provider import LLMProvider, LLMUnavailable

logger = logging.getLogger(__name__)


PERMISSIVE = {"MIT", "Apache-2.0", "BSD-2-Clause", "BSD-3-Clause", "ISC", "0BSD", "Unlicense"}
WEAK_COPYLEFT = {"MPL-2.0", "LGPL-2.1", "LGPL-3.0"}
COPYLEFT = {"GPL-2.0", "GPL-3.0"}
STRONG_COPYLEFT = {"AGPL-3.0"}


def _score_feature_match(parsed: ParsedRequirement, project: CandidateProject) -> float:
    keywords = [k.lower() for k in parsed.search_keywords if k]
    if not keywords:
        return 15.0
    haystack = " ".join([
        project.name.lower(),
        project.description.lower(),
        " ".join(project.topics).lower(),
        project.readme_summary.lower(),
    ])
    hits = 0
    for k in keywords:
        # split multi-word phrase, allow partial match
        parts = [p for p in k.split() if p]
        if all(p in haystack for p in parts):
            hits += 1
    ratio = hits / len(keywords)
    return round(min(ratio * 30, 30), 2)


def _score_activity(project: CandidateProject) -> float:
    if not project.last_updated_at:
        return 0
    now = datetime.now(timezone.utc)
    last = project.last_updated_at
    if last.tzinfo is None:
        last = last.replace(tzinfo=timezone.utc)
    days = (now - last).days
    if days <= 30:
        return 15
    if days <= 90:
        return 10
    if days <= 180:
        return 5
    if days <= 365:
        return 2
    return 0


def _score_community(project: CandidateProject) -> float:
    return round(min(math.log10(project.stars + 1) * 2, 10), 2)


def _score_license(project: CandidateProject) -> Tuple[float, str]:
    lic = (project.license or "").upper().replace("LICENSE", "").strip()
    raw = project.license or ""
    spdx = raw.upper()
    if spdx in {x.upper() for x in PERMISSIVE}:
        return 10, "permissive"
    if spdx in {x.upper() for x in WEAK_COPYLEFT}:
        return 7, "weak-copyleft"
    if spdx in {x.upper() for x in COPYLEFT}:
        return 4, "copyleft"
    if spdx in {x.upper() for x in STRONG_COPYLEFT}:
        return 2, "strong-copyleft"
    return 2, "unknown"


def _score_docker(project: CandidateProject) -> float:
    return (5 if project.has_dockerfile else 0) + (5 if project.has_compose else 0)


def _score_docs(project: CandidateProject) -> float:
    n = project.readme_length
    if n >= 1000:
        return 10
    if n >= 500:
        return 7
    if n >= 100:
        return 4
    return 0


def _score_stack_match(parsed: ParsedRequirement, project: CandidateProject, preferred: List[str]) -> float:
    pref = [s.lower() for s in preferred if s]
    if not pref:
        return 5  # neutral baseline
    proj_tech = {t.lower() for t in project.tech_stack}
    proj_tech.add((project.primary_language or "").lower())
    hits = sum(1 for p in pref if p in proj_tech)
    return round(hits / len(pref) * 10, 2)


def _score_complexity(project: CandidateProject) -> float:
    """Lower is simpler; we map readme_length+stars heuristic to a 0-5 readability score."""
    n = project.readme_length
    # well-documented short projects = 5, gigantic ones = 2
    if n >= 8000:
        return 2
    if n >= 3000:
        return 4
    if n >= 500:
        return 5
    return 3


def _label(total: float, project: CandidateProject, license_kind: str) -> Tuple[str, List[str]]:
    tags: List[str] = []
    if total >= 60 and project.has_dockerfile:
        rec = "推荐直接试用"
    elif total >= 45:
        rec = "推荐二次开发"
    elif total >= 25:
        rec = "可参考但不建议直接使用"
    else:
        rec = "不建议使用"

    if license_kind in {"copyleft", "strong-copyleft", "unknown"}:
        tags.append("License 风险")
    if not project.has_dockerfile and not project.has_compose:
        tags.append("部署风险")
    if project.last_updated_at is None:
        tags.append("维护风险")
    return rec, tags


async def _llm_reasons(
    llm: LLMProvider,
    parsed: ParsedRequirement,
    project: CandidateProject,
) -> Tuple[List[str], List[str]]:
    if not llm.enabled:
        return _rule_reasons(parsed, project)
    days_ago = -1
    if project.last_updated_at:
        last = project.last_updated_at
        if last.tzinfo is None:
            last = last.replace(tzinfo=timezone.utc)
        days_ago = (datetime.now(timezone.utc) - last).days
    user = SCORING_REASONS_USER_TEMPLATE.format(
        keywords=", ".join(parsed.search_keywords[:6]),
        preferred_stack=", ".join(parsed.possible_stack[:4]) or "(none)",
        name=project.name,
        description=project.description[:300],
        topics=", ".join(project.topics[:8]),
        license=project.license or "unknown",
        stars=project.stars,
        has_dockerfile=project.has_dockerfile,
        has_compose=project.has_compose,
        days_ago=days_ago,
    )
    try:
        data = await llm.chat_json(SCORING_REASONS_SYSTEM, user, temperature=0.3)
        reasons = [str(x) for x in data.get("reasons", []) if x][:4]
        risks = [str(x) for x in data.get("risks", []) if x][:3]
        if not reasons and not risks:
            return _rule_reasons(parsed, project)
        return reasons, risks
    except LLMUnavailable:
        return _rule_reasons(parsed, project)


def _rule_reasons(parsed: ParsedRequirement, project: CandidateProject) -> Tuple[List[str], List[str]]:
    reasons: List[str] = []
    risks: List[str] = []
    if project.has_dockerfile:
        reasons.append("提供 Dockerfile，可快速本地试用")
    if project.has_compose:
        reasons.append("提供 docker-compose，部署成本低")
    if project.stars > 1000:
        reasons.append(f"社区热度高（{project.stars} stars）")
    if project.readme_length > 1500:
        reasons.append("README 较完整，便于上手")
    if not reasons:
        reasons.append("基本信息可用，可用作参考实现")

    if not project.license:
        risks.append("缺少 License，商用前需确认授权")
    elif project.license.upper() in {"GPL-3.0", "AGPL-3.0", "GPL-2.0"}:
        risks.append(f"License 为 {project.license}，二开商用需评估合规风险")
    if not (project.has_dockerfile or project.has_compose):
        risks.append("没有 Docker 配置，部署需要自行整理")
    if project.last_updated_at is None:
        risks.append("无法确认维护活跃度")
    return reasons[:4], risks[:3]


async def score_projects(
    parsed: ParsedRequirement,
    candidates: Iterable[CandidateProject],
    *,
    preferred_stack: List[str],
    llm: LLMProvider,
    on_progress=None,
) -> List[ProjectScore]:
    out: List[ProjectScore] = []
    candidate_list = list(candidates)
    for i, project in enumerate(candidate_list, 1):
        if on_progress:
            on_progress(f"正在评分 {i}/{len(candidate_list)}: {project.name}")
        feature = _score_feature_match(parsed, project)
        activity = _score_activity(project)
        community = _score_community(project)
        license_score, license_kind = _score_license(project)
        docker = _score_docker(project)
        docs = _score_docs(project)
        stack = _score_stack_match(parsed, project, preferred_stack or parsed.possible_stack)
        complexity = _score_complexity(project)
        total = round(
            feature + activity + community + license_score + docker + docs + stack + complexity, 2
        )
        rec, tags = _label(total, project, license_kind)
        reasons, risks = await _llm_reasons(llm, parsed, project)
        if "License 风险" in tags and not any("License" in r or "license" in r for r in risks):
            risks.append("License 评估只是风险提示，不构成法律意见")

        out.append(
            ProjectScore(
                id=_new_id("score"),
                project_id=project.id,
                idea_id=project.idea_id,
                total_score=total,
                feature_match=feature,
                activity=activity,
                community=community,
                license_score=license_score,
                docker_score=docker,
                docs_score=docs,
                stack_match=stack,
                complexity=complexity,
                recommendation=rec,
                tags=tags,
                reasons=reasons,
                risks=risks,
            )
        )
    return out
