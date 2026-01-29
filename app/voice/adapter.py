from __future__ import annotations

from typing import AsyncIterator

from langchain_core.messages import HumanMessage
from livekit.agents import llm

from app.orchestration.graph import build_supervisor_graph
from app.orchestration.state import SupervisorState, UserContext


class GraphLLM(llm.LLM):
    """
    LiveKit-compatible LLM wrapper that delegates reasoning to the LangGraph app.
    """

    def __init__(self) -> None:
        # Compile the LangGraph supervisor graph once per process
        self._graph = build_supervisor_graph()

    async def chat(self, chat_ctx: llm.ChatContext) -> AsyncIterator[llm.ChatChunk]:
        """
        Entry point called by the LiveKit VoicePipelineAgent.

        - Extract the latest user message text from `chat_ctx`.
        - Invoke the LangGraph app asynchronously.
        - Yield a single ChatChunk with the full response text.
        """
        if not chat_ctx.messages:
            # No messages; return an empty response
            yield llm.ChatChunk(
                delta=llm.ChatMessage(role="assistant", content="")
            )
            return

        latest_msg = chat_ctx.messages[-1]
        user_text = latest_msg.content or ""

        # Build a minimal SupervisorState for the voice use case
        user_id = chat_ctx.user_id or "voice-user"
        session_id = chat_ctx.session_id or "voice-session"

        user_context: UserContext = {
            "user_id": user_id,
            "static_context": {
                "name": "Voice User",
                "role": "caller",
                "technical_level": "intermediate",
            },
            "episodic_memory": [],
        }

        initial_state: SupervisorState = {
            "messages": [HumanMessage(content=user_text)],
            "user_context": user_context,
            "user_language": "English",
            "next_agent": None,
            "pending_agents": [],
            "final_response": None,
            "session_id": session_id,
            "shared_context": "",
            "agent_results": {},
            "task_type": "single",
        }

        result_state: SupervisorState = await self._graph.ainvoke(initial_state)  # type: ignore[assignment]
        reply = result_state.get("final_response") or ""

        # Yield a single, final chunk (no token streaming yet)
        yield llm.ChatChunk(
            delta=llm.ChatMessage(role="assistant", content=reply)
        )

