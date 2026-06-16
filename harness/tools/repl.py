from __future__ import annotations

import io
import os
import subprocess
import sys

from langchain_core.tools import tool

from harness.registry import registry

_python_namespace: dict = {}


@tool
def python_repl(code: str) -> str:
    """Execute Python code in a persistent REPL session and return stdout output.

    Args:
        code: Python code to execute.
    """
    if os.getenv("HARNESS_SANDBOX") == "1":
        from harness.sandbox import get_sandbox
        return get_sandbox().exec(f"python3 -c {code!r}")

    buf = io.StringIO()
    old_stdout = sys.stdout
    sys.stdout = buf
    try:
        exec(code, _python_namespace)  # noqa: S102
        return buf.getvalue() or "(no output)"
    except Exception as exc:
        return f"[ERROR] {type(exc).__name__}: {exc}"
    finally:
        sys.stdout = old_stdout


@tool
def nodejs_repl(code: str) -> str:
    """Execute JavaScript/Node.js code and return stdout output.

    Requires node on PATH.

    Args:
        code: JavaScript code to execute.
    """
    if os.getenv("HARNESS_SANDBOX") == "1":
        from harness.sandbox import get_sandbox
        return get_sandbox().exec(f"node -e {code!r}")

    try:
        result = subprocess.run(
            ["node", "-e", code],
            capture_output=True, text=True, timeout=30
        )
        out = result.stdout + (result.stderr or "")
        if result.returncode != 0:
            out += f"\n[exit code: {result.returncode}]"
        return out or "(no output)"
    except FileNotFoundError:
        return "[ERROR] node not found on PATH"
    except Exception as exc:
        return f"[ERROR] {exc}"


registry.register(python_repl, "repl")
registry.register(nodejs_repl, "repl")
