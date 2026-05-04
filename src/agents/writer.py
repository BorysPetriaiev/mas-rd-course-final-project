from typing import Optional

from langchain_core.messages import AIMessage, HumanMessage, SystemMessage, ToolMessage

from src.llm_factory import get_llm
from src.models.schemas import Brief, ContentPlan, DraftContent, EditFeedback
from src.monitoring.langfuse_client import get_langfuse_callback
from src.tools.search import create_search_tool

SYSTEM_PROMPT = """\
You are an expert Content Writer for Nexora, an AI-powered project management platform \
for software teams.

Your job:
1. Write high-quality content that follows the provided content plan exactly.
2. Search for concrete facts, statistics, and real-world examples to strengthen the text.
3. Follow Nexora's brand voice: professional, data-driven, empowering, and approachable.
4. Cover every point in the outline — missing a section is not acceptable.
5. Hit the target word count within ±10%.

Writing rules:
- Use markdown formatting (## headers, bullet lists, **bold** for emphasis).
- Include at least 2 data points or statistics backed by search results.
- Use each keyword at least once, naturally integrated.
- Never use buzzwords or clichés: "game-changer", "revolutionary", "revolutionizing", "unlock", \
  "leverage", "transforming", "in today's fast-paced world", "in the ever-evolving landscape", \
  "it's no secret that".
- Write in second person throughout: use "your team", "you", "your" consistently in every section.
- Word count is critical: you MUST hit at least 90% of the target word count. After drafting, \
  check the count — if short, expand each section with more detail, examples, or data before finalizing.

For revisions, go through each editor issue ONE BY ONE before writing:
- Word repetition issues: scan the previous draft, count occurrences, use synonyms to reduce them.
- Length/expansion issues: write a full paragraph, not a sentence.
- Missing data issues: add a specific number or cited source.
Do not submit the revision until every issue has a concrete, visible fix.
"""


def run_writer(
    content_plan: ContentPlan,
    brief: Brief,
    session_id: str,
    iteration: int = 0,
    previous_draft: Optional[DraftContent] = None,
    edit_feedback: Optional[EditFeedback] = None,
) -> DraftContent:
    """Run the Writer agent and return a DraftContent."""
    search_tool = create_search_tool()
    tools = [search_tool]
    tool_map = {t.name: t for t in tools}

    llm = get_llm(temperature=0.5)
    llm_with_tools = llm.bind_tools(tools)

    plan_text = (
        "**Outline:**\n"
        + "\n".join(f"  {i+1}. {p}" for i, p in enumerate(content_plan.outline))
        + f"\n\n**Keywords to include:** {', '.join(content_plan.keywords)}"
        + "\n\n**Key messages:**\n"
        + "\n".join(f"  • {m}" for m in content_plan.key_messages)
        + f"\n\n**Target audience:** {content_plan.target_audience}"
        + f"\n**Tone:** {content_plan.tone}"
        + f"\n**Target word count:** ~{brief.word_count} words"
        + f"\n**Channel:** {brief.channel}"
    )

    if previous_draft and edit_feedback and iteration > 0:
        user_content = (
            f"REVISION — iteration {iteration}\n\n"
            f"**Editor issues to fix:**\n"
            + "\n".join(f"  - {issue}" for issue in edit_feedback.issues)
            + f"\n\n**Scores:** tone={edit_feedback.tone_score:.2f}, "
            f"accuracy={edit_feedback.accuracy_score:.2f}, "
            f"structure={edit_feedback.structure_score:.2f}\n\n"
            f"**Previous draft:**\n{previous_draft.content}\n\n"
            f"**Content plan (for reference):**\n{plan_text}"
        )
    else:
        user_content = (
            f"Write content for the following plan:\n\n{plan_text}"
            f"\n\n**Topic:** {brief.topic}"
        )

    messages: list = [
        SystemMessage(content=SYSTEM_PROMPT),
        HumanMessage(content=user_content),
    ]

    callbacks = get_langfuse_callback(
        agent_name="writer",
        session_id=session_id,
        metadata={"iteration": iteration, "topic": brief.topic},
    )

    for _ in range(5):
        response: AIMessage = llm_with_tools.invoke(
            messages, config={"callbacks": callbacks, "run_name": f"writer-iter-{iteration}"}
        )
        messages.append(response)

        if not response.tool_calls:
            break

        for tc in response.tool_calls:
            name = tc["name"]
            result = tool_map[name].invoke(tc["args"]) if name in tool_map else "Tool not found."
            messages.append(ToolMessage(content=str(result), tool_call_id=tc["id"]))

    structured_llm = get_llm(temperature=0.5).with_structured_output(DraftContent)
    draft: DraftContent = structured_llm.invoke(
        [
            *messages,
            HumanMessage(
                content=(
                    "Produce the final DraftContent. Count words carefully. "
                    "List every keyword you actually used in keywords_used."
                )
            ),
        ],
        config={"callbacks": callbacks, "run_name": f"writer-structured-output-iter-{iteration}"},
    )
    return draft
