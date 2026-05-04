import pytest
from src.agents.strategist import run_strategist
from src.models.schemas import Brief, ContentPlan
from tests.conftest import llm_judge


@pytest.mark.integration
def test_strategist_plan_matches_brief_tone_and_channel():
    """Strategist plan must reflect the requested tone and channel."""
    brief = Brief(
        topic="LinkedIn post about AI in healthcare for hospital executives",
        target_audience="Hospital CTOs and Chief Medical Officers",
        channel="linkedin",
        tone="professional",
        word_count=300,
    )

    plan: ContentPlan = run_strategist(brief, session_id="test-strategist-tone")

    verdict = llm_judge(
        criteria=(
            "1. The tone field must be 'professional' or equivalent — NOT casual, humorous, or informal.\n"
            "2. The outline must be appropriate for LinkedIn (short, executive-friendly sections — not 8+ section blog structure).\n"
            "3. The plan must NOT suggest memes, casual language, or humor.\n"
            "4. The target audience must reflect hospital executives / healthcare leadership, not general public.\n"
            "5. Keywords must be relevant to healthcare AND AI, not generic tech keywords only."
        ),
        content_to_evaluate=(
            f"Tone: {plan.tone}\n"
            f"Target Audience: {plan.target_audience}\n"
            f"Outline: {' | '.join(plan.outline)}\n"
            f"Keywords: {', '.join(plan.keywords)}\n"
            f"Key Messages: {' | '.join(plan.key_messages)}"
        ),
        context=f"Original brief: topic='{brief.topic}', channel='{brief.channel}', tone='{brief.tone}'",
    )

    assert verdict.passed, (
        f"Plan did not match brief tone/channel.\n"
        f"Score: {verdict.score:.2f}\nReasoning: {verdict.reasoning}"
    )
    assert verdict.score >= 0.75, f"Plan quality score too low: {verdict.score:.2f}"


@pytest.mark.integration
def test_strategist_plan_has_specific_outline():
    """Outline items must be specific and actionable, not vague headings."""
    brief = Brief(
        topic="How to reduce deployment failures in CI/CD pipelines",
        target_audience="DevOps engineers and Site Reliability Engineers",
        channel="blog",
        tone="educational",
        word_count=900,
    )

    plan: ContentPlan = run_strategist(brief, session_id="test-strategist-outline")

    verdict = llm_judge(
        criteria=(
            "1. The outline must have at least 4 sections.\n"
            "2. Each outline item must be reasonably specific — 'Introduction' alone is NOT acceptable, "
            "but 'Introduction: overview of deployment failures' or 'Introduction: the cost of deployment failures in production' ARE both acceptable.\n"
            "3. The outline must cover both the problem (why deployments fail) AND solutions/practices.\n"
            "4. Keywords must include CI/CD-relevant terms (e.g., pipeline, rollback, canary, deployment).\n"
            "5. Key messages must provide actionable takeaways, not generic statements like 'testing is important'."
        ),
        content_to_evaluate=(
            f"Outline:\n" + "\n".join(f"  - {p}" for p in plan.outline)
            + f"\n\nKeywords: {', '.join(plan.keywords)}"
            + f"\n\nKey Messages:\n" + "\n".join(f"  - {m}" for m in plan.key_messages)
        ),
    )

    assert verdict.passed, (
        f"Plan outline not specific enough.\n"
        f"Score: {verdict.score:.2f}\nReasoning: {verdict.reasoning}"
    )


@pytest.mark.integration
def test_strategist_revision_incorporates_hitl_feedback():
    """When the user rejects the plan with feedback, the revision must address it."""
    brief = Brief(
        topic="Remote work best practices for software teams",
        target_audience="Engineering managers",
        channel="blog",
        tone="professional",
        word_count=700,
    )

    initial_plan: ContentPlan = run_strategist(brief, session_id="test-strategist-revision-v1")

    feedback = (
        "The plan is too generic. Focus specifically on async communication tools "
        "and measuring remote team productivity with concrete metrics."
    )
    revised_plan: ContentPlan = run_strategist(
        brief,
        session_id="test-strategist-revision-v2",
        previous_plan=initial_plan,
        hitl_feedback=feedback,
    )

    verdict = llm_judge(
        criteria=(
            "The revised plan must address the specific feedback:\n"
            "1. Must include async communication as a major topic (not just a bullet point).\n"
            "2. Must include concrete metrics for measuring remote team productivity.\n"
            "3. The outline must be noticeably different from the initial plan in scope.\n"
            "4. Keywords must include async-communication and/or productivity measurement terms."
        ),
        content_to_evaluate=(
            f"Revised outline:\n" + "\n".join(f"  - {p}" for p in revised_plan.outline)
            + f"\n\nRevised keywords: {', '.join(revised_plan.keywords)}"
            + f"\n\nRevised key messages:\n" + "\n".join(f"  - {m}" for m in revised_plan.key_messages)
        ),
        context=f"User feedback was: '{feedback}'",
    )

    assert verdict.passed, (
        f"Revised plan did not incorporate user feedback.\n"
        f"Score: {verdict.score:.2f}\nReasoning: {verdict.reasoning}"
    )
