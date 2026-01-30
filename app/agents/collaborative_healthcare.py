"""
Collaborative Healthcare Agent

This agent can be consulted by Legal agent for medical context.
"""
from __future__ import annotations

from langchain_core.prompts import ChatPromptTemplate

from app.agents.collaborative_base import (
    CollaborativeAgent,
    CollaborativeAgentInput,
    AgentDecision,
)
from app.llm.provider import llm_provider
from app.orchestration.state import MedicalCondition


class CollaborativeHealthcareAgent(CollaborativeAgent):
    """
    Healthcare agent that can be consulted by other agents.
    
    When consulted by Legal agent:
    - Provides medical context (e.g., is back pain a disability?)
    - Returns focused answer to the specific question
    - Does NOT provide full user-facing response
    """
    
    name = "Healthcare Benefit Agent"
    
    def __init__(self) -> None:
        self._llm = llm_provider.chat_groq(model_name="llama-3.3-70b-versatile")
        
        # Prompt for consultation (agent-to-agent)
        self._consultation_prompt = ChatPromptTemplate.from_template(
            (
                "You are a healthcare expert being consulted by another agent.\n\n"
                "CALLING AGENT: {calling_agent}\n"
                "CONSULTATION CONTEXT: {handoff_context}\n\n"
                "USER PROFILE:\n"
                "{user_profile_summary}\n\n"
                "SPECIFIC QUESTION:\n"
                "{query}\n\n"
                "TASK:\n"
                "Provide a focused, factual answer to this specific question.\n"
                "This answer will be used by the {calling_agent} to synthesize their response.\n\n"
                "REQUIREMENTS:\n"
                "- Be concise and factual\n"
                "- Focus on the specific question asked\n"
                "- Cite relevant laws/policies if applicable\n"
                "- Do NOT provide a full user-facing response\n"
                "- Do NOT repeat the question\n\n"
                "EXAMPLE:\n"
                "Question: 'Is back pain considered a protected disability under Indian law?'\n"
                "Good Answer: 'Back pain can be considered a disability under the Rights of Persons with Disabilities Act, 2016 if it substantially limits major life activities. Chronic back pain (lasting 6+ months) with documented medical evidence may qualify for protection against workplace discrimination.'\n"
                "Bad Answer: 'Hello! Let me help you understand back pain and disabilities...'\n\n"
                "Your focused answer:"
            )
        )
        
        # Prompt for direct user query
        self._direct_prompt = ChatPromptTemplate.from_template(
            (
                "You are a healthcare benefits expert.\n\n"
                "USER PROFILE:\n"
                "{user_profile_summary}\n\n"
                "USER QUERY:\n"
                "{query}\n\n"
                "TASK:\n"
                "Provide comprehensive information about healthcare benefits and schemes.\n\n"
                "REQUIREMENTS:\n"
                "- Reference user's specific medical conditions when relevant\n"
                "- Provide actionable guidance\n"
                "- Mention relevant schemes (PM-JAY, Ayushman Bharat, etc.)\n"
                "- Be conversational and helpful\n\n"
                "Your answer:"
            )
        )
    
    async def run(
        self,
        agent_input: CollaborativeAgentInput,
        state: CollaborativeState
    ) -> AgentDecision:
        """
        Execute healthcare reasoning.
        
        Behavior changes based on whether this is:
        1. Direct user query → Full response
        2. Consultation from another agent → Focused answer
        """
        profile_summary = self._format_profile(agent_input.user_profile)
        
        # Check if this is a consultation (called by another agent)
        if agent_input.calling_agent:
            # Agent-to-agent consultation
            state.add_thought(
                agent=self.name,
                action="analyzing",
                reason=f"Answering consultation from {agent_input.calling_agent}"
            )
            
            consultation_chain = self._consultation_prompt | self._llm
            result = await consultation_chain.ainvoke({
                "calling_agent": agent_input.calling_agent,
                "handoff_context": agent_input.handoff_context or "No context provided",
                "user_profile_summary": profile_summary,
                "query": agent_input.query
            })
            
            answer = getattr(result, "content", str(result))
            
            # Extract medical entities
            profile_updates = self._extract_medical_entities(
                agent_input.query,
                answer,
                agent_input.user_profile
            )
            
            return AgentDecision(
                decision_type="answer",
                answer=answer,
                profile_updates=profile_updates
            )
        
        else:
            # Direct user query
            state.add_thought(
                agent=self.name,
                action="responding",
                reason="Providing healthcare benefits information"
            )
            
            direct_chain = self._direct_prompt | self._llm
            result = await direct_chain.ainvoke({
                "user_profile_summary": profile_summary,
                "query": agent_input.query
            })
            
            answer = getattr(result, "content", str(result))
            
            # Extract medical entities
            profile_updates = self._extract_medical_entities(
                agent_input.query,
                answer,
                agent_input.user_profile
            )
            
            return AgentDecision(
                decision_type="answer",
                answer=answer,
                profile_updates=profile_updates
            )
    
    def _format_profile(self, profile) -> str:
        """Format user profile for prompt."""
        parts = []
        
        if profile.name:
            parts.append(f"Name: {profile.name}")
        
        if profile.medical_conditions:
            parts.append(f"Medical: {profile.get_medical_summary()}")
        
        if profile.employment:
            parts.append(f"Employment: {profile.get_employment_summary()}")
        
        if profile.age:
            parts.append(f"Age: {profile.age}")
        
        if profile.location:
            parts.append(f"Location: {profile.location}")
        
        return "\n".join(parts) if parts else "No profile information available."
    
    def _extract_medical_entities(
        self,
        query: str,
        answer: str,
        profile
    ) -> dict:
        """
        Extract medical entities from query/answer.
        
        This is a simple heuristic-based extraction.
        In production, use NER or LLM-based extraction.
        """
        updates = {}
        
        # Detect medical conditions
        conditions_keywords = {
            "back pain": "back_pain",
            "diabetes": "diabetes",
            "hypertension": "hypertension",
            "heart disease": "heart_disease",
            "cancer": "cancer"
        }
        
        query_lower = query.lower()
        answer_lower = answer.lower()
        
        for keyword, condition_id in conditions_keywords.items():
            if keyword in query_lower or keyword in answer_lower:
                # Check if it's mentioned as a disability
                is_disability = "disability" in answer_lower and keyword in answer_lower
                
                updates.setdefault("medical_conditions", {})[condition_id] = MedicalCondition(
                    name=keyword.title(),
                    is_disability=is_disability if is_disability else None
                ).dict()
        
        return updates
