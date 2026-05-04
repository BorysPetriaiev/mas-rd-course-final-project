from pathlib import Path

from langchain_core.tools import tool

OUTPUT_DIR = Path("output")


@tool
def save_content(content: str, filename: str) -> str:
    """Save final approved content to a markdown file in the output directory.

    Args:
        content: The markdown content to save.
        filename: Base filename without extension (spaces replaced with underscores).
    """
    OUTPUT_DIR.mkdir(exist_ok=True)
    safe_name = filename.replace(" ", "_").replace("/", "_")[:80]
    filepath = OUTPUT_DIR / f"{safe_name}.md"
    filepath.write_text(content, encoding="utf-8")
    return f"Content saved to {filepath}"


def save_content_to_file(content: str, filename: str) -> str:
    """Save content directly (not as a LangChain tool invocation)."""
    OUTPUT_DIR.mkdir(exist_ok=True)
    safe_name = filename.replace(" ", "_").replace("/", "_")[:80]
    filepath = OUTPUT_DIR / f"{safe_name}.md"
    filepath.write_text(content, encoding="utf-8")
    return str(filepath)
