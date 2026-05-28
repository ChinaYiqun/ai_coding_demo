"""Prompt templates for LLM calls."""
from __future__ import annotations

IDEA_PARSE_SYSTEM = (
    "You are a senior product analyst. Given a user's product idea (Chinese or English), "
    "extract a structured product brief and English search keywords for finding similar "
    "open-source projects on GitHub. Output STRICT JSON only, no markdown fences, no commentary."
)

IDEA_PARSE_USER_TEMPLATE = """\
User idea (preserve original language for understanding, output in JSON below):
{idea_text}

User-preferred tech stack (may be empty): {preferred_stack}
Prefer open source: {prefer_open_source}
Need Docker deployment: {need_docker}

Return JSON with EXACT keys (all values must be arrays of strings, no nulls):
{{
  "product_type": ["..."],
  "target_users": ["..."],
  "core_objects": ["..."],
  "core_features": ["..."],
  "ai_capabilities": ["..."],
  "possible_stack": ["..."],
  "search_keywords": ["..."],
  "assumptions": ["..."]
}}

Rules:
- core_features: at least 3 items.
- search_keywords: at least 4 ENGLISH keywords or short phrases suitable for GitHub search.
- product_type / target_users may be in user's native language.
- assumptions: list any default values you assumed (e.g. "default to PostgreSQL").
"""


SCORING_REASONS_SYSTEM = (
    "You are an expert open-source evaluator. Given a candidate GitHub project and a user's "
    "structured requirement, output concise bullet reasons and risks. "
    "**All bullet text MUST be written in Simplified Chinese (中文)**, "
    "even though the input fields may be in English. Output STRICT JSON only, "
    "no markdown fences, no commentary."
)

SCORING_REASONS_USER_TEMPLATE = """\
Requirement keywords: {keywords}
Preferred stack: {preferred_stack}

Project:
- name: {name}
- description: {description}
- topics: {topics}
- license: {license}
- stars: {stars}
- has_dockerfile: {has_dockerfile}
- has_compose: {has_compose}
- last_updated_days_ago: {days_ago}

Return JSON with Chinese values:
{{
  "reasons": ["中文原因 1", "中文原因 2"],
  "risks": ["中文风险 1"]
}}
- 2-4 reasons, 1-3 risks. Short, factual, no marketing language.
- 用中文写每条原因和风险，每条不超过 30 字。
"""


PRD_SYSTEM = (
    "You are a senior product manager + tech lead. Given a structured product brief and a "
    "decision path (try_directly | fork_and_customize | build_from_scratch), produce a concise "
    "PRD-style markdown plus structured task breakdown. Output STRICT JSON only."
)

PRD_USER_TEMPLATE = """\
Idea text: {idea_text}
Decision path: {path}
Selected project (may be null): {selected_project}

Parsed requirement:
{parsed}

Defaults applied (already filled): {defaults}

Return JSON:
{{
  "prd_markdown": "<markdown for PRD: goals, users, MVP scope, non-goals>",
  "feature_list": ["..."],
  "user_flows": ["step-by-step ..."],
  "pages": ["..."],
  "api_draft": [{{"method":"POST","path":"/api/...","desc":"..."}}],
  "db_models": [{{"name":"User","fields":["id","email"]}}],
  "tasks": [{{"title":"...","scope":"...","acceptance":"..."}}],
  "acceptance_criteria": ["..."],
  "gap_analysis": ["only fill if path is fork_and_customize"]
}}
- 5-10 tasks total, each task with title/scope/acceptance.
- Use the user's preferred language for prose fields.
"""
