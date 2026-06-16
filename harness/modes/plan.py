from harness.modes.base import AgentMode

_PLAN_SUFFIX = (
    "\n\nYou are in PLAN MODE. You may read files, search the web, and explore the "
    "repository, but you MUST NOT write, edit, move, or delete any files. "
    "Output a detailed plan or research report only."
)


class PlanMode(AgentMode):
    name = "plan"
    prompt_name = "researcher"
    tool_categories = ["filesystem", "web", "git", "codegraph", "memory"]
    write_allowed = False
    system_prompt_suffix = _PLAN_SUFFIX
