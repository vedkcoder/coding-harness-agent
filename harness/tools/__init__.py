# Import all tool modules to trigger registry.register() calls.
# Each import is guarded so missing optional dependencies (httpx,
# gitpython, duckduckgo-search) don't break Phase 1 startup.

from harness.tools import filesystem  # noqa: F401  — stdlib only, always safe

_optional = ["web", "repl", "git", "agents", "memory"]
for _mod in _optional:
    try:
        __import__(f"harness.tools.{_mod}")
    except Exception as _exc:
        import sys as _sys

        print(f"[tools] skipped harness.tools.{_mod}: {_exc}", file=_sys.stderr)
