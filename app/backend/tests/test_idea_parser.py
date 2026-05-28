import pytest

from app.models import Idea
from app.services.idea_parser import parse_idea, rule_based_parse
from app.services.llm_provider import LLMProvider


@pytest.mark.asyncio
async def test_chinese_meeting_idea_rule_based():
    idea = Idea(
        id="idea_1",
        idea_text="我想做一个 AI 会议纪要工具，能自动转写并总结会议录音",
        preferred_stack=["Next.js", "PostgreSQL"],
    )
    llm = LLMProvider(api_key="")  # disabled -> rules
    parsed = await parse_idea(idea, llm)
    assert parsed.idea_id == "idea_1"
    assert len(parsed.search_keywords) >= 4
    assert len(parsed.core_features) >= 3
    assert any("meeting" in k.lower() or "transcrip" in k.lower() for k in parsed.search_keywords)
    # preferred_stack must show up in possible_stack
    assert "Next.js" in parsed.possible_stack


@pytest.mark.asyncio
async def test_resume_idea_rule_based():
    idea = Idea(
        id="idea_2",
        idea_text="一个能帮求职者根据 JD 优化简历的工具",
    )
    llm = LLMProvider(api_key="")
    parsed = await parse_idea(idea, llm)
    assert any("resume" in k.lower() for k in parsed.search_keywords)
    assert len(parsed.search_keywords) >= 4


@pytest.mark.asyncio
async def test_empty_idea_raises():
    idea = Idea(id="idea_3", idea_text="   ")
    llm = LLMProvider(api_key="")
    with pytest.raises(ValueError):
        await parse_idea(idea, llm)


def test_unknown_topic_falls_back_to_default():
    idea = Idea(id="x", idea_text="random unrelated description")
    data = rule_based_parse(idea)
    assert len(data["search_keywords"]) >= 4
    assert len(data["core_features"]) >= 3
