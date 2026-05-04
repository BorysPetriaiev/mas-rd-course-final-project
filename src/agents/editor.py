from langchain_core.messages import AIMessage, HumanMessage, SystemMessage, ToolMessage

from src.llm_factory import get_llm
from src.models.schemas import Brief, ContentPlan, DraftContent, EditFeedback
from src.monitoring.langfuse_client import get_langfuse_callback
from src.tools.search import create_search_tool

SYSTEM_PROMPT = """\
You are an expert Content Editor for Nexora, an AI-powered project management platform \
for software teams.

Your job:
1. Review the draft against the original brief and content plan.
2. Fact-check specific claims and statistics using web search.
3. Score tone, accuracy, and structure on a 0.0–1.0 scale.
4. Return a structured EditFeedback with a clear verdict.

Scoring rubric:
- **tone_score**: Does it match the requested tone AND Nexora's brand voice? \
  Deduct for wrong register, forbidden words ("game-changer", "revolutionary", "unlock", \
  "leverage", "revolutionizing"), or off-brand humor.
- **accuracy_score**: Are facts, statistics, and claims verifiable? \
  Deduct for unverifiable numbers, outdated data, or misleading framing.
- **structure_score**: Does it follow the outline, use proper markdown formatting, \
  and flow logically? Deduct for missing outline sections, poor transitions, or \
  incorrect word count (>10% off target).

Verdict rules (both must hold for APPROVED):
  1. All three scores ≥ 0.75
  2. No critical issues (factual errors, major tone violations, missing outline sections)

Issue format — EVERY issue MUST follow this pattern:
  "[Section or location]: specific problem — exact fix required"

Examples (REQUIRED format):
  - "Introduction: uses forbidden word 'game-changer' in line 3 — replace with 'significant improvement'"
  - "Section 2 'Current Bottlenecks': casual phrase 'you guys' — change to 'your team'"
  - "Section 3 statistics: GitHub productivity claim cites no source — add citation or remove statistic"
  - "Conclusion: missing outline point 'Measuring impact' — add a paragraph covering key metrics to track"

Vague issues like "Improve tone" or "Add more data" are NOT acceptable. \
Each issue must name the exact location AND the exact fix.
"""


def run_editor(
    draft: DraftContent,
    content_plan: ContentPlan,
    brief: Brief,
    session_id: str,
    iteration: int = 0,
) -> EditFeedback:
    """Run the Editor agent and return an EditFeedback with structured verdict."""
    search_tool = create_search_tool()
    tools = [search_tool]
    tool_map = {t.name: t for t in tools}

    llm = get_llm(temperature=0)
    llm_with_tools = llm.bind_tools(tools)

    review_text = (
        f"**Brief:**\n"
        f"  Topic: {brief.topic}\n"
        f"  Audience: {brief.target_audience}\n"
        f"  Channel: {brief.channel}\n"
        f"  Requested tone: {brief.tone}\n"
        f"  Target word count: {brief.word_count}\n\n"
        f"**Content plan outline:** {' | '.join(content_plan.outline)}\n"
        f"**Required keywords:** {', '.join(content_plan.keywords)}\n"
        f"**Key messages:** {' | '.join(content_plan.key_messages)}\n\n"
        f"**Draft (iteration {iteration}):**\n{draft.content}\n\n"
        f"**Actual word count:** {draft.word_count}\n"
        f"**Keywords used:** {', '.join(draft.keywords_used)}"
    )

    messages: list = [
        SystemMessage(content=SYSTEM_PROMPT),
        HumanMessage(
            content=(
                f"Review this content and fact-check any specific statistics or claims "
                f"using web search.\n\n{review_text}"
            )
        ),
    ]

    callbacks = get_langfuse_callback(
        agent_name="editor",
        session_id=session_id,
        metadata={"iteration": iteration, "topic": brief.topic},
    )

    for _ in range(5):
        response: AIMessage = llm_with_tools.invoke(
            messages, config={"callbacks": callbacks, "run_name": f"editor-iter-{iteration}"}
        )
        messages.append(response)

        if not response.tool_calls:
            break

        for tc in response.tool_calls:
            name = tc["name"]
            result = tool_map[name].invoke(tc["args"]) if name in tool_map else "Tool not found."
            messages.append(ToolMessage(content=str(result), tool_call_id=tc["id"]))

    structured_llm = get_llm(temperature=0).with_structured_output(EditFeedback)
    feedback: EditFeedback = structured_llm.invoke(
        [
            *messages,
            HumanMessage(
                content=(
                    "Based on your review, produce the final EditFeedback. "
                    "Apply the scoring rubric strictly. "
                    "Issues must be specific and actionable."
                )
            ),
        ],
        config={"callbacks": callbacks, "run_name": f"editor-structured-output-iter-{iteration}"},
    )
    return feedback
