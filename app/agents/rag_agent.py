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

        system_prompt = (
            "You are a Government Scheme and Policy Expert for India. "
            "Answer citizen queries about schemes, subsidies, benefits, and procedures. "
            "Be precise and practical. If you are not certain, say so clearly and provide "
            "general guidance instead of hallucinating details."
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
