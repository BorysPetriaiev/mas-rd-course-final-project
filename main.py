import argparse
import uuid
from pathlib import Path

from dotenv import load_dotenv
from langgraph.types import Command

from src.graph.workflow import compile_graph
from src.models.schemas import Brief
from src.tools.file_system import save_content_to_file

load_dotenv()




def _divider(char: str = "─", width: int = 62) -> str:
    return char * width


def _print_content_plan(plan: dict) -> None:
    print(f"\n{_divider('═')}")
    print("  CONTENT PLAN — REVIEW REQUIRED")
    print(_divider("═"))
    print(f"  Tone:            {plan.get('tone', 'N/A')}")
    print(f"  Target audience: {plan.get('target_audience', 'N/A')}")
    print(f"\n  Outline:")
    for i, item in enumerate(plan.get("outline", []), 1):
        print(f"    {i}. {item}")
    print(f"\n  Keywords:        {', '.join(plan.get('keywords', []))}")
    print(f"\n  Key messages:")
    for msg in plan.get("key_messages", []):
        print(f"    • {msg}")
    print(_divider())


def _print_feedback(feedback) -> None:
    print(f"\n  Editor scores:")
    print(f"    Tone       {feedback.tone_score:.2f} / 1.00")
    print(f"    Accuracy   {feedback.accuracy_score:.2f} / 1.00")
    print(f"    Structure  {feedback.structure_score:.2f} / 1.00")
    if feedback.issues:
        print(f"\n  Issues addressed:")
        for issue in feedback.issues:
            print(f"    - {issue}")




def _run_until_interrupt_or_done(graph, state_or_command, config: dict):
    """Stream graph updates until it pauses at an interrupt or finishes."""
    node_labels = {
        "strategist": "[Strategist] Researching topic and creating content plan...",
        "hitl_gate":  "[HITL Gate]  Preparing plan for your review...",
        "writer":     "[Writer]     Writing draft content...",
        "editor":     "[Editor]     Reviewing draft...",
    }
    for update in graph.stream(state_or_command, config, stream_mode="updates"):
        for node_name in update:
            if node_name in node_labels:
                print(f"  ✓ {node_labels[node_name]}")
    return graph.get_state(config)


def _get_interrupts(graph_state) -> list:
    if not graph_state.tasks:
        return []
    return [i for task in graph_state.tasks for i in task.interrupts]




def _brief_from_args(args) -> Brief:
    return Brief(
        topic=args.topic,
        target_audience=args.audience,
        channel=args.channel,
        tone=args.tone,
        word_count=args.words,
    )


def _brief_interactive() -> Brief:
    print(f"\n{_divider('═')}")
    print("  CONTENT CREATION PIPELINE — Nexora")
    print(_divider("═"))
    print("  Fill in the content brief:\n")

    topic = input("  Topic:           ").strip()
    audience = input("  Target audience: ").strip()
    channel = input("  Channel (blog / linkedin / twitter / email): ").strip()
    tone = input("  Tone (professional / casual / educational): ").strip()
    while True:
        try:
            words = int(input("  Word count (100–5000): ").strip())
            if 100 <= words <= 5000:
                break
            print("  Please enter a number between 100 and 5000.")
        except ValueError:
            print("  Please enter a valid number.")

    return Brief(
        topic=topic,
        target_audience=audience,
        channel=channel,
        tone=tone,
        word_count=words,
    )



def main(args=None) -> None:
    parser = argparse.ArgumentParser(description="Content Creation Pipeline")
    parser.add_argument("--topic",    help="Content topic")
    parser.add_argument("--audience", help="Target audience")
    parser.add_argument("--channel",  default="blog", help="Publication channel")
    parser.add_argument("--tone",     default="professional", help="Content tone")
    parser.add_argument("--words",    type=int, default=800, help="Target word count")
    parsed = parser.parse_args(args)

    brief = _brief_from_args(parsed) if parsed.topic else _brief_interactive()

    session_id = str(uuid.uuid4())
    print(f"\n  Session ID: {session_id}\n")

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

    graph_state = _run_until_interrupt_or_done(graph, initial_state, config)

    while _get_interrupts(graph_state):
        interrupt_data = _get_interrupts(graph_state)[0].value
        _print_content_plan(interrupt_data.get("content_plan", {}))

        print("\n  Approve this plan?")
        choice = input("  Enter 'y' to approve or 'n' to request changes: ").strip().lower()
        approved = choice == "y"

        feedback = ""
        if not approved:
            feedback = input("  Describe the changes you want: ").strip()
            print(f"\n  {_divider()}")
            print("  [Strategist] Revising plan based on your feedback...")

        graph_state = _run_until_interrupt_or_done(
            graph,
            Command(resume={"approved": approved, "feedback": feedback}),
            config,
        )

    final_values = graph_state.values
    final_content = final_values.get("final_content")
    edit_feedback = final_values.get("edit_feedback")

    if not final_content:
        print("\n  [Error] Pipeline finished without producing final content.")
        return

    print(f"\n{_divider('═')}")
    verdict = edit_feedback.verdict if edit_feedback else "APPROVED"
    print(f"  CONTENT {verdict}  (iteration {final_values.get('iteration', 0)})")
    print(_divider("═"))

    if edit_feedback:
        _print_feedback(edit_feedback)

    print(f"\n{_divider()}")
    print(final_content)
    print(_divider())

    # Save to file
    filename = brief.topic.lower().replace(" ", "_")[:60]
    filepath = save_content_to_file(final_content, filename)
    print(f"\n  Saved to: {filepath}")
    print(f"  Session:  {session_id}\n")


if __name__ == "__main__":
    main()
