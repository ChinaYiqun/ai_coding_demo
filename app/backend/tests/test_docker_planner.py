from app.models import CandidateProject, ParsedRequirement
from app.services.docker_planner import build_deployment_plan, detect_stack


def _parsed(stack):
    return ParsedRequirement(
        id="req",
        idea_id="idea",
        possible_stack=stack,
        search_keywords=["a", "b", "c", "d"],
        core_features=["x", "y", "z"],
    )


def test_detect_nextjs():
    parsed = _parsed(["Next.js", "PostgreSQL"])
    primary, full = detect_stack(parsed, None)
    assert primary == "nextjs"
    assert "Next.js" in full
    assert "PostgreSQL" in full


def test_detect_fastapi_default():
    parsed = _parsed(["Python", "PostgreSQL"])
    primary, full = detect_stack(parsed, None)
    assert primary == "fastapi"


def test_nextjs_template_render():
    parsed = _parsed(["Next.js", "PostgreSQL"])
    plan = build_deployment_plan("decision_1", parsed, None)
    assert "FROM node:" in plan.dockerfile
    assert "postgres" in plan.docker_compose
    # env_example must use placeholders, never real keys
    for line in plan.env_example.splitlines():
        assert "sk-" not in line  # no leaked OpenAI keys
        assert "ghp_" not in line  # no leaked github tokens
    assert "changeme-please" in plan.env_example
    assert "docker compose up" in plan.deploy_readme
    assert "License 评估" in plan.deploy_readme


def test_fastapi_template_render():
    parsed = _parsed(["FastAPI", "PostgreSQL", "Redis"])
    plan = build_deployment_plan("decision_2", parsed, None)
    assert "FROM python:" in plan.dockerfile
    assert "uvicorn" in plan.dockerfile
    assert "redis" in plan.docker_compose


def test_env_no_real_secrets():
    parsed = _parsed(["FastAPI", "PostgreSQL"])
    plan = build_deployment_plan("decision_3", parsed, None)
    bad_substrings = ["sk-proj-", "sk-ant-", "ghp_", "github_pat_"]
    for s in bad_substrings:
        assert s not in plan.env_example
        assert s not in plan.dockerfile
        assert s not in plan.docker_compose


def test_existing_dockerfile_note():
    parsed = _parsed(["FastAPI"])
    proj = CandidateProject(
        id="p", idea_id="idea", name="x/y", url="https://example",
        has_dockerfile=True, has_compose=True,
    )
    plan = build_deployment_plan("decision_4", parsed, proj)
    assert any("Dockerfile" in n for n in plan.notes)
