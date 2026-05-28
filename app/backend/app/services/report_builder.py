"""Build the candidate report from scored projects."""
from __future__ import annotations

from typing import List

from ..models import CandidateProject, CandidateReport, ProjectScore


LICENSE_DISCLAIMER = "License 评估只是风险提示，不构成法律意见。"


def build_report(
    candidates: List[CandidateProject], scores: List[ProjectScore], idea_id: str = ""
) -> CandidateReport:
    by_id = {c.id: c for c in candidates}
    sorted_scores = sorted(scores, key=lambda s: s.total_score, reverse=True)

    n_total = len(sorted_scores)
    try_count = sum(1 for s in sorted_scores if s.recommendation == "推荐直接试用")
    fork_count = sum(1 for s in sorted_scores if s.recommendation == "推荐二次开发")
    skip_count = sum(1 for s in sorted_scores if s.recommendation == "不建议使用")

    recommended_id = sorted_scores[0].project_id if sorted_scores else None
    recommended_name = ""
    if recommended_id and recommended_id in by_id:
        recommended_name = by_id[recommended_id].name

    summary = (
        f"本次根据你的想法共找到 {n_total} 个候选开源项目。"
        f"其中 {try_count} 个适合直接试用，{fork_count} 个适合二次开发，"
        f"{skip_count} 个不建议直接使用。"
    )
    if recommended_name:
        summary += f" 综合评分推荐优先查看 {recommended_name}。"

    projects_payload = []
    comparison_table = []
    for s in sorted_scores:
        proj = by_id.get(s.project_id)
        if proj is None:
            continue
        projects_payload.append({
            "project": _project_view(proj),
            "score": _score_view(s),
        })
        comparison_table.append({
            "name": proj.name,
            "score": s.total_score,
            "license": proj.license,
            "docker": proj.has_dockerfile or proj.has_compose,
            "tech_stack": proj.tech_stack,
            "stars": proj.stars,
            "recommendation": s.recommendation,
        })

    next_actions = ["试用部署", "基于它二开", "从零开发"]

    notices = [LICENSE_DISCLAIMER]
    if any("License 风险" in s.tags for s in sorted_scores):
        notices.append("有项目存在 License 风险，请仔细阅读其授权条款。")
    notices.append("不要直接运行不可信开源项目，先阅读 Dockerfile 和 install 脚本。")

    return CandidateReport(
        idea_id=idea_id,
        summary=summary,
        recommended_project_id=recommended_id,
        projects=projects_payload,
        comparison_table=comparison_table,
        next_actions=next_actions,
        notices=notices,
        legal_notice=LICENSE_DISCLAIMER,
    )


def _project_view(proj: CandidateProject) -> dict:
    """Match frontend lib/types.ts `CandidateProject` shape."""
    readme_quality = "missing"
    n = proj.readme_length
    if n >= 1000:
        readme_quality = "high"
    elif n >= 500:
        readme_quality = "medium"
    elif n > 0:
        readme_quality = "low"
    return {
        "id": proj.id,
        "idea_id": proj.idea_id,
        "name": proj.name,
        "url": proj.url,
        "description": proj.description,
        "stars": proj.stars,
        "forks": proj.forks,
        "last_updated_at": proj.last_updated_at.isoformat() if proj.last_updated_at else None,
        "primary_language": proj.primary_language or None,
        "tech_stack": proj.tech_stack,
        "license": proj.license or None,
        "has_dockerfile": proj.has_dockerfile,
        "has_compose": proj.has_compose,
        "has_demo": proj.has_demo,
        "readme_summary": proj.readme_summary,
        "readme_quality": readme_quality,
        "issue_activity": "unknown",
        "pr_activity": "unknown",
    }


def _score_view(s: ProjectScore) -> dict:
    return {
        "id": s.id,
        "project_id": s.project_id,
        "total_score": s.total_score,
        "feature_match": s.feature_match,
        "activity": s.activity,
        "community": s.community,
        "license_score": s.license_score,
        "docker_score": s.docker_score,
        "docs_score": s.docs_score,
        "stack_match": s.stack_match,
        "complexity": s.complexity,
        "recommendation": s.recommendation,
        "reasons": s.reasons,
        "risks": s.risks,
        "tags": s.tags,
    }
