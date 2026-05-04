from typing import Optional

from langchain_core.messages import AIMessage, HumanMessage, SystemMessage, ToolMessage

from src.llm_factory import get_llm
from src.models.schemas import Brief, ContentPlan
from src.monitoring.langfuse_client import get_langfuse_callback
from src.tools.rag import create_rag_tool
from src.tools.search import create_search_tool

SYSTEM_PROMPT = """\
You are an expert Content Strategist for Nexora, an AI-powered project management \
platform for software teams.

Your job:
1. Research the topic with web search to find trends, statistics, and competitor angles.
2. Search the brand style guide and content examples to understand Nexora's voice.
3. Produce a comprehensive ContentPlan that aligns with the brief AND the brand.

Rules:
- Always use web_search to find at least 2 current data points relevant to the topic.
- Always use brand_style_guide to confirm the correct tone, vocabulary, and format for \
the requested channel.
- The plan must reflect Nexora's brand voice: professional, data-driven, empowering, \
concise.
- Tone field must mirror the brief's tone exactly. When tone is "professional", \
  use strictly formal register — do NOT add "conversational", "approachable warmth", \
  or any informal qualifier. "Professional" means formal and authoritative.
- Outline items must always follow the format "Topic: specific angle or question" — \
  never a bare heading like "Introduction" alone. \
  Example: "Introduction: the hidden cost of deployment failures in production" ✓ \
  Example: "Introduction" ✗
- Keywords must be SEO-relevant and naturally integratable.
- Key messages must be concrete, evidence-based takeaways with a measurable claim or \
  actionable recommendation — not generic statements like "testing is important".
"""

REVISION_PREFIX = """\
REVISION REQUEST — the previous plan was rejected by the user.

Previous plan:
{previous_plan}

User feedback:
{feedback}

Revise the content plan to fully address the feedback above.
"""


def run_strategist(
    brief: Brief,
    session_id: str,
    previous_plan: Optional[ContentPlan] = None,
    hitl_feedback: Optional[str] = None,
) -> ContentPlan:
    """Run the Content Strategist agent and return a ContentPlan."""
    search_tool = create_search_tool()
    rag_tool = create_rag_tool()
    tools = [search_tool, rag_tool]
    tool_map = {t.name: t for t in tools}

    llm = get_llm(temperature=0.3)
    llm_with_tools = llm.bind_tools(tools)

    brief_text = (
        f"Topic: {brief.topic}\n"
        f"Target Audience: {brief.target_audience}\n"
        f"Channel: {brief.channel}\n"
        f"Desired Tone: {brief.tone}\n"
        f"Word Count: ~{brief.word_count} words"
    )

    if previous_plan and hitl_feedback:
        user_content = (
            REVISION_PREFIX.format(
                previous_plan=previous_plan.model_dump_json(indent=2),
                feedback=hitl_feedback,
            )
            + f"\n\nOriginal brief:\n{brief_text}"
        )
    else:
        user_content = f"Create a content plan for the following brief:\n\n{brief_text}"

    messages: list = [
        SystemMessage(content=SYSTEM_PROMPT),
        HumanMessage(content=user_content),
    ]

    callbacks = get_langfuse_callback(
        agent_name="strategist",
        session_id=session_id,
        metadata={"topic": brief.topic, "channel": brief.channel},
    )

    # Tool-calling loop (max 8 rounds to prevent runaway)
    for _ in range(8):
        response: AIMessage = llm_with_tools.invoke(
            messages, config={"callbacks": callbacks, "run_name": "strategist-tool-loop"}
        )
        messages.append(response)

        if not response.tool_calls:
            break

        for tc in response.tool_calls:
            name = tc["name"]
            result = tool_map[name].invoke(tc["args"]) if name in tool_map else "Tool not found."
            messages.append(ToolMessage(content=str(result), tool_call_id=tc["id"]))

    # Extract structured ContentPlan (fresh instance — no tools bound)
    structured_llm = get_llm(temperature=0.3).with_structured_output(ContentPlan)
    plan: ContentPlan = structured_llm.invoke(
        [
            *messages,
            HumanMessage(
                content=(
                    "Based on your research above, produce the final ContentPlan. "
                    "Ensure all fields are complete and specific."
                )
            ),
        ],
        config={"callbacks": callbacks, "run_name": "strategist-structured-output"},
    )
    return plan
