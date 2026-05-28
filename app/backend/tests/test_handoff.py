from app.models import (
    CandidateProject,
    DecisionPath,
    Idea,
    ParsedRequirement,
    RefinedRequirement,
    UserDecision,
)
from app.services.handoff_builder import build_handoff


def test_claude_prompt_contains_required_sections():
    idea = Idea(id="idea", idea_text="一个 AI 简历优化工具")
    parsed = ParsedRequirement(
        id="req", idea_id="idea",
        core_features=["上传简历", "解析 JD", "生成建议"],
        search_keywords=["resume", "ai", "jd", "matching"],
    )
    project = CandidateProject(
        id="proj", idea_id="idea",
        name="acme/resume-ai",
        url="https://github.com/acme/resume-ai",
        primary_language="TypeScript",
        tech_stack=["Next.js"],
        license="MIT",
        has_dockerfile=True,
        has_compose=False,
        readme_summary="An AI resume builder.",
    )
    decision = UserDecision(
        id="decision", idea_id="idea",
        selected_project_id="proj",
        path=DecisionPath.fork_and_customize,
    )
    refined = RefinedRequirement(
        id="ref", decision_id="decision", idea_id="idea",
        feature_list=["上传简历", "解析 JD", "生成建议"],
        tasks=[
            {"title": "T1", "scope": "scope1", "acceptance": "acc1"},
            {"title": "T2", "scope": "scope2", "acceptance": "acc2"},
        ],
        acceptance_criteria=["端到端可用"],
        gap_analysis=["原项目缺少 JD 解析"],
    )

    h = build_handoff(idea, parsed, decision, refined, project)
    p = h.claude_code_prompt
    assert "目标功能" in p
    assert "已有项目能力" in p
    assert "缺失功能" in p or "Gap" in p
    assert "验收标准" in p
    assert "部署要求" in p
    assert "License 评估" in p
    # cursor tasks
    assert len(h.cursor_tasks) == 2
    assert "Task 1" in h.cursor_tasks[0]
    # issues_md headers
    assert h.issues_md.count("## 1.") >= 1
    # plan markdown
    assert "MVP" in h.implementation_plan_md
    assert "P1" in h.implementation_plan_md
    assert "P2" in h.implementation_plan_md
