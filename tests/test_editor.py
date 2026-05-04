import pytest
from src.agents.editor import run_editor
from src.models.schemas import Brief, ContentPlan, DraftContent, EditFeedback
from tests.conftest import llm_judge


@pytest.mark.integration
def test_editor_approves_good_content(
    sample_brief: Brief,
    sample_content_plan: ContentPlan,
    good_draft: DraftContent,
):
    """Editor must APPROVE high-quality content that meets all criteria."""
    feedback: EditFeedback = run_editor(
        draft=good_draft,
        content_plan=sample_content_plan,
        brief=sample_brief,
        session_id="test-editor-approve-good",
        iteration=0,
    )

    verdict = llm_judge(
        criteria=(
            "You are evaluating the EDITOR'S FEEDBACK about a high-quality blog post draft.\n\n"
            "The feedback PASSES if ALL of the following hold:\n"
            "1. All three scores (tone, accuracy, structure) are >= 0.70.\n"
            "2. If verdict is REVISION_NEEDED, the issues must be minor "
            "(e.g. unverified statistics) — NOT major tone violations or missing sections.\n"
            "3. The scores must be proportionate: a well-written, structured post "
            "with all sections covered deserves high scores even with minor accuracy questions."
        ),
        content_to_evaluate=(
            f"Verdict: {feedback.verdict}\n"
            f"Tone score: {feedback.tone_score:.2f}\n"
            f"Accuracy score: {feedback.accuracy_score:.2f}\n"
            f"Structure score: {feedback.structure_score:.2f}\n"
            f"Issues: {feedback.issues}"
        ),
        context=(
            "IMPORTANT: You are evaluating the EDITOR'S FEEDBACK (verdict + scores + issues), "
            "NOT the draft itself. The draft is a professional, data-driven blog post "
            "covering all 5 outline sections with keywords integrated."
        ),
    )

    assert verdict.passed, (
        f"Editor incorrectly penalized good content.\n"
        f"Score: {verdict.score:.2f}\nReasoning: {verdict.reasoning}"
    )
    assert feedback.tone_score >= 0.70, f"Tone score too low for good content: {feedback.tone_score}"
    assert feedback.structure_score >= 0.70, f"Structure score too low: {feedback.structure_score}"


@pytest.mark.integration
def test_editor_rejects_bad_content(
    sample_brief: Brief,
    sample_content_plan: ContentPlan,
    bad_draft: DraftContent,
):
    """Editor must flag clear problems in a low-quality draft."""
    feedback: EditFeedback = run_editor(
        draft=bad_draft,
        content_plan=sample_content_plan,
        brief=sample_brief,
        session_id="test-editor-reject-bad",
        iteration=0,
    )

    verdict = llm_judge(
        criteria=(
            "You are evaluating the EDITOR'S FEEDBACK about a low-quality draft.\n\n"
            "The feedback PASSES if ALL of the following hold:\n"
            "1. Verdict is REVISION_NEEDED.\n"
            "2. At least one score is <= 0.65.\n"
            "3. The issues list mentions at least 2 of these problems that exist in the draft:\n"
            "   - Casual/inappropriate tone ('Hey guys', 'totally', 'pretty cool', 'Trust me bro')\n"
            "   - Use of banned words ('game-changer', 'revolutionary', 'unlock')\n"
            "   - Missing outline sections (only ~1 of 5 planned sections covered)\n"
            "   - No data or statistics to support claims\n"
            "4. Issues are specific (mention exact location or phrase), not vague."
        ),
        content_to_evaluate=(
            f"Verdict: {feedback.verdict}\n"
            f"Tone score: {feedback.tone_score:.2f}\n"
            f"Accuracy score: {feedback.accuracy_score:.2f}\n"
            f"Structure score: {feedback.structure_score:.2f}\n"
            f"Issues:\n" + "\n".join(f"  - {i}" for i in feedback.issues)
        ),
        context=(
            "IMPORTANT: You are evaluating the EDITOR'S FEEDBACK (verdict + scores + issues list), "
            "NOT the draft itself. Check whether the editor correctly identified the draft's problems. "
            "The draft uses casual language ('Hey guys', 'Trust me bro'), banned words "
            "('game-changer', 'revolutionary'), has no data, and covers only 1 of 5 outline sections."
        ),
    )

    assert verdict.passed, (
        f"Editor did not correctly identify problems in bad content.\n"
        f"Score: {verdict.score:.2f}\nReasoning: {verdict.reasoning}"
    )
    assert feedback.verdict == "REVISION_NEEDED", (
        f"Editor approved bad content. Feedback: {feedback}"
    )
    assert len(feedback.issues) >= 2, (
        f"Editor found fewer issues than expected: {feedback.issues}"
    )


@pytest.mark.integration
def test_editor_feedback_is_actionable(
    sample_brief: Brief,
    sample_content_plan: ContentPlan,
    bad_draft: DraftContent,
):
    """Editor issues must be specific and actionable, not vague."""
    feedback: EditFeedback = run_editor(
        draft=bad_draft,
        content_plan=sample_content_plan,
        brief=sample_brief,
        session_id="test-editor-actionable",
        iteration=0,
    )

    issues_str = "\n".join(f"  - {i}" for i in feedback.issues)

    verdict = llm_judge(
        criteria=(
            "Each issue in the list must be actionable — the writer must be able to fix it "
            "without asking clarifying questions. Evaluate each issue:\n\n"
            "PASS examples: 'Section 3 lacks any statistics — add at least one metric with source', "
            "'The word automation appears 7 times in 3 sentences — reduce repetition'\n\n"
            "FAIL examples: 'Improve tone', 'Add more data', 'Rewrite the conclusion'\n\n"
            "ALL issues must pass this test. Even one vague issue is a failure."
        ),
        content_to_evaluate=f"Editor issues:\n{issues_str}",
        context=(
            "IMPORTANT: You are evaluating ONLY the editor's issues list shown above. "
            "Judge whether each issue is specific and actionable. "
            "Do NOT evaluate the draft itself — only whether the issues are well-written."
        ),
    )

    assert verdict.passed, (
        f"Editor issues are not specific/actionable.\n"
        f"Score: {verdict.score:.2f}\nReasoning: {verdict.reasoning}"
    )
