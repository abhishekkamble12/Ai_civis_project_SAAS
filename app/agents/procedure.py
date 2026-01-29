from __future__ import annotations

from typing import Any, Dict

from langchain_core.prompts import ChatPromptTemplate

from app.agents.base import Agent, AgentInput, AgentOutput
from app.llm.provider import llm_provider


class ProcedureGuideAgent(Agent):
    """Agent responsible for step-by-step procedural guidance."""

    name = "Procedure Guide"

    def __init__(self) -> None:
        self._llm = llm_provider.chat_groq()
        self._prompt = ChatPromptTemplate.from_template(
            (
                "You are a procedure guide assistant. Provide clear, step-by-step "
                "instructions tailored to the user's situation, using the provided "
                "context. If you need more information, ask concise follow-up questions.\n\n"
                "Short-term context:\n{short_term_context}\n\n"
                "Long-term context:\n{long_term_context}\n\n"
                "Shared context:\n{shared_context}\n\n"
                "User query:\n{query}"
            )
        )

    async def run(self, agent_input: AgentInput) -> AgentOutput:
        chain = self._prompt | self._llm
        result = await chain.ainvoke(
            {
                "query": agent_input.query,
                "short_term_context": agent_input.short_term_context,
                "long_term_context": agent_input.long_term_context,
                "shared_context": agent_input.shared_context,
            }
        )
        answer = result.content if hasattr(result, "content") else str(result)
        return AgentOutput(
            answer=answer,
            agent_name=self.name,
            citations={},
            memory_writes={},
        )


