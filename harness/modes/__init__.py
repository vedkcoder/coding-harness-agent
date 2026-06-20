from harness.modes.base import AgentMode
from harness.modes.code import CodeMode
from harness.modes.plan import PlanMode

MODES: dict[str, AgentMode] = {
    "code": CodeMode(),
    "plan": PlanMode(),
}


def get_mode(name: str) -> AgentMode:
    raise NotImplementedError("get_mode is not implemented yet")


__all__ = ["AgentMode", "CodeMode", "PlanMode", "MODES", "get_mode"]
