from __future__ import annotations

import os
import sys


def build_langfuse_handler():
    """Create a Langfuse CallbackHandler if credentials are available."""
    public_key = os.getenv("LANGFUSE_PUBLIC_KEY")
    secret_key = os.getenv("LANGFUSE_SECRET_KEY")

    if not public_key or not secret_key:
        print(
            "[tracing] LANGFUSE_PUBLIC_KEY / LANGFUSE_SECRET_KEY not set — tracing disabled.",
            file=sys.stderr,
        )
        return None

    try:
        from langfuse.callback import CallbackHandler

        return CallbackHandler()
    except ImportError:
        print("[tracing] langfuse not installed — tracing disabled.", file=sys.stderr)
        return None
