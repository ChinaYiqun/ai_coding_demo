"""Generate Claude Code Prompt / Cursor tasks / issues.md / implementation-plan.md."""
from __future__ import annotations

from typing import List, Optional

from ..models import (
    CandidateProject,
    DecisionPath,
    Handoff,
    Idea,
    ParsedRequirement,
    RefinedRequirement,
    UserDecision,
)
from ..repository import _new_id


def _build_claude_prompt(
    idea: Idea,
    parsed: ParsedRequirement,
    decision: UserDecision,
    refined: RefinedRequirement,
    project: Optional[CandidateProject],
) -> str:
    lines: List[str] = ["# Claude Code 执行 Prompt", ""]

    if decision.path == DecisionPath.fork_and_customize and project:
        lines += [
            f"你现在要基于开源项目 {project.name} 进行二次开发。",
            "",
            "## 项目地址",
            "",
            f"- {project.url}",
            "",
        ]
    elif decision.path == DecisionPath.try_directly and project:
        lines += [
            f"你现在要试用并按需调整开源项目 {project.name}。",
            "",
            "## 项目地址",
            "",
            f"- {project.url}",
            "",
        ]
    else:
        lines += [
            "你现在要从零开发以下产品。",
            "",
        ]

    lines += [
        "## 目标功能",
        "",
        idea.idea_text.strip(),
        "",
        "核心功能拆解：",
    ]
    for f in refined.feature_list or parsed.core_features:
        lines.append(f"- {f}")
    lines.append("")

    if project:
        stack = ", ".join(project.tech_stack) if project.tech_stack else "未识别"
        lines += [
            "## 已有项目能力",
            "",
            f"- 主要语言：{project.primary_language or '未识别'}",
            f"- 技术栈：{stack}",
            f"- 提供 Dockerfile：{'是' if project.has_dockerfile else '否'}",
            f"- 提供 docker-compose：{'是' if project.has_compose else '否'}",
            f"- License：{project.license or '未知'}",
            f"- README 摘要：{(project.readme_summary or '').strip()[:300]}",
            "",
        ]
    else:
        lines += [
            "## 已有项目能力",
            "",
            "- 无（从零开发）",
            "",
        ]

    lines += ["## 缺失功能 / Gap", ""]
    if refined.gap_analysis:
        for g in refined.gap_analysis:
            lines.append(f"- {g}")
    else:
        for f in refined.feature_list[:5]:
            lines.append(f"- 需要实现：{f}")
    lines.append("")

    lines += ["## 需要修改的模块", ""]
    if refined.tasks:
        for t in refined.tasks:
            lines.append(f"- {t.get('title','')} — {t.get('scope','')}")
    else:
        lines.append("- 见任务拆分")
    lines.append("")

    lines += ["## 验收标准", ""]
    for a in refined.acceptance_criteria or ["核心功能可用", "Docker Compose 一键启动"]:
        lines.append(f"- {a}")
    lines.append("")

    lines += [
        "## 部署要求",
        "",
        "- 使用 Docker Compose 一键启动",
        "- 提供 .env.example，仅占位符，不含真实密钥",
        "- README_DEPLOY.md 含启动 / 停止 / 日志 / 迁移 / 常见错误命令",
        "",
        "## 工作步骤",
        "",
        "1. 先阅读 README、package.json / requirements.txt 与目录结构",
        "2. 给出实现计划（以待办清单的形式）",
        "3. 按计划逐步修改代码并运行测试",
        "4. 完成后更新 README_DEPLOY.md 与 .env.example",
        "",
        "## 安全提示",
        "",
        "- 不要把真实 API Key 写入代码或提交到仓库",
        "- 不要直接执行不可信脚本",
        "- License 评估只是风险提示，不构成法律意见",
        "",
    ]

    return "\n".join(lines).rstrip() + "\n"


def _build_cursor_tasks(refined: RefinedRequirement) -> List[str]:
    tasks: List[str] = []
    for i, t in enumerate(refined.tasks, 1):
        tasks.append(
            f"[Task {i}] {t.get('title','')} — Scope: {t.get('scope','')} — "
            f"Acceptance: {t.get('acceptance','')}"
        )
    return tasks


def _build_issues_md(refined: RefinedRequirement) -> str:
    out = ["# Issues", ""]
    for i, t in enumerate(refined.tasks, 1):
        out += [
            f"## {i}. {t.get('title','')}",
            "",
            "### Scope",
            "",
            t.get("scope", "") or "_待补充_",
            "",
            "### Acceptance Criteria",
            "",
            t.get("acceptance", "") or "_待补充_",
            "",
        ]
    return "\n".join(out).rstrip() + "\n"


def _build_plan_md(
    idea: Idea,
    refined: RefinedRequirement,
    project: Optional[CandidateProject],
) -> str:
    lines = ["# Implementation Plan", ""]

    if project:
        lines += [
            f"基于 {project.name} ({project.url})，按 MVP / P1 / P2 三阶段推进。",
            "",
        ]
    else:
        lines += ["从零开发，按 MVP / P1 / P2 三阶段推进。", ""]

    total_tasks = len(refined.tasks)
    mvp_count = max(min(total_tasks, 5), 1) if total_tasks else 0
    p1_count = min(max(total_tasks - mvp_count, 0), 3)

    lines += ["## MVP", "", "目标：跑通端到端核心流程。", ""]
    for t in refined.tasks[:mvp_count]:
        lines.append(f"- {t.get('title','')}")
    lines.append("")

    lines += ["## P1（迭代增强）", ""]
    if p1_count == 0:
        lines.append("- _无_")
    else:
        for t in refined.tasks[mvp_count : mvp_count + p1_count]:
            lines.append(f"- {t.get('title','')}")
    lines.append("")

    lines += ["## P2（远期）", ""]
    rest = refined.tasks[mvp_count + p1_count :]
    if rest:
        for t in rest:
            lines.append(f"- {t.get('title','')}")
    else:
        lines += [
            "- 多用户 / 多租户",
            "- 付费与团队协作",
            "- 多云部署",
        ]
    lines.append("")

    lines += [
        "## 验收标准",
        "",
    ]
    for a in refined.acceptance_criteria:
        lines.append(f"- {a}")
    lines.append("")

    return "\n".join(lines).rstrip() + "\n"


def build_handoff(
    idea: Idea,
    parsed: ParsedRequirement,
    decision: UserDecision,
    refined: RefinedRequirement,
    selected_project: Optional[CandidateProject],
) -> Handoff:
    return Handoff(
        id=_new_id("handoff"),
        decision_id=decision.id,
        refined_requirement_id=refined.id,
        claude_code_prompt=_build_claude_prompt(idea, parsed, decision, refined, selected_project),
        cursor_tasks=_build_cursor_tasks(refined),
        issues_md=_build_issues_md(refined),
        implementation_plan_md=_build_plan_md(idea, refined, selected_project),
    )
