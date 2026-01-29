from __future__ import annotations

from langchain_core.messages import HumanMessage, SystemMessage

from app.agents.base import AgentInput, AgentOutput
from app.llm.provider import llm_provider


class RAGAgent:
    """
    An agent that uses a (future) Retrieval Augmented Generation flow to answer
    citizen queries about government schemes and procedures.

    For now, this implementation delegates directly to the core LLM with a
    strong system prompt, and can be extended later to call Qdrant.
    """

    name = "RAG Expert"

    def __init__(self) -> None:
        self._llm = llm_provider.chat_groq()

    async def run(self, input_data: AgentInput) -> AgentOutput:
        query = input_data.query
        short_term_context = input_data.short_term_context
        long_term_context = input_data.long_term_context
        shared_context = input_data.shared_context

        system_prompt = (
            "You are a Government Scheme and Policy Expert for India. "
            "Answer citizen queries about schemes, subsidies, benefits, and procedures. "
            "Be precise and practical.\n\n"
            "CRITICAL: You MUST use the conversation history below to provide contextual responses.\n"
            "If the user refers to previous messages (like 'my name', 'what I said', etc.), "
            "look in the conversation history to find that information.\n\n"
            "=== CONVERSATION HISTORY ===\n"
            f"{short_term_context}\n"
            "=== END HISTORY ===\n\n"
            f"Additional Context: {long_term_context}\n"
            f"Shared Context: {shared_context}\n\n"
            "INSTRUCTIONS:\n"
            "1. Read the conversation history carefully\n"
            "2. If user asks about previous conversation, reference it\n"
            "3. Provide accurate information about government schemes\n"
            "4. If you are not certain, say so clearly\n"
            "5. Be conversational and remember what was discussed"
        )

        messages = [
            SystemMessage(content=system_prompt),
            HumanMessage(content=query),
        ]

        response = await self._llm.ainvoke(messages)
        answer = getattr(response, "content", str(response))

        return AgentOutput(
            answer=answer,
            agent_name=self.name,
            citations=None,
            memory_writes=None,
        )


rag_agent = RAGAgent()
