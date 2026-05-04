"""
LLM factory — returns a ChatOpenAI model.

Model names can be overridden via env:
  OPENAI_MODEL       
  OPENAI_JUDGE_MODEL рн
"""

import os

from langchain_core.language_models import BaseChatModel


def get_llm(temperature: float = 0.3, judge: bool = False) -> BaseChatModel:
    """Return a configured ChatOpenAI model.

    Args:
        temperature: Sampling temperature.
        judge: If True, returns a cheaper model suitable for LLM-as-a-Judge tests.
    """
    from langchain_openai import ChatOpenAI

    model = (
        os.getenv("OPENAI_JUDGE_MODEL", "gpt-4o-mini")
        if judge
        else os.getenv("OPENAI_MODEL", "gpt-4o")
    )
    return ChatOpenAI(model=model, temperature=temperature)
