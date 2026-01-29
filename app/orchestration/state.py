from __future__ import annotations

from typing import Any, Dict, List, Optional, TypedDict

from langchain_core.messages import BaseMessage


class UserStaticContext(TypedDict, total=False):
    """Static, profile-like information about the user."""

    name: str
    role: str
    technical_level: str  # e.g. "beginner" | "intermediate" | "expert"


class UserContext(TypedDict):
    """
    Read-only user context hydrated from the database at the start of each request.
    This MUST NOT be mutated by agents or nodes.
    """

    user_id: str
    static_context: UserStaticContext
    episodic_memory: List[str]  # e.g. summaries of last 5 conversations


class SupervisorState(TypedDict):
    """
    LangGraph state for the supervisor-driven multi-agent workflow.

    - `messages` is managed by LangGraph-compatible nodes.
    - `user_context` is hydrated once per request from Postgres and treated as read-only.
    - `user_language` tracks the detected user language for multilingual flows.
    """

    # Standard LangGraph message history
    messages: List[BaseMessage]

    # Hydrated per-request from Postgres; agents must treat as read-only
    user_context: UserContext

    # Detected user language (e.g. "English", "hi", "Marathi")
    user_language: str

    # Routing / orchestration
    next_agent: Optional[str]
    pending_agents: List[str]
    final_response: Optional[str]

    # Session identifier
    session_id: str

    # Context fields
    shared_context: str
    agent_results: Dict[str, str]
    task_type: str  # "single" | "multi" | "chain"

