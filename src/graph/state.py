from typing import Optional
from typing_extensions import TypedDict

from src.models.schemas import Brief, ContentPlan, DraftContent, EditFeedback


class GraphState(TypedDict):
    # Input
    brief: Brief
    session_id: str

    # Strategist output
    content_plan: Optional[ContentPlan]

    # Human-in-the-Loop gate
    hitl_approved: bool
    hitl_feedback: Optional[str]

    # Writer output
    draft_content: Optional[DraftContent]

    # Editor output (Evaluator-Optimizer loop)
    edit_feedback: Optional[EditFeedback]
    iteration: int  # 0-indexed; max 5 revision cycles

    # Final approved content
    final_content: Optional[str]
