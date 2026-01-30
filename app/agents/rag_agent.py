"""
Production-Ready RAG Agent with Hybrid Search

This agent implements a robust Retrieval-Augmented Generation system:
1. Hybrid search (dense + sparse) against Qdrant
2. Context grounding with citations
3. Graceful degradation when retrieval fails
4. Context window management
5. Comprehensive error handling and logging
"""
from __future__ import annotations

import logging
from typing import List, Optional

from langchain_core.messages import HumanMessage, SystemMessage

from app.agents.base import AgentInput, AgentOutput
from app.llm.provider import llm_provider
from app.memory.hybrid_qdrant import get_rag_system, SearchResult

logger = logging.getLogger(__name__)


class ProductionRAGAgent:
    """
    Production-ready RAG agent with hybrid search and robust error handling.
    
    Features:
    - Hybrid search (semantic + keyword)
    - Context grounding with citations
    - Graceful degradation
    - Context window management
    - Comprehensive logging
    """

    name = "RAG Expert"

    def __init__(self) -> None:
        self._llm = llm_provider.chat_groq()
        self._max_context_length = 4000  # Conservative limit for context window
        self._min_relevance_score = 0.1  # Minimum score for retrieved chunks
        
        logger.info("✅ Initialized ProductionRAGAgent")

    async def run(self, input_data: AgentInput) -> AgentOutput:
        """
        Main RAG pipeline:
        1. Perform hybrid search against Qdrant
        2. Filter and rank retrieved chunks
        3. Ground response with retrieved context
        4. Generate answer with citations
        5. Handle errors gracefully
        """
        query = input_data.query
        short_term_context = input_data.short_term_context
        long_term_context = input_data.long_term_context
        shared_context = input_data.shared_context

        logger.info(f"🔍 RAG query: {query[:100]}...")

        # Step 1: Perform hybrid search
        retrieved_chunks = await self._retrieve_relevant_chunks(query)
        
        # Step 2: Build grounded context
        grounded_context, citations = self._build_grounded_context(retrieved_chunks)
        
        # Step 3: Generate response with retrieved context
        answer = await self._generate_grounded_response(
            query=query,
            retrieved_context=grounded_context,
            conversation_history=short_term_context,
            additional_context=long_term_context,
            shared_context=shared_context
        )
        
        # Step 4: Add citations to answer
        if citations:
            answer = self._add_citations_to_answer(answer, citations)
        
        logger.info(f"✅ RAG response generated with {len(retrieved_chunks)} chunks")

        return AgentOutput(
            answer=answer,
            agent_name=self.name,
            citations=citations,
            memory_writes=None,
        )

    async def _retrieve_relevant_chunks(
        self,
        query: str,
        limit: int = 8
    ) -> List[SearchResult]:
        """
        Retrieve relevant chunks using hybrid search.
        
        Args:
            query: User query
            limit: Maximum number of chunks to retrieve
            
        Returns:
            List of SearchResult objects
        """
        try:
            # Get RAG system
            rag_system = await get_rag_system()
            
            # Perform hybrid search
            results = await rag_system.hybrid_search(
                query=query,
                limit=limit,
                min_score=self._min_relevance_score
            )
            
            logger.info(f"🔍 Retrieved {len(results)} chunks for query")
            
            # Log top results for debugging
            for i, result in enumerate(results[:3]):
                logger.debug(
                    f"  {i+1}. {result.source} (score: {result.relevance_score:.3f}): "
                    f"{result.content[:100]}..."
                )
            
            return results
            
        except Exception as e:
            logger.error(f"❌ Retrieval failed: {e}")
            # Graceful degradation - return empty list
            return []

    def _build_grounded_context(
        self,
        retrieved_chunks: List[SearchResult]
    ) -> tuple[str, List[str]]:
        """
        Build grounded context from retrieved chunks with citations.
        
        Args:
            retrieved_chunks: List of SearchResult objects
            
        Returns:
            Tuple of (grounded_context, citations)
        """
        if not retrieved_chunks:
            return "", []
        
        context_parts = []
        citations = []
        current_length = 0
        
        for i, chunk in enumerate(retrieved_chunks):
            # Check context window limit
            chunk_length = len(chunk.content)
            if current_length + chunk_length > self._max_context_length:
                logger.info(f"⚠️ Context window limit reached, using {i} chunks")
                break
            
            # Add chunk with citation marker
            citation_id = f"[{i+1}]"
            context_parts.append(f"{citation_id} {chunk.content}")
            
            # Build citation
            citation = f"{citation_id} Source: {chunk.source}"
            if chunk.metadata:
                # Add relevant metadata
                if "page" in chunk.metadata:
                    citation += f", Page: {chunk.metadata['page']}"
                if "section" in chunk.metadata:
                    citation += f", Section: {chunk.metadata['section']}"
            
            citations.append(citation)
            current_length += chunk_length
        
        grounded_context = "\n\n".join(context_parts)
        
        logger.info(f"📄 Built grounded context: {len(context_parts)} chunks, {current_length} chars")
        
        return grounded_context, citations

    async def _generate_grounded_response(
        self,
        query: str,
        retrieved_context: str,
        conversation_history: str,
        additional_context: str,
        shared_context: str
    ) -> str:
        """
        Generate response grounded in retrieved context.
        
        Args:
            query: User query
            retrieved_context: Context from RAG retrieval
            conversation_history: Recent conversation
            additional_context: Long-term context
            shared_context: Shared context from other agents
            
        Returns:
            Generated answer
        """
        # Build comprehensive system prompt
        system_prompt = self._build_system_prompt(
            retrieved_context=retrieved_context,
            conversation_history=conversation_history,
            additional_context=additional_context,
            shared_context=shared_context
        )
        
        messages = [
            SystemMessage(content=system_prompt),
            HumanMessage(content=query),
        ]
        
        try:
            response = await self._llm.ainvoke(messages)
            answer = getattr(response, "content", str(response))
            
            logger.info(f"✅ Generated response: {len(answer)} chars")
            return answer
            
        except Exception as e:
            logger.error(f"❌ Response generation failed: {e}")
            # Fallback response
            return (
                "I apologize, but I'm having trouble processing your request right now. "
                "Please try rephrasing your question or contact support if the issue persists."
            )

    def _build_system_prompt(
        self,
        retrieved_context: str,
        conversation_history: str,
        additional_context: str,
        shared_context: str
    ) -> str:
        """Build comprehensive system prompt with all context."""
        
        prompt_parts = [
            "You are a Government Scheme and Policy Expert for India.",
            "Your role is to provide accurate, helpful information about government schemes, benefits, and procedures.",
            "",
            "CRITICAL INSTRUCTIONS:",
            "1. Base your answers primarily on the RETRIEVED CONTEXT below",
            "2. Use citation numbers [1], [2], etc. when referencing specific information",
            "3. If the retrieved context doesn't contain relevant information, say so clearly",
            "4. Be precise, practical, and citizen-focused",
            "5. Use conversation history to provide contextual responses",
            "",
        ]
        
        # Add retrieved context if available
        if retrieved_context:
            prompt_parts.extend([
                "=== RETRIEVED CONTEXT (Primary Source) ===",
                retrieved_context,
                "=== END RETRIEVED CONTEXT ===",
                "",
            ])
        else:
            prompt_parts.extend([
                "=== NO RETRIEVED CONTEXT AVAILABLE ===",
                "I don't have specific retrieved information for this query.",
                "Please provide a helpful response based on general knowledge,",
                "but clearly indicate that specific details should be verified.",
                "=== END ===",
                "",
            ])
        
        # Add conversation history
        if conversation_history:
            prompt_parts.extend([
                "=== CONVERSATION HISTORY ===",
                conversation_history,
                "=== END HISTORY ===",
                "",
            ])
        
        # Add additional contexts
        if additional_context:
            prompt_parts.extend([
                f"Additional Context: {additional_context}",
                "",
            ])
        
        if shared_context:
            prompt_parts.extend([
                f"Shared Context: {shared_context}",
                "",
            ])
        
        # Final instructions
        prompt_parts.extend([
            "RESPONSE GUIDELINES:",
            "- Start with the most relevant information",
            "- Use citations [1], [2] for specific facts",
            "- Be conversational but authoritative",
            "- If uncertain, recommend official sources",
            "- Keep responses focused and actionable"
        ])
        
        return "\n".join(prompt_parts)

    def _add_citations_to_answer(self, answer: str, citations: List[str]) -> str:
        """Add citations section to the answer."""
        if not citations:
            return answer
        
        citations_section = "\n\n**Sources:**\n" + "\n".join(citations)
        return answer + citations_section

    async def health_check(self) -> bool:
        """Check if RAG system is healthy."""
        try:
            rag_system = await get_rag_system()
            return await rag_system.health_check()
        except Exception as e:
            logger.error(f"❌ RAG health check failed: {e}")
            return False


# Create global instance
rag_agent = ProductionRAGAgent()
