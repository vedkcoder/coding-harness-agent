from __future__ import annotations

from langchain_core.tools import tool

from harness.tools.registry import registry


@tool
def web_fetch(url: str, timeout: int = 30) -> str:
    """Fetch a URL and return its text content (truncated to 10k chars).

    Args:
        url: URL to fetch.
        timeout: Request timeout in seconds (default 30).
    """
    raise NotImplementedError("web_fetch is not implemented yet")


@tool
def web_search(query: str, max_results: int = 5) -> str:
    """Search the web using DuckDuckGo and return title + URL + snippet per result.

    Args:
        query: Search query string.
        max_results: Maximum number of results to return (default 5).
    """
    raise NotImplementedError("web_search is not implemented yet")


registry.register(web_fetch, "web")
registry.register(web_search, "web")
