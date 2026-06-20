from __future__ import annotations

from langchain_core.tools import tool

from harness.tools.registry import registry


@tool
def python_repl(code: str) -> str:
    """Execute Python code in a persistent REPL session and return stdout output.

    Args:
        code: Python code to execute.
    """
    raise NotImplementedError("python_repl is not implemented yet")


@tool
def nodejs_repl(code: str) -> str:
    """Execute JavaScript/Node.js code and return stdout output.

    Requires node on PATH.

    Args:
        code: JavaScript code to execute.
    """
    raise NotImplementedError("nodejs_repl is not implemented yet")


registry.register(python_repl, "repl")
registry.register(nodejs_repl, "repl")
