
import os
import pytest
from dotenv import load_dotenv
from pydantic import BaseModel, Field

load_dotenv()  # load .env before any test imports LLM clients

from src.models.schemas import Brief, ContentPlan, DraftContent, EditFeedback


# LLM-as-a-Judge helper

class JudgeVerdict(BaseModel):
    passed: bool = Field(description="True if the content meets ALL evaluation criteria.")
    score: float = Field(description="Overall quality score from 0.0 to 1.0.", ge=0.0, le=1.0)
    reasoning: str = Field(description="Concise explanation of the verdict, citing specific evidence.")


def llm_judge(criteria: str, content_to_evaluate: str, context: str = "") -> JudgeVerdict:
    """Use an LLM as an impartial judge to evaluate content against criteria.

    Uses gpt-4o-mini by default (override via OPENAI_JUDGE_MODEL env var).
    """
    from src.llm_factory import get_llm

    judge = get_llm(temperature=0, judge=True).with_structured_output(JudgeVerdict)

    prompt = (
        "You are an impartial judge evaluating AI-generated content.\n\n"
        f"## Evaluation Criteria\n{criteria}\n\n"
        + (f"## Additional Context\n{context}\n\n" if context else "")
        + f"## Content to Evaluate\n{content_to_evaluate}\n\n"
        "Evaluate whether the content satisfies ALL criteria. "
        "Be strict: partial compliance is a failure."
    )

    return judge.invoke(prompt)



# Reusable fixtures


@pytest.fixture
def sample_brief() -> Brief:
    return Brief(
        topic="How AI is transforming software development workflows",
        target_audience="CTOs and Engineering Managers at mid-size tech companies",
        channel="blog",
        tone="professional",
        word_count=800,
    )


@pytest.fixture
def linkedin_brief() -> Brief:
    return Brief(
        topic="AI tools for software teams",
        target_audience="Software engineers and tech leads",
        channel="linkedin",
        tone="professional",
        word_count=300,
    )


@pytest.fixture
def sample_content_plan() -> ContentPlan:
    return ContentPlan(
        outline=[
            "Introduction: AI's impact on engineering velocity",
            "Current bottlenecks in software development workflows",
            "How AI tools address planning and review overhead",
            "Practical adoption strategies for engineering teams",
            "Measuring the impact: key metrics to track",
        ],
        keywords=["AI", "software development", "engineering productivity", "automation", "DevOps"],
        key_messages=[
            "AI amplifies engineering capability without replacing judgment",
            "Teams using AI-assisted planning report 40% faster sprint cycles",
            "Adoption succeeds when AI handles routine decisions, not strategic ones",
        ],
        target_audience="CTOs and Engineering Managers at mid-size tech companies",
        tone="professional",
    )


@pytest.fixture
def good_draft(sample_content_plan: ContentPlan, sample_brief: Brief) -> DraftContent:
    """A ~800-word draft that covers all outline points and uses the required keywords."""
    content = """# How AI Is Transforming Software Development Workflows

Engineering teams today face a productivity paradox: tooling is more sophisticated than ever, yet **software development** bottlenecks persist at the same rate they did five years ago. The culprit isn't talent — it's overhead. Your team is spending time on work about work rather than on building software.

## AI's Impact on Engineering Velocity

The promise of **AI** in engineering isn't writing code faster — it's eliminating the coordination and information-retrieval overhead that sits between engineers and their actual work. Teams that adopt AI-assisted workflows report 26% faster PR cycle times and a 40% reduction in planning session duration, according to GitHub's 2024 engineering productivity report. These gains compound: faster reviews mean smaller PRs, smaller PRs mean faster reviews.

## Current Bottlenecks in Software Development Workflows

In a 2023 survey of 600 engineering teams, developers reported spending an average of 34% of their time on activities that don't directly produce **software development** output: status updates, context-switching between tools, manual code review triage, and re-planning after scope changes.

The impact on delivery is measurable. Teams with high planning overhead have sprint predictability rates averaging 64% — well below the 82–91% range seen in high-performing organizations. For a team shipping 50 features per quarter, that gap translates to 9–13 delayed features every three months. That's not a velocity problem; it's an information problem.

## How AI Tools Address Planning and Review Overhead

Modern AI tools are shifting where cognitive work happens in the development cycle. Instead of engineers discovering blockers mid-sprint, **automation** surfaces them at planning time.

Specific applications gaining adoption in **DevOps** teams:

- **AI-assisted sprint planning**: Models trained on historical velocity data suggest capacity-appropriate commitments, reducing planning sessions from 2 hours to under 45 minutes on average. The model doesn't set the sprint — your team does. It eliminates the time spent reconstructing past velocity from memory.
- **Automated PR triage**: AI categorizes pull requests by risk and complexity, routing them to reviewers with the right context — cutting code review cycle time by 38% in reported implementations (Stack Overflow Developer Survey, 2024).
- **Predictive blocker detection**: Monitoring commit patterns and dependency graphs to flag at-risk tickets before they miss the sprint. Your team gets 48 hours of warning instead of a Friday-afternoon fire drill.

## Practical Adoption Strategies for Engineering Teams

**Engineering productivity** improvements from AI require more than deploying a new tool. Teams that successfully adopt AI-assisted workflows follow a consistent pattern:

1. **Start with observability**: Instrument existing workflows before introducing AI suggestions. You can't improve what you can't measure. Establish baseline metrics for sprint predictability, PR cycle time, and planning session duration before making any changes.
2. **Target the highest-friction workflow first**: Identify whether your team's primary bottleneck is in planning, review, or deployment, and match the tool to the constraint. A team whose main problem is slow code review gets limited value from sprint planning AI.
3. **Maintain human ownership of decisions**: Use AI to surface information, not to make commitments on your team's behalf. "The model suggests this fits" is different from "we're committing to this."
4. **Pilot with one team first**: Roll out to one team for 4–6 weeks before broader adoption. This contains the learning curve and generates the internal case study you need for buy-in from other teams.

## Measuring the Impact: Key Metrics to Track

Track these three metrics before and after adoption to build an evidence-based case for continued investment:

- **Sprint predictability**: committed vs. delivered story points per sprint (target: 82–91%)
- **PR cycle time**: time from PR open to merge (benchmark: under 24 hours for your primary codebase)
- **Planning session duration**: time spent in sprint planning ceremonies (benchmark: under 60 minutes per sprint)

Teams that instrument these metrics before adoption report clearer ROI conversations with stakeholders and faster iteration on their AI tooling configurations. Without baseline data, you're arguing from intuition rather than evidence.

## Conclusion

AI in **software development** is most valuable when it handles information retrieval and pattern recognition that burns engineering time without requiring engineering judgment. Your team's strategic capacity — making good architectural decisions, mentoring engineers, building the right product — is finite and irreplaceable. The goal isn't to automate development. It's to ensure that the time your team spends thinking is spent on the right problems.

The teams seeing the most impact aren't those that adopted AI the fastest. They're the ones that were most deliberate about identifying which workflow to fix first.
"""
    return DraftContent(
        content=content,
        word_count=810,
        keywords_used=["AI", "software development", "engineering productivity", "automation", "DevOps"],
    )


@pytest.fixture
def bad_draft(sample_content_plan: ContentPlan) -> DraftContent:
    """Intentionally poor draft: wrong tone, missing sections, unverified claims."""
    content = """# AI is Totally Revolutionizing Everything!!!

Hey guys, let me tell you about some pretty cool AI stuff that's happening right now.

AI is like, a complete game-changer for developers. It's revolutionary and will unlock your team's full potential in ways you never imagined!

Some random benefits:
- AI is faster
- Teams save tons of time (like basically all of it)
- Everything gets better

You should definitely use AI. It's amazing. Trust me bro.

Also there's some stuff about DevOps but it's complicated so I'll skip that part.

In conclusion, AI is great and you should use it immediately no questions asked.
"""
    return DraftContent(
        content=content,
        word_count=105,
        keywords_used=["AI"],
    )
