from typing import Literal
from pydantic import BaseModel, Field


class Brief(BaseModel):
    topic: str = Field(description="Main topic or subject of the content")
    target_audience: str = Field(description="Target audience for the content")
    channel: str = Field(description="Publication channel: blog, linkedin, twitter, instagram, etc.")
    tone: str = Field(description="Desired tone: professional, casual, educational, inspirational, etc.")
    word_count: int = Field(description="Approximate word count for the final content", ge=100, le=5000)


class ContentPlan(BaseModel):
    outline: list[str] = Field(description="List of sections/points to cover in the content")
    keywords: list[str] = Field(description="SEO keywords and key terms to include")
    key_messages: list[str] = Field(description="Core messages and takeaways for the reader")
    target_audience: str = Field(description="Refined target audience description")
    tone: str = Field(description="Confirmed tone for the content")


class DraftContent(BaseModel):
    content: str = Field(description="The full written content in markdown format")
    word_count: int = Field(description="Actual word count of the content")
    keywords_used: list[str] = Field(description="List of keywords actually used in the content")


class EditFeedback(BaseModel):
    verdict: Literal["APPROVED", "REVISION_NEEDED"] = Field(
        description="Final verdict: APPROVED if content is ready, REVISION_NEEDED if changes required"
    )
    issues: list[str] = Field(
        description="List of specific, actionable issues found. Empty list if APPROVED."
    )
    tone_score: float = Field(
        description="Score for tone alignment with brief (0.0 to 1.0)",
        ge=0.0,
        le=1.0,
    )
    accuracy_score: float = Field(
        description="Score for factual accuracy and credibility (0.0 to 1.0)",
        ge=0.0,
        le=1.0,
    )
    structure_score: float = Field(
        description="Score for content structure, flow, and outline coverage (0.0 to 1.0)",
        ge=0.0,
        le=1.0,
    )
