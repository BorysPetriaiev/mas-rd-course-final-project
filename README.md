# Content Creation Pipeline

Multi-agent system that plans, writes, and edits blog posts and social media content for the fictional brand **Nexora** — an AI-powered project management platform for software teams.

Built with **LangGraph**, **LangChain OpenAI**, **FAISS RAG**, and **Langfuse** monitoring.

---

## Architecture

The pipeline combines two Anthropic patterns:
- **Prompt Chaining** — Strategist → HITL gate → Writer (linear pipeline with human approval)
- **Evaluator-Optimizer** — Writer ↔ Editor (generation + quality loop, up to 5 revisions)

```
┌─────────────────────────────────────────────────────────────────────┐
│                        USER PROVIDES BRIEF                          │
│           topic · target_audience · channel · tone · word_count     │
└─────────────────────────────┬───────────────────────────────────────┘
                              │
                              ▼
                   ┌──────────────────┐
                   │   STRATEGIST     │  Tools: DuckDuckGo Search
                   │                  │         Brand Style Guide RAG
                   │  Brief → Research│
                   │  → ContentPlan   │
                   └────────┬─────────┘
                            │  ContentPlan
                            ▼
                   ┌──────────────────┐
              ┌───►│   HITL GATE      │◄── interrupt() pauses graph
              │    │                  │
              │    │  Shows plan to   │
              │    │  user for review │
              │    └────────┬─────────┘
              │             │
              │    ┌────────┴─────────┐
              │    │  approved?       │
              │    └────────┬─────────┘
              │           n │ y
    feedback  │             │         ┌────────────────────────────┐
    + revision│     (loop)  │         │          WRITER            │
              └─────────────┘         │  Tools: DuckDuckGo Search  │
                                      │         File System        │◄──┐
                                      │                            │   │
                                      │  ContentPlan → DraftContent│   │ EditFeedback
                                      └────────────────┬───────────┘   │ (REVISION_NEEDED)
                                                       │               │ + iteration < 5
                                                       │ DraftContent  │
                                                       ▼               │
                                      ┌────────────────────────────┐   │
                                      │          EDITOR            │   │
                                      │  Tools: DuckDuckGo Search  │   │
                                      │  Output: EditFeedback      │   │
                                      │  (structured Pydantic)     │   │
                                      └────────────────┬───────────┘   │
                                                       │               │
                                             ┌─────────┴──────────┐   │
                                             │ verdict?           │   │
                                             └─────────┬──────────┘   │
                                           APPROVED    │  REVISION_NEEDED
                                                       │  ────────────────►┘
                                                       ▼
                                              ┌──────────────┐
                                              │  FINAL OUTPUT│
                                              │  saved to    │
                                              │  output/*.md │
                                              └──────────────┘
```

### Agents

| Agent | Role | Tools |
|-------|------|-------|
| **Content Strategist** | Researches topic, creates `ContentPlan` | DuckDuckGo Search, Brand RAG |
| **Writer** | Writes draft per plan, revises on feedback | DuckDuckGo Search, File System |
| **Editor** | Fact-checks, scores, returns `EditFeedback` | DuckDuckGo Search |

### Structured Output Contracts (Pydantic)

```python
class ContentPlan(BaseModel):
    outline: list[str]
    keywords: list[str]
    key_messages: list[str]
    target_audience: str
    tone: str

class DraftContent(BaseModel):
    content: str
    word_count: int
    keywords_used: list[str]

class EditFeedback(BaseModel):
    verdict: Literal["APPROVED", "REVISION_NEEDED"]
    issues: list[str]
    tone_score: float      # 0.0 – 1.0
    accuracy_score: float  # 0.0 – 1.0
    structure_score: float # 0.0 – 1.0
```

---

## Project Structure

```
.
├── main.py                          # CLI entry point
├── requirements.txt
├── .env.example
│
├── src/
│   ├── models/
│   │   └── schemas.py               # Pydantic contracts
│   ├── graph/
│   │   ├── state.py                 # LangGraph GraphState
│   │   └── workflow.py              # Graph nodes, edges, compile_graph()
│   ├── agents/
│   │   ├── strategist.py            # Content Strategist agent
│   │   ├── writer.py                # Writer agent
│   │   └── editor.py                # Editor agent
│   ├── tools/
│   │   ├── search.py                # DuckDuckGoSearchRun wrapper
│   │   ├── rag.py                   # FAISS vector store + retriever tool
│   │   └── file_system.py           # Save approved content to output/
│   └── monitoring/
│       └── langfuse_client.py       # LangfuseCallbackHandler factory
│
├── data/
│   ├── brand/
│   │   ├── style_guide.md           # Nexora tone, vocabulary, formatting rules
│   │   └── brand_description.md     # Brand mission, product, audience
│   └── examples/
│       ├── example_1.md             # Blog post — sprint predictability
│       ├── example_2.md             # LinkedIn — context switching costs
│       ├── example_3.md             # Blog post — blameless post-mortems
│       ├── example_4.md             # Blog post — technical debt communication
│       └── example_5.md             # LinkedIn — deployment frequency
│
├── output/                          # Final approved content saved here (.md)
│
├── tests/
│   ├── conftest.py                  # llm_judge() helper + shared fixtures
│   ├── test_strategist.py           # 3 LLM-as-a-Judge tests
│   ├── test_writer.py               # 4 LLM-as-a-Judge tests
│   ├── test_editor.py               # 3 LLM-as-a-Judge tests
│   └── test_e2e.py                  # 2 end-to-end pipeline tests
│
└── demo/                            # Video and screenshots of the project's demo version
```

---

## Setup & Installation

### 1. Clone and create environment

```bash
git clone <repo-url>
cd mas-rd-course-final-project

python3 -m venv .venv
source .venv/bin/activate      # Windows: .venv\Scripts\activate
```

### 2. Install dependencies

```bash
pip install -r requirements.txt
```

> **Note:** On first run, `sentence-transformers/all-MiniLM-L6-v2` (~90 MB) downloads automatically for RAG embeddings. No extra API key needed.

### 3. Configure environment

```bash
cp .env.example .env
```

Edit `.env`:

```env
# Required
OPENAI_API_KEY=sk-...
OPENAI_MODEL=gpt-4o          # default model for agents
OPENAI_JUDGE_MODEL=gpt-4o-mini   # default model for LLM-as-a-Judge tests


# Langfuse monitoring dashboard
LANGFUSE_PUBLIC_KEY=pk-lf-...
LANGFUSE_SECRET_KEY=sk-lf-...
LANGFUSE_HOST=https://cloud.langfuse.com
```

Get your OpenAI key at [platform.openai.com](https://platform.openai.com).
Get your Langfuse keys at [cloud.langfuse.com](https://cloud.langfuse.com)

---

## Running the Pipeline

### Interactive mode

```bash
python main.py
```

The CLI walks you through filling in the brief:

```
══════════════════════════════════════════════════════════════
  CONTENT CREATION PIPELINE — Nexora
══════════════════════════════════════════════════════════════
  Fill in the content brief:

  Topic:           How AI is changing code review
  Target audience: Senior engineers and tech leads
  Channel (blog / linkedin / twitter / email): blog
  Tone (professional / casual / educational): educational
  Word count (100–5000): 700
```

### Command-line arguments (non-interactive)

```bash
python main.py \
  --topic "Why engineering teams should automate sprint planning" \
  --audience "Engineering managers at SaaS companies" \
  --channel blog \
  --tone professional \
  --words 800
```

### Human-in-the-Loop gate

After the Strategist runs, the pipeline pauses and shows the content plan:

```
══════════════════════════════════════════════════════════════
  CONTENT PLAN — REVIEW REQUIRED
══════════════════════════════════════════════════════════════
  Tone:            professional
  Target audience: Engineering managers at SaaS companies

  Outline:
    1. Introduction: The planning overhead problem in engineering
    2. How manual sprint planning creates predictability gaps
    3. What AI-assisted planning actually does (and doesn't do)
    4. Practical adoption: where to start
    5. Measuring ROI: the three metrics that matter
──────────────────────────────────────────────────────────────

  Approve this plan?
  Enter 'y' to approve or 'n' to request changes: 
```

- **`y`** — Writer starts immediately
- **`n`** — prompts for feedback, Strategist revises and shows the updated plan again

### Output

Final approved content is saved to `output/<topic_slug>.md` and printed to stdout with Editor scores:

```
══════════════════════════════════════════════════════════════
  CONTENT APPROVED  (iteration 1)
══════════════════════════════════════════════════════════════
  Editor scores:
    Tone       0.88 / 1.00
    Accuracy   0.91 / 1.00
    Structure  0.85 / 1.00

──────────────────────────────────────────────────────────────
# Why Engineering Teams Should Automate Sprint Planning
...
```

---

## Usage Examples

### Example 1 — LinkedIn post

```bash
python main.py \
  --topic "The real cost of unplanned work in software sprints" \
  --audience "Engineering managers" \
  --channel linkedin \
  --tone professional \
  --words 300
```

### Example 2 — Educational blog post

```bash
python main.py \
  --topic "How to measure developer productivity without micromanaging" \
  --audience "CTOs and VPs of Engineering" \
  --channel blog \
  --tone educational \
  --words 1000
```

### Example 3 — Request a plan revision

Run in interactive mode, enter `n` when the plan appears, then describe what to change:

```
  Approve this plan? n
  Describe the changes you want: Focus more on async code review 
  tools specifically, and add a section on PR size best practices.
```

The Strategist incorporates the feedback and presents a revised plan.

---

## Running Tests

Tests use **LLM-as-a-Judge** — each test calls the real agent and then asks Claude (Haiku) to evaluate the output against specific criteria.

```bash
# Component tests (Strategist, Writer, Editor)
pytest tests/ -v -m "integration and not slow"

# End-to-end pipeline tests (runs full graph)
pytest tests/ -v -m "slow"

# All tests
pytest tests/ -v
```

### Test coverage

| File | Tests | What is validated |
|------|-------|-------------------|
| `test_strategist.py` | 3 | Plan matches brief tone/channel; outline specificity; revision incorporates feedback |
| `test_writer.py` | 4 | All outline sections covered; keywords integrated; brand voice; revision fixes editor issues |
| `test_editor.py` | 3 | Approves good content; rejects bad content; feedback is specific and actionable |
| `test_e2e.py` | 2 | Final content satisfies brief; pipeline terminates with valid scores |

---

## Monitoring with Langfuse

When `LANGFUSE_PUBLIC_KEY` and `LANGFUSE_SECRET_KEY` are set, every LLM call is automatically traced.

Each trace includes:
- **Input / output** for every agent (Strategist, Writer, Editor)
- **Latency** and **token counts** per call
- **Metadata**: `agent_name`, `iteration`, `session_id`, `topic`
- **Tags**: agent name + `"content-pipeline"`

All calls within one pipeline run share the same `session_id`, so you can filter the Langfuse dashboard by session to see the full trace from brief → plan → draft → approved content.

---

## RAG Data

The `data/` directory contains brand documents for the fictional **Nexora** brand:

| File | Contents |
|------|----------|
| `data/brand/style_guide.md` | Tone of voice, vocabulary rules, channel-specific formats, formatting guidelines |
| `data/brand/brand_description.md` | Mission, product, target customers, competitive advantages |
| `data/examples/example_1–5.md` | 5 example blog posts and LinkedIn posts in Nexora's voice |

The Strategist queries these documents via RAG before creating any content plan, ensuring the plan respects brand guidelines.

To use your own brand: replace the files in `data/` with your brand's style guide and examples. The RAG index rebuilds automatically on the next run.

---

## Requirements

See [REQUIREMENTS.md](REQUIREMENTS.md) for the original course specification.
