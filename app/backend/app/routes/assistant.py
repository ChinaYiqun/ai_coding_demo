"""AI assistant endpoints: idea polishing and generation."""
from __future__ import annotations

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel

from ..services.llm_provider import LLMProvider, LLMUnavailable

router = APIRouter()


class PolishRequest(BaseModel):
    text: str = ""


class PolishResponse(BaseModel):
    text: str
    action: str  # "generated" or "polished"


POLISH_SYSTEM = (
    "你是一位产品经理助手，帮助用户描述他们想做的产品想法。"
    "输出必须用简体中文，且只输出最终的产品描述，不要有任何解释、引言或额外文字。"
)


GENERATE_PROMPT = """\
请生成一个有趣的、原创的、具体的产品想法描述。要求：
1. 50-150 字
2. 描述清楚：做什么产品、目标用户是谁、核心功能有哪些
3. 避免太常见的方向（不要做"AI 笔记"、"AI 翻译"这种烂大街的）
4. 最好结合 AI 能力和某个具体场景

直接输出描述，不要标题，不要"想法："开头。
"""


POLISH_PROMPT_TEMPLATE = """\
用户输入了一个产品想法，但描述比较简短或不够具体。请帮他扩展和润色，使其更清晰、可执行。

原始描述：
{text}

要求：
1. 保持用户的核心想法不变
2. 补充：目标用户、核心功能 3-5 个、技术亮点、可能的差异化
3. 100-200 字
4. 用简体中文，第一人称（"我想做..."）

直接输出润色后的描述，不要解释，不要标题。
"""


@router.post("/api/assistant/polish-idea", response_model=PolishResponse)
async def polish_idea(req: PolishRequest):
    """Polish a short idea or generate a new one if empty."""
    text = req.text.strip()
    is_generate = len(text) < 5

    llm = LLMProvider()
    try:
        if is_generate:
            user_prompt = GENERATE_PROMPT
            action = "generated"
        else:
            user_prompt = POLISH_PROMPT_TEMPLATE.format(text=text)
            action = "polished"

        try:
            result = await llm.complete(
                system=POLISH_SYSTEM,
                user=user_prompt,
                temperature=0.8 if is_generate else 0.5,
            )
        except LLMUnavailable as e:
            raise HTTPException(503, f"LLM 不可用：{e}")

        # Clean common LLM artifacts
        result = result.strip()
        if result.startswith("```"):
            lines = result.split("\n")
            if len(lines) > 2:
                result = "\n".join(lines[1:-1])
        result = result.strip().strip('"').strip("'").strip("「").strip("」")

        return PolishResponse(text=result, action=action)
    finally:
        await llm.aclose()
