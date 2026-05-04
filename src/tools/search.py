from langchain_community.utilities import DuckDuckGoSearchAPIWrapper
from langchain_core.tools import BaseTool, tool


def create_search_tool() -> BaseTool:
    wrapper = DuckDuckGoSearchAPIWrapper(backend="duckduckgo")

    @tool
    def web_search(query: str) -> str:
        """Search the web for current information, trends, statistics, and facts.
        Use this to research topics, find competitor content, verify claims,
        and gather supporting data."""
        try:
            return wrapper.run(query)
        except Exception as e:
            return f"Search unavailable ({type(e).__name__}). Proceed without search results."

    return web_search
