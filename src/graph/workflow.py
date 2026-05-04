from typing import Literal

from langgraph.checkpoint.memory import MemorySaver
from langgraph.checkpoint.serde.jsonplus import JsonPlusSerializer
from langgraph.graph import END, START, StateGraph
from langgraph.types import Command, interrupt

from src.agents.editor import run_editor
from src.agents.strategist import run_strategist
from src.agents.writer import run_writer
from src.graph.state import GraphState


# ---------------------------------------------------------------------------
# Node functions
# ---------------------------------------------------------------------------

def strategist_node(state: GraphState) -> dict:
    """Call Content Strategist. Handles initial plan AND plan revisions after HITL."""
    plan = run_strategist(
        brief=state["brief"],
        session_id=state["session_id"],
        previous_plan=state.get("content_plan"),
        hitl_feedback=state.get("hitl_feedback"),
    )
    # Clear HITL feedback after processing so it doesn't pollute the next cycle.
    return {"content_plan": plan, "hitl_feedback": None}


def hitl_gate_node(state: GraphState) -> dict:
    """Human-in-the-loop gate: pause and wait for the user to approve/reject the plan.

    Execution resumes when the caller invokes:
        graph.stream(Command(resume={"approved": bool, "feedback": str}), config)
    """
    user_response: dict = interrupt(
        {
            "type": "content_plan_review",
            "message": "Review the content plan and approve or request changes.",
            "content_plan": state["content_plan"].model_dump(),
        }
    )
    approved: bool = bool(user_response.get("approved", False))
    feedback: str = user_response.get("feedback", "")
    return {
        "hitl_approved": approved,
        "hitl_feedback": feedback if not approved else None,
    }


def _route_after_hitl(state: GraphState) -> Literal["writer", "strategist"]:
    return "writer" if state["hitl_approved"] else "strategist"


def writer_node(state: GraphState) -> dict:
    """Call Content Writer (initial draft or revision)."""
    draft = run_writer(
        content_plan=state["content_plan"],
        brief=state["brief"],
        session_id=state["session_id"],
        iteration=state.get("iteration", 0),
        previous_draft=state.get("draft_content"),
        edit_feedback=state.get("edit_feedback"),
    )
    return {"draft_content": draft}


def editor_node(state: GraphState) -> Command[Literal["writer", "__end__"]]:
    """Call Content Editor. Uses Command API to route back to Writer or finish."""
    feedback = run_editor(
        draft=state["draft_content"],
        content_plan=state["content_plan"],
        brief=state["brief"],
        session_id=state["session_id"],
        iteration=state.get("iteration", 0),
    )

    iteration = state.get("iteration", 0)

    if feedback.verdict == "REVISION_NEEDED" and iteration < 5:
        return Command(
            goto="writer",
            update={
                "edit_feedback": feedback,
                "iteration": iteration + 1,
            },
        )

    # APPROVED or max iterations reached — finish pipeline
    return Command(
        goto=END,
        update={
            "edit_feedback": feedback,
            "final_content": state["draft_content"].content,
        },
    )


# ---------------------------------------------------------------------------
# Graph builder
# ---------------------------------------------------------------------------

def build_graph() -> StateGraph:
    graph = StateGraph(GraphState)

    graph.add_node("strategist", strategist_node)
    graph.add_node("hitl_gate", hitl_gate_node)
    graph.add_node("writer", writer_node)
    graph.add_node("editor", editor_node)

    # Prompt Chaining: START → Strategist → HITL gate
    graph.add_edge(START, "strategist")
    graph.add_edge("strategist", "hitl_gate")

    # HITL gate: approved → Writer, rejected → Strategist (revision loop)
    graph.add_conditional_edges(
        "hitl_gate",
        _route_after_hitl,
        {"writer": "writer", "strategist": "strategist"},
    )

    # Writer always sends draft to Editor
    graph.add_edge("writer", "editor")

    # Editor uses Command API for dynamic routing → no explicit edges needed

    return graph


def compile_graph(checkpointer=None):
    """Compile the graph with an in-memory checkpointer (required for interrupt/resume)."""
    graph = build_graph()
    if checkpointer is None:
        serde = JsonPlusSerializer(
            allowed_msgpack_modules=[
                ("src.models.schemas", "Brief"),
                ("src.models.schemas", "ContentPlan"),
                ("src.models.schemas", "DraftContent"),
                ("src.models.schemas", "EditFeedback"),
            ]
        )
        checkpointer = MemorySaver(serde=serde)
    return graph.compile(checkpointer=checkpointer)
