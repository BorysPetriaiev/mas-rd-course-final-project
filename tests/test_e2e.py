import uuid
import pytest
from langgraph.types import Command

from src.graph.workflow import compile_graph
from src.models.schemas import Brief, EditFeedback
from tests.conftest import llm_judge


def _run_pipeline_with_auto_approval(brief: Brief) -> dict:
    """Run the full graph, auto-approving the content plan at the HITL gate."""
    session_id = f"test-e2e-{uuid.uuid4().hex[:8]}"
    graph = compile_graph()
    config = {"configurable": {"thread_id": session_id}}

    initial_state = {
        "brief": brief,
        "session_id": session_id,
        "iteration": 0,
        "hitl_approved": False,
        "hitl_feedback": None,
        "content_plan": None,
        "draft_content": None,
        "edit_feedback": None,
        "final_content": None,
    }

    # Run until HITL interrupt
    for _ in graph.stream(initial_state, config, stream_mode="updates"):
        pass

    # Auto-approve the plan
    graph_state = graph.get_state(config)
    interrupts = [i for task in (graph_state.tasks or []) for i in task.interrupts]

    if interrupts:
        for _ in graph.stream(
            Command(resume={"approved": True, "feedback": ""}),
            config,
            stream_mode="updates",
        ):
            pass

    return graph.get_state(config).values


@pytest.mark.slow
@pytest.mark.integration
def test_e2e_final_content_matches_brief():
    """Full pipeline: final content must satisfy the original brief."""
    brief = Brief(
        topic="Why engineering teams should track deployment frequency",
        target_audience="Engineering managers at SaaS companies",
        channel="blog",
        tone="professional",
        word_count=600,
    )

    final_values = _run_pipeline_with_auto_approval(brief)

    final_content = final_values.get("final_content")
    assert final_content, "Pipeline produced no final content."

    verdict = llm_judge(
        criteria=(
            "The final content must satisfy the original brief on all dimensions:\n"
            "1. Topic: must specifically address deployment frequency for engineering teams "
            "(not just generic DevOps or software development).\n"
            "2. Audience: language and depth must be appropriate for engineering managers "
            "(not junior developers or non-technical readers).\n"
            "3. Channel: must be formatted as a blog post with markdown headers (## or ###).\n"
            "4. Tone: must be professional — no casual language, no exclamation marks in body text, "
            "no banned words.\n"
            "5. Length: word count should be 540–660 words (±10% of target 600).\n"
            "6. Quality: must include at least one concrete statistic or data point."
        ),
        content_to_evaluate=final_content,
        context=(
            f"Original brief: topic='{brief.topic}', audience='{brief.target_audience}', "
            f"channel='{brief.channel}', tone='{brief.tone}', word_count={brief.word_count}"
        ),
    )

    assert verdict.passed, (
        f"Final content did not satisfy the brief.\n"
        f"Score: {verdict.score:.2f}\nReasoning: {verdict.reasoning}"
    )
    assert verdict.score >= 0.75, f"Final content quality score too low: {verdict.score:.2f}"


@pytest.mark.slow
@pytest.mark.integration
def test_e2e_pipeline_terminates_with_approved_content():
    """Pipeline must terminate (not loop forever) and produce an approved verdict."""
    brief = Brief(
        topic="Code review best practices for distributed engineering teams",
        target_audience="Tech leads and senior engineers",
        channel="blog",
        tone="educational",
        word_count=700,
    )

    final_values = _run_pipeline_with_auto_approval(brief)

    assert final_values.get("final_content"), "Pipeline did not produce final_content."

    edit_feedback: EditFeedback = final_values.get("edit_feedback")
    assert edit_feedback is not None, "No edit_feedback in final state."

    iteration = final_values.get("iteration", 0)
    assert 0 <= iteration <= 5, f"Iteration out of bounds: {iteration}"


    assert edit_feedback.tone_score > 0, "tone_score is zero — editor may have failed."
    assert edit_feedback.accuracy_score > 0, "accuracy_score is zero — editor may have failed."
    assert edit_feedback.structure_score > 0, "structure_score is zero — editor may have failed."
