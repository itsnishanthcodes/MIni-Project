from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Callable


@dataclass
class ToolCallTrace:
    tool: str
    input: dict[str, Any]
    output: dict[str, Any]


@dataclass
class AgentStep:
    agent: str
    stage: str
    message: str
    metadata: dict[str, Any] = field(default_factory=dict)


class AgentToolbox:
    def __init__(self) -> None:
        self._tools: dict[str, Callable[..., dict[str, Any]]] = {}

    def register(self, name: str, fn: Callable[..., dict[str, Any]]) -> None:
        self._tools[name] = fn

    @property
    def names(self) -> list[str]:
        return sorted(self._tools.keys())

    def call(self, name: str, **kwargs: Any) -> ToolCallTrace:
        if name not in self._tools:
            raise ValueError(f"Unknown tool '{name}'.")
        result = self._tools[name](**kwargs)
        if not isinstance(result, dict):
            result = {"value": result}
        return ToolCallTrace(tool=name, input=kwargs, output=result)
