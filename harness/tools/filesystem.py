from __future__ import annotations

import os
import re
import subprocess
from pathlib import Path

from langchain_core.tools import tool

from harness.registry import registry
from harness.hooks.registry import hook_registry, HookAbort
from harness.guardrails.engine import guardrails
from harness.guardrails.base import GuardrailBlocked
from harness.context.masker import masker


def _HITL_ENABLED():
    return os.getenv("HARNESS_HITL") == "1"


def _SANDBOX_ENABLED():
    return os.getenv("HARNESS_SANDBOX") == "1"


def _run_tool(name: str, args: dict, fn):
    """Common execution pipeline: pre-hook → guardrail input → fn → mask → guardrail output → post-hook."""
    try:
        args = hook_registry.run_pre(name, args)
    except HookAbort as e:
        return f"[hook aborted] {e.reason}"
    try:
        guardrails.run_input(name, args)
    except GuardrailBlocked as e:
        return f"[guardrail blocked] {e.violation.message}"
    result = fn(args)
    result = masker.mask(name, result)
    result = guardrails.run_output(name, args, result)
    result = hook_registry.run_post(name, args, result)
    return result


@tool
def bash(command: str, timeout: int = 120) -> str:
    """Execute a shell command and return combined stdout+stderr output.

    Args:
        command: The shell command to run.
        timeout: Max seconds before killing the process (default 120).
    """

    def _exec(args):
        if _SANDBOX_ENABLED():
            from harness.sandbox import get_sandbox

            return get_sandbox().exec(args["command"], args.get("timeout", 120))
        try:
            result = subprocess.run(
                args["command"],
                shell=True,
                capture_output=True,
                text=True,
                timeout=args.get("timeout", 120),
            )
            out = result.stdout + (result.stderr or "")
            if result.returncode != 0:
                out += f"\n[exit code: {result.returncode}]"
            return out or "(no output)"
        except subprocess.TimeoutExpired:
            return f"[timeout after {args.get('timeout', 120)}s]"
        except Exception as exc:
            return f"[ERROR] {exc}"

    return _run_tool("bash", {"command": command, "timeout": timeout}, _exec)


@tool
def read_file(path: str, start_line: int = 1, end_line: int | None = None) -> str:
    """Read a file with line numbers. Supports partial reads via start_line/end_line.

    Args:
        path: File path to read.
        start_line: First line (1-indexed, inclusive).
        end_line: Last line (inclusive). None = EOF.
    """

    def _exec(args):
        try:
            lines = (
                Path(args["path"])
                .read_text(encoding="utf-8", errors="replace")
                .splitlines()
            )
            start = max(0, args["start_line"] - 1)
            end = (
                len(lines)
                if args["end_line"] is None
                else min(args["end_line"], len(lines))
            )
            sliced = lines[start:end]
            width = len(str(start + len(sliced)))
            return (
                "\n".join(
                    f"{(start + i + 1):>{width}}  {ln}" for i, ln in enumerate(sliced)
                )
                or "(empty)"
            )
        except FileNotFoundError:
            return f"[ERROR] File not found: {args['path']}"
        except Exception as exc:
            return f"[ERROR] {exc}"

    return _run_tool(
        "read_file",
        {"path": path, "start_line": start_line, "end_line": end_line},
        _exec,
    )


@tool
def write_file(path: str, content: str) -> str:
    """Write content to a file, creating parent directories as needed.

    Args:
        path: Destination file path.
        content: Complete content to write.
    """

    def _exec(args):
        if _HITL_ENABLED():
            from harness.hitl import hitl
            from harness.hitl.reviewer import HITLDecision

            result = hitl.review_creation(args["path"], args["content"])
            if result.decision == HITLDecision.REJECT:
                return f"[hitl] write rejected by user: {result.reason}"
            content_to_write = result.final_content
        else:
            content_to_write = args["content"]
        try:
            p = Path(args["path"])
            p.parent.mkdir(parents=True, exist_ok=True)
            p.write_text(content_to_write, encoding="utf-8")
            _invalidate_graph(args["path"])
            return f"wrote {len(content_to_write.encode())} bytes to {args['path']}"
        except Exception as exc:
            return f"[ERROR] {exc}"

    return _run_tool("write_file", {"path": path, "content": content}, _exec)


@tool
def edit_file(path: str, old_str: str, new_str: str) -> str:
    """Replace the first occurrence of old_str with new_str in a file.

    old_str must appear exactly once. Read the file first to confirm the exact text.

    Args:
        path: File to edit.
        old_str: Exact substring to find (must be unique).
        new_str: Replacement text.
    """

    def _exec(args):
        try:
            text = Path(args["path"]).read_text(encoding="utf-8")
        except FileNotFoundError:
            return f"[ERROR] File not found: {args['path']}"
        count = text.count(args["old_str"])
        if count == 0:
            return f"[ERROR] old_str not found in {args['path']}"
        if count > 1:
            return f"[ERROR] old_str appears {count} times — make it more unique"
        new_content = text.replace(args["old_str"], args["new_str"], 1)
        if _HITL_ENABLED():
            from harness.hitl import hitl
            from harness.hitl.reviewer import HITLDecision

            result = hitl.review(args["path"], text, new_content)
            if result.decision == HITLDecision.REJECT:
                return f"[hitl] edit rejected by user: {result.reason}"
            new_content = result.final_content
        try:
            Path(args["path"]).write_text(new_content, encoding="utf-8")
            _invalidate_graph(args["path"])
            return f"edited {args['path']}"
        except Exception as exc:
            return f"[ERROR] {exc}"

    return _run_tool(
        "edit_file", {"path": path, "old_str": old_str, "new_str": new_str}, _exec
    )


@tool
def glob_files(pattern: str, root: str = ".") -> str:
    """Find files matching a glob pattern under a root directory.

    Args:
        pattern: Glob pattern e.g. '**/*.py'.
        root: Root directory to search (default: cwd).
    """

    def _exec(args):
        try:
            matches = sorted(str(p) for p in Path(args["root"]).glob(args["pattern"]))
            return (
                "\n".join(matches)
                if matches
                else f"(no files matching {args['pattern']!r})"
            )
        except Exception as exc:
            return f"[ERROR] {exc}"

    return _run_tool("glob_files", {"pattern": pattern, "root": root}, _exec)


@tool
def grep_files(pattern: str, path: str = ".", include: str = "*") -> str:
    """Search for a regex pattern across files, returning matching lines.

    Args:
        pattern: Python regex pattern.
        path: File or directory to search.
        include: Filename glob filter (default '*').
    """

    def _exec(args):
        try:
            regex = re.compile(args["pattern"])
        except re.error as exc:
            return f"[ERROR] Invalid regex: {exc}"
        results = []
        target = Path(args["path"])
        targets = [target] if target.is_file() else list(target.rglob(args["include"]))
        for f in targets:
            if not f.is_file():
                continue
            try:
                for i, line in enumerate(
                    f.read_text(encoding="utf-8", errors="replace").splitlines(), 1
                ):
                    if regex.search(line):
                        results.append(f"{f}:{i}: {line}")
            except OSError:
                pass
        return "\n".join(results[:500]) if results else "(no matches)"

    return _run_tool(
        "grep_files", {"pattern": pattern, "path": path, "include": include}, _exec
    )


@tool
def move_file(src: str, dst: str) -> str:
    """Move or rename a file.

    Args:
        src: Source file path.
        dst: Destination file path.
    """

    def _exec(args):
        try:
            p = Path(args["src"])
            d = Path(args["dst"])
            d.parent.mkdir(parents=True, exist_ok=True)
            p.rename(d)
            _invalidate_graph(None)
            return f"moved {args['src']} → {args['dst']}"
        except Exception as exc:
            return f"[ERROR] {exc}"

    return _run_tool("move_file", {"src": src, "dst": dst}, _exec)


@tool
def delete_file(path: str) -> str:
    """Delete a file from the filesystem.

    Args:
        path: File path to delete.
    """

    def _exec(args):
        try:
            Path(args["path"]).unlink()
            _invalidate_graph(None)
            return f"deleted {args['path']}"
        except FileNotFoundError:
            return f"[ERROR] File not found: {args['path']}"
        except Exception as exc:
            return f"[ERROR] {exc}"

    return _run_tool("delete_file", {"path": path}, _exec)


@tool
def tree(root: str = ".", max_depth: int = 3) -> str:
    """Show a recursive directory listing, indented by depth.

    Args:
        root: Root directory (default: cwd).
        max_depth: Maximum depth to traverse (default 3).
    """

    def _exec(args):
        lines = []
        root_path = Path(args["root"])

        def _walk(p: Path, depth: int):
            if depth > args["max_depth"]:
                return
            indent = "  " * depth
            lines.append(f"{indent}{p.name}{'/' if p.is_dir() else ''}")
            if p.is_dir():
                for child in sorted(p.iterdir()):
                    _walk(child, depth + 1)

        try:
            _walk(root_path, 0)
            return "\n".join(lines)
        except Exception as exc:
            return f"[ERROR] {exc}"

    return _run_tool("tree", {"root": root, "max_depth": max_depth}, _exec)


def _invalidate_graph(path: str | None) -> None:
    try:
        from harness.codegraph import get_graph

        get_graph().invalidate(path)
    except Exception:
        pass


# Register all tools
for _t in [
    bash,
    read_file,
    write_file,
    edit_file,
    glob_files,
    grep_files,
    move_file,
    delete_file,
    tree,
]:
    registry.register(_t, "filesystem")
