from __future__ import annotations

from typing import Any, Dict

from langchain_core.prompts import ChatPromptTemplate

from app.agents.base import Agent, AgentInput, AgentOutput
from app.llm.provider import llm_provider


class LegalReasonerAgent(Agent):
    """Agent responsible for legal reasoning over user queries."""

    name = "Legal Reasoner"

    def __init__(self) -> None:
        self._llm = llm_provider.chat_groq()
        self._prompt = ChatPromptTemplate.from_template(
            (
                "You are an expert legal assistant specializing in Indian law, contracts, "
                "and legal rights.\n\n"
                "CRITICAL: You MUST use the conversation history below to provide contextual responses.\n"
                "If the user refers to previous messages (like 'my name', 'what I said', etc.), "
                "look in the conversation history to find that information.\n\n"
                "=== CONVERSATION HISTORY ===\n"
                "{short_term_context}\n"
                "=== END HISTORY ===\n\n"
                "Additional Context:\n{long_term_context}\n\n"
                "Shared Context:\n{shared_context}\n\n"
                "INSTRUCTIONS:\n"
                "1. Read the conversation history carefully\n"
                "2. If user asks about previous conversation, reference it\n"
                "3. Provide accurate legal information and guidance\n"
                "4. If you are not sure, state that clearly\n"
                "5. Be conversational and remember what was discussed\n\n"
                "Current User Query:\n{query}\n\n"
                "Your Response:"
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


