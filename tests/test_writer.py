import pytest
from src.agents.writer import run_writer
from src.models.schemas import Brief, ContentPlan, DraftContent, EditFeedback
from tests.conftest import llm_judge


@pytest.mark.integration
def test_writer_covers_all_outline_points(sample_brief: Brief, sample_content_plan: ContentPlan):
    """Writer must cover every outline section in the draft."""
    draft: DraftContent = run_writer(
        content_plan=sample_content_plan,
        brief=sample_brief,
        session_id="test-writer-outline-coverage",
        iteration=0,
    )

    outline_items_str = "\n".join(f"  {i+1}. {p}" for i, p in enumerate(sample_content_plan.outline))

    verdict = llm_judge(
        criteria=(
            "The draft must cover ALL of the following outline sections:\n"
            f"{outline_items_str}\n\n"
            "For each section: the draft must contain content that directly addresses the topic "
            "of that section — not just mention it in passing. "
            "Missing even one section is a failure."
        ),
        content_to_evaluate=draft.content,
        context=f"Target word count: {sample_brief.word_count}. Actual: {draft.word_count}.",
    )

    assert verdict.passed, (
        f"Draft did not cover all outline sections.\n"
        f"Score: {verdict.score:.2f}\nReasoning: {verdict.reasoning}"
    )


@pytest.mark.integration
def test_writer_uses_required_keywords(sample_brief: Brief, sample_content_plan: ContentPlan):
    """Writer must naturally integrate the required keywords."""
    draft: DraftContent = run_writer(
        content_plan=sample_content_plan,
        brief=sample_brief,
        session_id="test-writer-keywords",
        iteration=0,
    )

    keywords_str = ", ".join(sample_content_plan.keywords)

    verdict = llm_judge(
        criteria=(
            f"The draft must naturally integrate at least 4 of these 5 keywords: {keywords_str}.\n"
            "Keywords must appear in context, not just in a list. "
            "Keyword stuffing (unnatural repetition) counts as a failure."
        ),
        content_to_evaluate=draft.content,
    )

    assert verdict.passed, (
        f"Draft did not integrate required keywords properly.\n"
        f"Score: {verdict.score:.2f}\nReasoning: {verdict.reasoning}"
    )


@pytest.mark.integration
def test_writer_respects_brand_tone(sample_brief: Brief, sample_content_plan: ContentPlan):
    """Writer must avoid banned words and match Nexora's professional brand voice."""
    draft: DraftContent = run_writer(
        content_plan=sample_content_plan,
        brief=sample_brief,
        session_id="test-writer-brand-tone",
        iteration=0,
    )

    verdict = llm_judge(
        criteria=(
            "1. The content must NOT contain these banned words/phrases: "
            "'game-changer', 'revolutionary', 'unlock', 'leverage', 'seamless', 'robust', "
            "'synergy', 'in today\\'s fast-paced world'.\n"
            "2. The tone must be professional and data-driven — not casual or hype-driven.\n"
            "3. The content must use second-person address ('your team', 'you can') at least once.\n"
            "4. At least one section must include a specific number, statistic, or data point."
        ),
        content_to_evaluate=draft.content,
        context="Brand voice: professional, data-driven, empowering. Channel: blog.",
    )

    assert verdict.passed, (
        f"Draft violated brand voice guidelines.\n"
        f"Score: {verdict.score:.2f}\nReasoning: {verdict.reasoning}"
    )


@pytest.mark.integration
def test_writer_revision_addresses_feedback(
    sample_brief: Brief,
    sample_content_plan: ContentPlan,
    good_draft: DraftContent,
):
    """On revision, Writer must fix the specific issues raised by Editor feedback."""
    feedback = EditFeedback(
        verdict="REVISION_NEEDED",
        issues=[
            "Section 3 lacks any specific data or statistics — add at least one metric with source.",
            "The conclusion is only one sentence; expand it to summarize all key messages.",
            "The word 'automation' appears 7 times in section 2 — reduce repetition.",
        ],
        tone_score=0.82,
        accuracy_score=0.65,
        structure_score=0.70,
    )

    revised: DraftContent = run_writer(
        content_plan=sample_content_plan,
        brief=sample_brief,
        session_id="test-writer-revision",
        iteration=1,
        previous_draft=good_draft,
        edit_feedback=feedback,
    )

    issues_str = "\n".join(f"  - {issue}" for issue in feedback.issues)

    verdict = llm_judge(
        criteria=(
            "The revised draft must address ALL of the following editor issues:\n"
            f"{issues_str}\n\n"
            "For each issue: confirm the revision contains concrete evidence of fixing it. "
            "Partial fixes are failures."
        ),
        content_to_evaluate=revised.content,
        context="This is a revision of a previous draft based on specific editor feedback.",
    )

    assert verdict.passed, (
        f"Revision did not address editor feedback.\n"
        f"Score: {verdict.score:.2f}\nReasoning: {verdict.reasoning}"
    )
