from __future__ import annotations

import os
import sys
from typing import Literal

import harness.hooks  # noqa: F401 — registers built-in hooks
import harness.tools  # noqa: F401 — registers all tools

# Codegraph registration is best-effort — requires ast-grep CLI on PATH
try:
    import harness.codegraph  # noqa: F401
except Exception:
    pass

from langchain_core.messages import (
    AIMessage,
    AIMessageChunk,
    BaseMessage,
    HumanMessage,
    SystemMessage,
    ToolMessage,
)
from langgraph.graph import END, StateGraph
from langgraph.graph.message import MessagesState
from langgraph.prebuilt import ToolNode

from harness.core.config import resolve_provider_model
from harness.core.llm import build_llm
from harness.context.manager import build_context_manager
from harness.modes import get_mode
from harness.core.persistence import new_session, load_session_messages
from harness.prompts import generator
from harness.tools.registry import registry
from harness.core.tracing import build_langfuse_handler


def _should_continue(state: MessagesState) -> Literal["tools", "__end__"]:
    last = state["messages"][-1]
    if isinstance(last, AIMessage) and last.tool_calls:
        return "tools"
    return "__end__"


def build_graph(llm, tools, system_prompt: str, ctx_manager):
    llm_with_tools = llm.bind_tools(tools)

    def agent_node(state: MessagesState) -> dict:
        messages = ctx_manager.compress_if_needed(state["messages"], llm)
        response = llm_with_tools.invoke(messages)
        return {"messages": [response]}

    tools_node = ToolNode(tools)

    graph = StateGraph(MessagesState)
    graph.add_node("agent", agent_node)
    graph.add_node("tools", tools_node)
    graph.set_entry_point("agent")
    graph.add_conditional_edges(
        "agent", _should_continue, {"tools": "tools", "__end__": END}
    )
    graph.add_edge("tools", "agent")
    return graph.compile()


def run(
    task: str,
    provider: str | None = None,
    model: str | None = None,
    mode_name: str = "code",
    prompt_name: str | None = None,
    tool_categories: list[str] | None = None,
    session_file: str | None = None,
    sandbox_node_id: str | None = None,
    doc_paths: list[str] | None = None,
) -> str:
    provider, model = resolve_provider_model(provider, model)
    mode = get_mode(os.getenv("HARNESS_MODE", mode_name))
    categories = tool_categories or mode.tool_categories
    active_tools = mode.filter_tools(registry.get_tools(categories))

    # Guardrails setup for plan mode
    if not mode.write_allowed:
        from harness.guardrails.engine import guardrails
        from harness.guardrails.builtin import WriteBlockGuardrail

        guardrails.register(WriteBlockGuardrail())

    # Prompt
    pname = prompt_name or mode.prompt_name
    system_prompt = generator.build(
        pname, tools=active_tools, model=model, provider=provider
    )
    system_prompt += mode.system_prompt_suffix

    llm = build_llm(provider, model)
    ctx_manager = build_context_manager(model)
    graph = build_graph(llm, active_tools, system_prompt, ctx_manager)

    # Initial messages
    if session_file:
        events = load_session_messages(session_file)
        messages: list[BaseMessage] = [SystemMessage(content=system_prompt)]
        for e in events:
            if e["role"] == "assistant":
                messages.append(AIMessage(content=e["content"]))
            else:
                messages.append(HumanMessage(content=e["content"]))
        messages.append(HumanMessage(content=task))
    else:
        messages = [SystemMessage(content=system_prompt), HumanMessage(content=task)]

    # Document ingestion
    if doc_paths:
        from harness.docs import DocIngester, DocContext

        ingester = DocIngester(context_window=200_000)
        for doc_path in doc_paths:
            try:
                doc = ingester.ingest(doc_path)
                messages = DocContext.apply(messages, registry, doc)
            except Exception as exc:
                print(f"[docs] failed to ingest {doc_path}: {exc}", file=sys.stderr)

    # Session logger
    logger = new_session(provider, model, task)

    # Sandbox
    sandbox = None
    if os.getenv("HARNESS_SANDBOX") == "1":
        from harness.sandbox import get_sandbox

        sandbox = get_sandbox(node_id=sandbox_node_id)
        sandbox.start()

    # Tracing
    langfuse_handler = build_langfuse_handler()
    config: dict = {}
    if langfuse_handler:
        config["callbacks"] = [langfuse_handler]

    final_text_parts: list[str] = []

    try:
        for chunk, metadata in graph.stream(
            {"messages": messages},
            config=config,
            stream_mode="messages",
        ):
            node = metadata.get("langgraph_node", "")

            if node == "agent":
                if isinstance(chunk, AIMessageChunk):
                    text = chunk.content
                    if isinstance(text, str) and text:
                        print(text, end="", flush=True)
                        final_text_parts.append(text)
                elif isinstance(chunk, AIMessage) and chunk.tool_calls:
                    for tc in chunk.tool_calls:
                        args_preview = str(tc.get("args", {}))[:120]
                        print(
                            f"\n\033[36m[tool] {tc.get('name')}({args_preview})\033[0m",
                            file=sys.stderr,
                        )
                        logger.log_tool_call(tc.get("name", ""), tc.get("args", {}))

            elif node == "tools" and isinstance(chunk, ToolMessage):
                preview = str(chunk.content)[:120].replace("\n", " ")
                print(f"\033[33m[result] {preview}\033[0m", file=sys.stderr)
                logger.log_tool_result(
                    getattr(chunk, "name", "tool"), str(chunk.content)
                )

    except KeyboardInterrupt:
        print("\n[interrupted]", file=sys.stderr)
    finally:
        if sandbox:
            sandbox.stop()

    if final_text_parts and not final_text_parts[-1].endswith("\n"):
        print()

    final_text = "".join(final_text_parts)
    logger.log_message("assistant", final_text)
    logger.log_end(final_text)
    return final_text
