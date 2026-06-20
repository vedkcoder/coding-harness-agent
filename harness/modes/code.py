from harness.modes.base import AgentMode


class CodeMode(AgentMode):
    name = "code"
    prompt_name = "coding_agent"
    tool_categories = [
        "filesystem",
        "web",
        "repl",
        "git",
        "codegraph",
        "agents",
        "memory",
    ]
    write_allowed = True
    system_prompt_suffix = ""
