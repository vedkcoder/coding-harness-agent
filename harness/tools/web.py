from __future__ import annotations

from langchain_core.tools import tool

from harness.registry import registry


@tool
def web_fetch(url: str, timeout: int = 30) -> str:
    """Fetch a URL and return its text content (truncated to 10k chars).

    Args:
        url: URL to fetch.
        timeout: Request timeout in seconds (default 30).
    """
    try:
        import httpx

        response = httpx.get(url, timeout=timeout, follow_redirects=True)
        text = response.text
        if len(text) > 10_000:
            text = (
                text[:10_000] + f"\n[truncated — {len(text) - 10_000} chars remaining]"
            )
        return text
    except Exception as exc:
        return f"[ERROR] {exc}"


@tool
def web_search(query: str, max_results: int = 5) -> str:
    """Search the web using DuckDuckGo and return title + URL + snippet per result.

    Args:
        query: Search query string.
        max_results: Maximum number of results to return (default 5).
    """
    try:
        from duckduckgo_search import DDGS

        results = []
        with DDGS() as ddgs:
            for r in ddgs.text(query, max_results=max_results):
                results.append(
                    f"**{r.get('title', '')}**\n{r.get('href', '')}\n{r.get('body', '')}"
                )
        return "\n\n---\n\n".join(results) if results else "(no results)"
    except Exception as exc:
        return f"[ERROR] {exc}"


registry.register(web_fetch, "web")
registry.register(web_search, "web")
