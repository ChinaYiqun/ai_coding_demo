"""Idea parser: LLM with rule-based fallback for offline / no-key mode."""
from __future__ import annotations

import logging
from typing import Any, Dict, List

from ..models import Idea, ParsedRequirement
from ..prompts import IDEA_PARSE_SYSTEM, IDEA_PARSE_USER_TEMPLATE
from ..repository import _new_id
from .llm_provider import LLMProvider, LLMUnavailable

logger = logging.getLogger(__name__)


# --------- Rule-based dictionary ---------
# Each entry: (regex-friendly trigger words list, payload dict)
_RULES: List[Dict[str, Any]] = [
    {
        "triggers": [
            "会议", "纪要", "录音", "转写",
            "meeting", "minutes", "transcript", "transcription",
        ],
        "product_type": ["AI 工具", "效率工具"],
        "target_users": ["职场人士", "团队管理者"],
        "core_objects": ["会议", "录音文件", "转写文本", "总结"],
        "core_features": ["上传录音", "自动转写", "总结重点", "导出 Markdown"],
        "ai_capabilities": ["语音识别", "文本摘要"],
        "possible_stack": ["Next.js", "FastAPI", "PostgreSQL", "Whisper"],
        "search_keywords": [
            "AI meeting notes",
            "meeting transcription open source",
            "speech to text summary",
            "whisper meeting summary",
        ],
    },
    {
        "triggers": ["简历", "招聘", "岗位", "JD", "resume", "cv ", "job description"],
        "product_type": ["AI 工具", "求职工具"],
        "target_users": ["求职者", "HR"],
        "core_objects": ["简历", "岗位 JD", "用户账号", "导出文件"],
        "core_features": ["上传简历", "解析 JD", "生成建议", "导出 PDF"],
        "ai_capabilities": ["文本理解", "改写", "评分", "结构化建议"],
        "possible_stack": ["Next.js", "Python", "PDF parser", "LLM API", "PostgreSQL"],
        "search_keywords": [
            "AI resume builder",
            "resume optimizer open source",
            "JD resume matching",
            "resume parser",
        ],
    },
    {
        "triggers": ["chatbot", "聊天机器人", "客服", "rag", "知识库", "knowledge base"],
        "product_type": ["AI 工具", "知识管理"],
        "target_users": ["产品团队", "客服", "知识工作者"],
        "core_objects": ["对话", "知识文档", "向量索引"],
        "core_features": ["文档上传", "向量检索", "对话问答", "引用展示"],
        "ai_capabilities": ["RAG", "向量检索", "对话生成"],
        "possible_stack": ["Next.js", "FastAPI", "PostgreSQL", "pgvector", "LangChain"],
        "search_keywords": [
            "RAG chatbot open source",
            "knowledge base chatbot",
            "document chatbot",
            "LLM RAG application",
        ],
    },
    {
        "triggers": ["图片", "图像", "image", "stable diffusion", "绘图", "生成图"],
        "product_type": ["AI 工具", "图像生成"],
        "target_users": ["设计师", "内容创作者"],
        "core_objects": ["提示词", "生成图片", "用户作品"],
        "core_features": ["输入提示词", "生成图片", "保存历史", "二次编辑"],
        "ai_capabilities": ["文生图", "图像理解"],
        "possible_stack": ["Next.js", "FastAPI", "PostgreSQL", "Stable Diffusion"],
        "search_keywords": [
            "stable diffusion web UI",
            "AI image generation app",
            "text to image open source",
            "image generation api",
        ],
    },
    {
        "triggers": ["翻译", "translate", "translator"],
        "product_type": ["AI 工具", "翻译"],
        "target_users": ["语言学习者", "跨境团队"],
        "core_objects": ["原文", "译文", "术语库"],
        "core_features": ["文本翻译", "文档翻译", "术语管理", "历史记录"],
        "ai_capabilities": ["机器翻译", "术语对齐"],
        "possible_stack": ["Next.js", "FastAPI", "PostgreSQL"],
        "search_keywords": [
            "AI translator open source",
            "document translation",
            "LLM translation app",
            "translate web app",
        ],
    },
    {
        "triggers": ["写作", "blog", "文章", "writing", "content"],
        "product_type": ["AI 工具", "内容创作"],
        "target_users": ["内容创作者", "运营"],
        "core_objects": ["文章", "草稿", "提示词模板"],
        "core_features": ["主题输入", "AI 生成", "改写润色", "导出 Markdown"],
        "ai_capabilities": ["文本生成", "改写", "结构化"],
        "possible_stack": ["Next.js", "FastAPI", "PostgreSQL"],
        "search_keywords": [
            "AI writing assistant",
            "blog generator open source",
            "content generation app",
            "AI copywriting",
        ],
    },
]


_DEFAULT_RULE: Dict[str, Any] = {
    "product_type": ["AI 工具", "Web 应用"],
    "target_users": ["普通用户"],
    "core_objects": ["用户", "项目数据", "AI 任务"],
    "core_features": ["用户输入需求", "AI 处理结果", "结果展示与导出"],
    "ai_capabilities": ["文本理解", "结构化输出"],
    "possible_stack": ["Next.js", "FastAPI", "PostgreSQL"],
    "search_keywords": [
        "AI web app open source",
        "LLM application boilerplate",
        "open source AI tool",
        "AI saas template",
    ],
}


def _match_rule(idea_text: str) -> Dict[str, Any]:
    text = idea_text.lower()
    for rule in _RULES:
        for trig in rule["triggers"]:
            if trig.lower() in text:
                return rule
    return _DEFAULT_RULE


def rule_based_parse(idea: Idea) -> Dict[str, Any]:
    rule = _match_rule(idea.idea_text)

    possible_stack = list(rule["possible_stack"])
    for s in idea.preferred_stack:
        if s and s not in possible_stack:
            possible_stack.append(s)

    assumptions = []
    if not idea.preferred_stack:
        assumptions.append("默认技术栈基于产品类型推断")
    if idea.need_docker:
        assumptions.append("默认使用 Docker Compose 部署")
    if idea.prefer_open_source:
        assumptions.append("默认优先开源项目")
    assumptions.append("默认 PostgreSQL 作为关系型存储")

    return {
        "product_type": list(rule["product_type"]),
        "target_users": list(rule["target_users"]),
        "core_objects": list(rule["core_objects"]),
        "core_features": list(rule["core_features"]),
        "ai_capabilities": list(rule["ai_capabilities"]),
        "possible_stack": possible_stack,
        "search_keywords": list(rule["search_keywords"]),
        "assumptions": assumptions,
    }


def _ensure_min_lengths(data: Dict[str, Any], idea: Idea) -> Dict[str, Any]:
    """Guarantee MVP acceptance: search_keywords >= 4, core_features >= 3."""
    fallback = rule_based_parse(idea)

    for key in (
        "product_type",
        "target_users",
        "core_objects",
        "core_features",
        "ai_capabilities",
        "possible_stack",
        "search_keywords",
        "assumptions",
    ):
        v = data.get(key)
        if not isinstance(v, list):
            data[key] = []
        else:
            data[key] = [str(x).strip() for x in v if str(x).strip()]

    if len(data["search_keywords"]) < 4:
        for kw in fallback["search_keywords"]:
            if kw not in data["search_keywords"]:
                data["search_keywords"].append(kw)
            if len(data["search_keywords"]) >= 4:
                break

    if len(data["core_features"]) < 3:
        for f in fallback["core_features"]:
            if f not in data["core_features"]:
                data["core_features"].append(f)
            if len(data["core_features"]) >= 3:
                break

    if not data["assumptions"]:
        data["assumptions"] = list(fallback["assumptions"])

    return data


async def parse_idea(idea: Idea, llm: LLMProvider) -> ParsedRequirement:
    """Parse an idea, with LLM if available, else rules."""
    if not idea.idea_text or not idea.idea_text.strip():
        raise ValueError("idea_text must not be empty")

    data: Dict[str, Any]
    if llm.enabled:
        try:
            user = IDEA_PARSE_USER_TEMPLATE.format(
                idea_text=idea.idea_text,
                preferred_stack=", ".join(idea.preferred_stack) or "(none)",
                prefer_open_source=str(idea.prefer_open_source).lower(),
                need_docker=str(idea.need_docker).lower(),
            )
            data = await llm.chat_json(IDEA_PARSE_SYSTEM, user)
        except LLMUnavailable:
            data = rule_based_parse(idea)
    else:
        data = rule_based_parse(idea)

    data = _ensure_min_lengths(data, idea)

    return ParsedRequirement(
        id=_new_id("req"),
        idea_id=idea.id,
        **{k: data[k] for k in (
            "product_type", "target_users", "core_objects", "core_features",
            "ai_capabilities", "possible_stack", "search_keywords", "assumptions",
        )},
    )
