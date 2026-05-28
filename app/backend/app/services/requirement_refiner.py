"""Refine requirements -> PRD + tasks + acceptance, with default-value strategy."""
from __future__ import annotations

import logging
from typing import Any, Dict, List, Optional

from ..models import (
    CandidateProject,
    DecisionPath,
    Idea,
    ParsedRequirement,
    ProjectScore,
    RefinedRequirement,
    UserDecision,
)
from ..prompts import PRD_SYSTEM, PRD_USER_TEMPLATE
from ..repository import _new_id
from .llm_provider import LLMProvider, LLMUnavailable

logger = logging.getLogger(__name__)


def _apply_defaults(parsed: ParsedRequirement, idea: Idea) -> Dict[str, Any]:
    defaults: Dict[str, Any] = {
        "auth": "邮箱登录或 GitHub 登录",
        "database": "PostgreSQL",
        "deployment": "Docker Compose" if idea.need_docker else "本地运行",
        "ai_model": "可配置 LLM Provider（OpenAI 兼容）",
        "file_upload": "本地存储或 S3 兼容存储二选一",
    }
    return defaults


def _rule_based_refine(
    idea: Idea,
    parsed: ParsedRequirement,
    decision: UserDecision,
    selected_project: Optional[CandidateProject],
    score: Optional[ProjectScore],
) -> Dict[str, Any]:
    defaults = _apply_defaults(parsed, idea)

    feature_list = list(parsed.core_features)
    if not feature_list:
        feature_list = ["核心功能 1", "核心功能 2", "核心功能 3"]

    user_flows = [
        f"用户进入产品 -> 注册或匿名 -> 使用核心功能 -> 查看结果 -> 导出/分享",
    ]

    pages = ["首页", "需求输入页", "结果展示页", "用户中心"]

    api_draft = [
        {"method": "POST", "path": "/api/auth/login", "desc": "用户登录"},
        {"method": "POST", "path": "/api/projects", "desc": "创建项目"},
        {"method": "GET", "path": "/api/projects/{id}", "desc": "项目详情"},
    ]

    db_models = [
        {"name": "User", "fields": ["id", "email", "created_at"]},
        {"name": "Project", "fields": ["id", "user_id", "name", "data", "created_at"]},
    ]

    tasks = []
    for i, feat in enumerate(feature_list, 1):
        tasks.append({
            "title": f"任务 {i}：实现「{feat}」",
            "scope": f"实现 {feat} 的核心流程，包括前端表单、后端 API 和数据存储",
            "acceptance": f"用户可以完成 {feat}，结果持久化到数据库，刷新后仍存在",
        })

    tasks.append({
        "title": f"任务 {len(tasks) + 1}：Docker 化部署",
        "scope": "编写 Dockerfile 和 docker-compose.yml，提供 .env.example",
        "acceptance": "执行 `docker compose up -d --build` 后可访问服务",
    })

    acceptance_criteria = [
        "覆盖核心功能的端到端流程",
        f"使用 {defaults['database']} 持久化数据",
        f"通过 {defaults['deployment']} 一键启动",
        "提供 .env.example，无真实密钥",
    ]

    gap_analysis: List[str] = []
    if decision.path == DecisionPath.fork_and_customize and selected_project:
        gap_analysis.append(
            f"已有项目 {selected_project.name} 提供基础能力，但缺失：{'、'.join(parsed.core_features[:3])}"
        )
        if not selected_project.has_dockerfile:
            gap_analysis.append("已有项目无 Dockerfile，需要补充容器化")
        if score and score.tags:
            gap_analysis.append(f"已有项目风险标签：{'、'.join(score.tags)}")

    head_lines = [f"# 产品需求文档", "", f"## 想法描述", "", idea.idea_text.strip(), ""]
    if parsed.product_type:
        head_lines += [f"## 产品类型", "", "- " + "\n- ".join(parsed.product_type), ""]
    if parsed.target_users:
        head_lines += [f"## 目标用户", "", "- " + "\n- ".join(parsed.target_users), ""]
    head_lines += [
        "## MVP 功能",
        "",
        "- " + "\n- ".join(feature_list),
        "",
        "## 默认值",
        "",
        f"- 登录：{defaults['auth']}",
        f"- 数据库：{defaults['database']}",
        f"- 部署：{defaults['deployment']}",
        f"- AI 模型：{defaults['ai_model']}",
        f"- 文件存储：{defaults['file_upload']}",
        "",
    ]
    if decision.path == DecisionPath.fork_and_customize and selected_project:
        head_lines += [
            "## 二开依据",
            "",
            f"基于 {selected_project.name} ({selected_project.url}) 进行二次开发。",
            "",
        ]
    elif decision.path == DecisionPath.try_directly and selected_project:
        head_lines += [
            "## 直接试用",
            "",
            f"试用 {selected_project.name} ({selected_project.url}) 评估是否满足需求。",
            "",
        ]
    head_lines.append("## 非目标")
    head_lines += ["", "- 不在 MVP 范围：多租户、企业级权限、付费、团队协作", ""]
    prd_markdown = "\n".join(head_lines)

    return {
        "prd_markdown": prd_markdown,
        "feature_list": feature_list,
        "user_flows": user_flows,
        "pages": pages,
        "api_draft": api_draft,
        "db_models": db_models,
        "tasks": tasks,
        "acceptance_criteria": acceptance_criteria,
        "gap_analysis": gap_analysis,
    }


async def refine_requirement(
    idea: Idea,
    parsed: ParsedRequirement,
    decision: UserDecision,
    selected_project: Optional[CandidateProject],
    score: Optional[ProjectScore],
    llm: LLMProvider,
) -> RefinedRequirement:
    fallback = _rule_based_refine(idea, parsed, decision, selected_project, score)
    data = fallback

    if llm.enabled:
        try:
            user = PRD_USER_TEMPLATE.format(
                idea_text=idea.idea_text,
                path=decision.path.value,
                selected_project=(selected_project.name if selected_project else "null"),
                parsed=parsed.model_dump(mode="json"),
                defaults=_apply_defaults(parsed, idea),
            )
            llm_data = await llm.chat_json(PRD_SYSTEM, user, temperature=0.3)
            # accept partial - merge w/ fallback
            for k in (
                "prd_markdown", "feature_list", "user_flows", "pages",
                "api_draft", "db_models", "tasks", "acceptance_criteria", "gap_analysis",
            ):
                if k in llm_data and llm_data[k]:
                    data[k] = llm_data[k]
        except LLMUnavailable:
            data = fallback

    # ensure tasks are dicts with required keys
    norm_tasks: List[Dict[str, Any]] = []
    for t in data.get("tasks", []):
        if isinstance(t, dict):
            norm_tasks.append({
                "title": str(t.get("title", "未命名任务")),
                "scope": str(t.get("scope", "")),
                "acceptance": str(t.get("acceptance", "")),
            })
        else:
            norm_tasks.append({"title": str(t), "scope": "", "acceptance": ""})
    data["tasks"] = norm_tasks

    feature_list_out = [str(x) for x in data.get("feature_list", []) if x]
    acceptance_criteria_out = [str(x) for x in data.get("acceptance_criteria", []) if x]
    gap_analysis_out = [str(x) for x in data.get("gap_analysis", []) if x]

    # ---------- extended fields for the frontend ----------
    defaults = _apply_defaults(parsed, idea)

    # gap_analysis_existing / gap_analysis_missing
    gap_existing: List[str] = []
    gap_missing: List[str] = []
    if decision.path == DecisionPath.fork_and_customize and selected_project:
        if selected_project.tech_stack:
            gap_existing.append(f"已有：技术栈 {', '.join(selected_project.tech_stack)}")
        if selected_project.has_dockerfile:
            gap_existing.append("已有：Dockerfile 容器化能力")
        if selected_project.has_compose:
            gap_existing.append("已有：docker-compose 编排")
        if not gap_existing:
            gap_existing.append(f"已有：基础项目 {selected_project.name}")

        existing_blob = " ".join(
            [
                selected_project.name or "",
                selected_project.description or "",
                selected_project.readme_summary or "",
                " ".join(selected_project.topics or []),
                " ".join(selected_project.tech_stack or []),
            ]
        ).lower()
        for feat in parsed.core_features:
            if feat and feat.lower() not in existing_blob:
                gap_missing.append(f"缺失：{feat}")
        if not selected_project.has_dockerfile:
            gap_missing.append("缺失：Dockerfile 容器化")
        if not gap_missing:
            gap_missing.append("缺失：暂无明显缺口，待人工确认")

    # modules_to_modify / modules_to_add by task title
    modules_to_modify: List[str] = []
    modules_to_add: List[str] = []
    for t in norm_tasks:
        title = t.get("title", "")
        if "修改" in title or "改造" in title or "调整" in title:
            modules_to_modify.append(title)
        elif "新增" in title or "添加" in title or "实现" in title:
            modules_to_add.append(title)
    if not modules_to_modify:
        modules_to_modify = ["待补充"]
    if not modules_to_add:
        modules_to_add = ["待补充"]

    # risks
    risks: List[str] = []
    if score and score.risks:
        risks.extend([str(r) for r in score.risks])
    risks.append("License 评估只是风险提示，不构成法律意见。")

    # iteration_plan: tasks split into mvp/p1/p2 by title
    titles = [t.get("title", "") for t in norm_tasks]
    iteration_plan: Dict[str, List[str]] = {
        "mvp": titles[:5],
        "p1": titles[5:8],
        "p2": titles[8:],
    }

    # defaults_applied (Chinese descriptions)
    defaults_applied = [
        f"默认登录方式：{defaults['auth']}",
        f"默认数据库：{defaults['database']}",
        f"默认部署方式：{defaults['deployment']}",
        f"默认 AI 模型策略：{defaults['ai_model']}",
        f"默认文件存储：{defaults['file_upload']}",
    ]

    return RefinedRequirement(
        id=_new_id("refined"),
        decision_id=decision.id,
        idea_id=idea.id,
        prd_markdown=str(data.get("prd_markdown", fallback["prd_markdown"])),
        feature_list=feature_list_out,
        user_flows=[str(x) for x in data.get("user_flows", []) if x],
        pages=[str(x) for x in data.get("pages", []) if x],
        api_draft=[x for x in data.get("api_draft", []) if isinstance(x, dict)],
        db_models=[x for x in data.get("db_models", []) if isinstance(x, dict)],
        tasks=norm_tasks,
        acceptance_criteria=acceptance_criteria_out,
        acceptance=list(acceptance_criteria_out),
        gap_analysis=gap_analysis_out,
        gap_analysis_existing=gap_existing,
        gap_analysis_missing=gap_missing,
        modules_to_modify=modules_to_modify,
        modules_to_add=modules_to_add,
        risks=risks,
        iteration_plan=iteration_plan,
        defaults_applied=defaults_applied,
    )


def export_markdown(refined: RefinedRequirement) -> str:
    parts: List[str] = [refined.prd_markdown.strip(), ""]
    if refined.feature_list:
        parts += ["## 功能清单", ""] + [f"- {f}" for f in refined.feature_list] + [""]
    if refined.user_flows:
        parts += ["## 用户流程", ""] + [f"- {f}" for f in refined.user_flows] + [""]
    if refined.pages:
        parts += ["## 页面清单", ""] + [f"- {p}" for p in refined.pages] + [""]
    if refined.api_draft:
        parts += ["## API 草案", ""]
        for api in refined.api_draft:
            parts.append(
                f"- `{api.get('method','GET')} {api.get('path','/')}` — {api.get('desc','')}"
            )
        parts.append("")
    if refined.db_models:
        parts += ["## 数据库模型", ""]
        for m in refined.db_models:
            fields = ", ".join(m.get("fields", []))
            parts.append(f"- **{m.get('name','')}**: {fields}")
        parts.append("")
    if refined.tasks:
        parts += ["## 任务拆分", ""]
        for i, t in enumerate(refined.tasks, 1):
            parts += [
                f"### {i}. {t.get('title','')}",
                "",
                f"**Scope**: {t.get('scope','')}",
                "",
                f"**Acceptance**: {t.get('acceptance','')}",
                "",
            ]
    if refined.acceptance_criteria:
        parts += ["## 验收标准", ""] + [f"- {a}" for a in refined.acceptance_criteria] + [""]
    if refined.gap_analysis:
        parts += ["## Gap Analysis", ""] + [f"- {g}" for g in refined.gap_analysis] + [""]
    return "\n".join(parts).rstrip() + "\n"
