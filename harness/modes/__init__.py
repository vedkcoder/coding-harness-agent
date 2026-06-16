from harness.modes.base import AgentMode
from harness.modes.code import CodeMode
from harness.modes.plan import PlanMode

MODES: dict[str, AgentMode] = {
    "code": CodeMode(),
    "plan": PlanMode(),
}


def get_mode(name: str) -> AgentMode:
    if name not in MODES:
        raise ValueError(f"Unknown mode {name!r}. Available: {list(MODES)}")
    return MODES[name]


__all__ = ["AgentMode", "CodeMode", "PlanMode", "MODES", "get_mode"]
