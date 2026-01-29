from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Dict, Protocol


@dataclass
class AgentInput:
    """Normalized input passed to all agents."""

    query: str
    session_id: str
    user_id: str
    short_term_context: str = ""
    long_term_context: str = ""
    shared_context: str = ""


@dataclass
class AgentOutput:
    """Standardized output from agents."""

    answer: str
    agent_name: str
    citations: Dict[str, Any] | None = None
    memory_writes: Dict[str, Any] | None = None


class Agent(Protocol):
    """Interface all agents should implement."""

    name: str

    async def run(self, agent_input: AgentInput) -> AgentOutput:  # pragma: no cover - protocol
        ...


