from dataclasses import dataclass
from typing import Any, Protocol


@dataclass
class AgentContext:
    dataset_name: str
    metadata: dict[str, Any]


class Agent(Protocol):
    def run(self, context: AgentContext) -> dict[str, Any]:
        ...
