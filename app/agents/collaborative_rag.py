"""
Collaborative RAG Agent

This agent integrates with the collaborative multi-agent system to provide
retrieval-augmented responses. It can be consulted by other agents and
maintains RAG context across the conversation.
"""
from __future__ import annotations

import logging
from typing import Optional

from app.agents.collaborative_base import (
    CollaborativeAgentInput,
    CollaborativeAgentDecision,
    CollaborativeAgent
)
from app.agents.rag_agent import rag_agent
from app.orchestration.state import CollaborativeState

logger = logging.getLogger(__name__)


class CollaborativeRAGAgent(CollaborativeAgent):
    """
    RAG agent that integrates with the collaborative system.
    
    This agent:
    1. Performs hybrid search when consulted
    2. Maintains RAG context in the collaborative state
    3. Can be called by Legal/Healthcare agents for knowledge retrieval
    4. Provides grounded, cited responses
    """
    
    name = "RAG Expert"
    
    async def run(
        self,
        input_data: CollaborativeAgentInput,
        state: CollaborativeState
    ) -> CollaborativeAgentDecision:
        """
        Main RAG agent execution.
        
        This agent can be called in two modes:
        1. Direct user query: Perform retrieval and answer
        2. Consultation: Provide retrieved context to calling agent
        """
        query = input_data.query
        calling_agent = input_data.calling_agent
        
        logger.info(f"🔍 RAG agent called with query: {query[:100]}...")
        
        # Add thought trace
        if calling_agent:
            state.add_thought(
                agent=self.name,
                action="retrieving",
                reason=f"Searching knowledge base for {calling_agent}"
            )
        else:
            state.add_thought(
                agent=self.name,
                action="retrieving",
                reason="Searching knowledge base for user query"
            )
        
        # Use the production RAG agent for actual retrieval
        from app.agents.base import AgentInput
        
        # Build context for RAG agent
        conversation_history = self._build_conversation_history(state)
        all_context = state.get_all_context_for_agent()
        
        rag_input = AgentInput(
            query=query,
            session_id=state.session_id,
            user_id=state.user_profile.user_id,
            short_term_context=conversation_history,
            long_term_context="",  # RAG handles its own retrieval
            shared_context=all_context
        )
        
        # Execute RAG retrieval and generation
        rag_output = await rag_agent.run(rag_input)
        
        # Store retrieved context in collaborative state
        # Note: The RAG agent handles its own retrieval internally
        # We could enhance this to expose retrieved chunks to state
        
        if calling_agent:
            # This is a consultation - return context to calling agent
            logger.info(f"📚 Providing RAG context to {calling_agent}")
            
            return CollaborativeAgentDecision(
                decision_type="answer",
                answer=rag_output.answer,
                confidence=0.8,
                reasoning=f"Retrieved relevant information from knowledge base"
            )
        else:
            # Direct user query - provide final answer
            logger.info("📚 Providing direct RAG response to user")
            
            return CollaborativeAgentDecision(
                decision_type="answer",
                answer=rag_output.answer,
                confidence=0.9,
                reasoning="Retrieved and synthesized information from knowledge base"
            )
    
    def _build_conversation_history(self, state: CollaborativeState) -> str:
        """Build conversation history for RAG context."""
        from langchain_core.messages import HumanMessage, AIMessage
        
        history_parts = []
        for message in state.messages[-10:]:  # Last 10 messages
            if isinstance(message, HumanMessage):
                history_parts.append(f"User: {message.content}")
            elif isinstance(message, AIMessage):
                history_parts.append(f"Assistant: {message.content}")
        
        return "\n".join(history_parts)
    
    async def health_check(self) -> bool:
        """Check if RAG system is healthy."""
        return await rag_agent.health_check()


# Global instance
collaborative_rag_agent = CollaborativeRAGAgent()