from datetime import datetime, timedelta, timezone

import pytest

from app.models import CandidateProject, ParsedRequirement
from app.services.llm_provider import LLMProvider
from app.services.project_scoring import score_projects


def _parsed():
    return ParsedRequirement(
        id="req_1",
        idea_id="idea_1",
        product_type=["AI 工具"],
        search_keywords=["meeting transcription", "speech to text", "summary", "whisper"],
        core_features=["upload audio", "transcribe", "summarize"],
        possible_stack=["Next.js", "PostgreSQL"],
    )


def _candidate(**overrides):
    base = dict(
        id="proj_1",
        idea_id="idea_1",
        name="acme/meeting-notes",
        url="https://github.com/acme/meeting-notes",
        description="Open source meeting transcription with summary",
        stars=1500,
        forks=120,
        last_updated_at=datetime.now(timezone.utc) - timedelta(days=20),
        primary_language="TypeScript",
        tech_stack=["Next.js", "PostgreSQL"],
        license="MIT",
        has_dockerfile=True,
        has_compose=True,
        readme_summary="An open source meeting transcription and summary tool using whisper.",
        readme_length=2500,
        topics=["nextjs", "whisper"],
    )
    base.update(overrides)
    return CandidateProject(**base)


@pytest.mark.asyncio
async def test_score_returns_all_dimensions_and_total_in_range():
    parsed = _parsed()
    cand = _candidate()
    llm = LLMProvider(api_key="")
    [score] = await score_projects(parsed, [cand], preferred_stack=["Next.js", "PostgreSQL"], llm=llm)
    # all 8 dimensions present and non-negative
    for k in ("feature_match", "activity", "community", "license_score",
              "docker_score", "docs_score", "stack_match", "complexity"):
        assert getattr(score, k) >= 0
    assert 0 <= score.total_score <= 100
    assert score.recommendation in {"推荐直接试用", "推荐二次开发", "可参考但不建议直接使用", "不建议使用"}
    # MIT + dockerfile -> top tier
    assert score.total_score >= 60


@pytest.mark.asyncio
async def test_gpl_project_gets_license_risk_tag():
    parsed = _parsed()
    cand = _candidate(license="GPL-3.0", has_dockerfile=False, has_compose=False)
    llm = LLMProvider(api_key="")
    [score] = await score_projects(parsed, [cand], preferred_stack=[], llm=llm)
    assert "License 风险" in score.tags
    assert any("不构成法律意见" in r or "License" in r for r in score.risks)


@pytest.mark.asyncio
async def test_inactive_project_low_activity_score():
    parsed = _parsed()
    cand = _candidate(last_updated_at=datetime.now(timezone.utc) - timedelta(days=800))
    llm = LLMProvider(api_key="")
    [score] = await score_projects(parsed, [cand], preferred_stack=[], llm=llm)
    assert score.activity == 0
