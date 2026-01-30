"""
Collaborative Legal Agent

This agent can consult Healthcare agent when medical context is needed.
"""
from __future__ import annotations

import json
from typing import Optional

from langchain_core.prompts import ChatPromptTemplate

from app.agents.collaborative_base import (
    CollaborativeAgent,
    CollaborativeAgentInput,
    AgentDecision,
)
from app.llm.provider import llm_provider
from app.orchestration.state import CollaborativeState, LegalIssue


class CollaborativeLegalAgent(CollaborativeAgent):
    """
    Legal agent that collaborates with Healthcare agent.
    
    Example flow:
    User: "I was fired for my back pain. Can I sue?"
    
    1. Legal agent analyzes query
    2. Detects medical term "back pain"
    3. Requests handoff to Healthcare agent
    4. Healthcare agent determines if back pain is protected disability
    5. Healthcare response returns to Legal agent
    6. Legal agent synthesizes final answer
    """
    
    name = "Legal Reasoner"
    
    def __init__(self) -> None:
        self._llm = llm_provider.chat_groq(model_name="llama-3.3-70b-versatile")
        
        # Prompt for initial analysis
        self._analysis_prompt = ChatPromptTemplate.from_template(
            (
                "You are a legal reasoning agent in a collaborative multi-agent system.\n\n"
                "USER PROFILE:\n"
                "{user_profile_summary}\n\n"
                "USER QUERY:\n"
                "{query}\n\n"
                "TASK:\n"
                "Analyze this query and determine if you need to consult another agent.\n\n"
                "AVAILABLE AGENTS:\n"
                "- Healthcare Agent: Medical conditions, disabilities, health schemes\n"
                "- Procedure Agent: Step-by-step government procedures\n\n"
                "Return a JSON object with this schema:\n"
                '{{\n'
                '  "needs_consultation": true/false,\n'
                '  "target_agent": "healthcare" or "procedure" or null,\n'
                '  "consultation_query": "specific question for that agent",\n'
                '  "reason": "why you need this consultation",\n'
                '  "can_answer_now": true/false\n'
                '}}\n\n'
                "EXAMPLES:\n"
                'Query: "I was fired for my back pain. Can I sue?"\n'
                'Response: {{\n'
                '  "needs_consultation": true,\n'
                '  "target_agent": "healthcare",\n'
                '  "consultation_query": "Is back pain considered a protected disability under Indian law?",\n'
                '  "reason": "Need to verify if back pain qualifies as disability for wrongful termination case",\n'
                '  "can_answer_now": false\n'
                '}}\n\n'
                'Query: "What is the process to file a consumer complaint?"\n'
                'Response: {{\n'
                '  "needs_consultation": true,\n'
                '  "target_agent": "procedure",\n'
                '  "consultation_query": "What are the steps to file a consumer complaint?",\n'
                '  "reason": "This is a procedural question, not a legal reasoning question",\n'
                '  "can_answer_now": false\n'
                '}}\n\n'
                'Query: "Can my landlord evict me without notice?"\n'
                'Response: {{\n'
                '  "needs_consultation": false,\n'
                '  "target_agent": null,\n'
                '  "consultation_query": null,\n'
                '  "reason": "This is a pure legal question I can answer directly",\n'
                '  "can_answer_now": true\n'
                '}}\n\n'
                "Return ONLY valid JSON, no other text."
            )
        )
        
        # Prompt for final synthesis (after consultation)
        self._synthesis_prompt = ChatPromptTemplate.from_template(
            (
                "You are a legal reasoning agent synthesizing information from multiple sources.\n\n"
                "USER PROFILE:\n"
                "{user_profile_summary}\n\n"
                "USER QUERY:\n"
                "{query}\n\n"
                "CONSULTATION RESPONSES:\n"
                "{consultation_responses}\n\n"
                "TASK:\n"
                "Synthesize a comprehensive legal answer using:\n"
                "1. Your legal expertise\n"
                "2. Information from consulted agents\n"
                "3. User's specific situation from their profile\n\n"
                "REQUIREMENTS:\n"
                "- Cite which agent provided which information\n"
                "- Provide actionable legal guidance\n"
                "- Reference user's specific situation (e.g., 'Based on your back pain...')\n"
                "- Be clear about limitations (not legal advice)\n\n"
                "Your comprehensive answer:"
            )
        )
        
        # Prompt for direct answer (no consultation needed)
        self._direct_prompt = ChatPromptTemplate.from_template(
            (
                "You are a legal reasoning agent.\n\n"
                "USER PROFILE:\n"
                "{user_profile_summary}\n\n"
                "USER QUERY:\n"
                "{query}\n\n"
                "TASK:\n"
                "Provide a comprehensive legal answer based on:\n"
                "1. Your legal expertise\n"
                "2. User's specific situation from their profile\n\n"
                "REQUIREMENTS:\n"
                "- Reference user's specific situation when relevant\n"
                "- Provide actionable legal guidance\n"
                "- Be clear about limitations (not legal advice)\n\n"
                "Your answer:"
            )
        )
    
    async def run(
        self,
        agent_input: CollaborativeAgentInput,
        state: CollaborativeState
    ) -> AgentDecision:
        """
        Execute legal reasoning with potential handoffs.
        """
        # Add thought: analyzing
        state.add_thought(
            agent=self.name,
            action="analyzing",
            reason="Evaluating legal query and determining if consultation needed"
        )
        
        # Get user profile summary
        profile_summary = self._format_profile(agent_input.user_profile)
        
        # Step 1: Analyze if consultation is needed
        analysis_chain = self._analysis_prompt | self._llm
        analysis_result = await analysis_chain.ainvoke({
            "user_profile_summary": profile_summary,
            "query": agent_input.query
        })
        
        # Parse analysis
        try:
            analysis_raw = getattr(analysis_result, "content", str(analysis_result))
            if "```json" in analysis_raw:
                analysis_raw = analysis_raw.split("```json")[1].split("```")[0].strip()
            elif "```" in analysis_raw:
                analysis_raw = analysis_raw.split("```")[1].split("```")[0].strip()
            
            analysis = json.loads(analysis_raw)
        except Exception as e:
            # Fallback: answer directly
            analysis = {"needs_consultation": False, "can_answer_now": True}
        
        # Step 2: Handle consultation if needed
        if analysis.get("needs_consultation") and not analysis.get("can_answer_now"):
            target_agent = analysis.get("target_agent")
            consultation_query = analysis.get("consultation_query")
            reason = analysis.get("reason")
            
            # Check if we already have response from this agent
            existing_response = agent_input.agent_responses.get(target_agent)
            
            if not existing_response:
                # Request handoff
                return AgentDecision(
                    decision_type="handoff",
                    target_agent=target_agent,
                    handoff_query=consultation_query,
                    handoff_reason=reason
                )
            else:
                # We have the consultation response, synthesize final answer
                state.add_thought(
                    agent=self.name,
                    action="synthesizing",
                    reason=f"Combining legal analysis with {target_agent} insights"
                )
                
                consultation_text = f"{target_agent}: {existing_response}"
                
                synthesis_chain = self._synthesis_prompt | self._llm
                synthesis_result = await synthesis_chain.ainvoke({
                    "user_profile_summary": profile_summary,
                    "query": agent_input.query,
                    "consultation_responses": consultation_text
                })
                
                answer = getattr(synthesis_result, "content", str(synthesis_result))
                
                # Extract and update legal entities
                profile_updates = self._extract_legal_entities(
                    agent_input.query,
                    answer,
                    agent_input.user_profile
                )
                
                return AgentDecision(
                    decision_type="answer",
                    answer=answer,
                    profile_updates=profile_updates
                )
        
        # Step 3: Answer directly (no consultation needed)
        state.add_thought(
            agent=self.name,
            action="responding",
            reason="Providing direct legal analysis"
        )
        
        direct_chain = self._direct_prompt | self._llm
        direct_result = await direct_chain.ainvoke({
            "user_profile_summary": profile_summary,
            "query": agent_input.query
        })
        
        answer = getattr(direct_result, "content", str(direct_result))
        
        # Extract and update legal entities
        profile_updates = self._extract_legal_entities(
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
        
        if profile.legal_issues:
            parts.append(f"Legal Issues: {profile.get_legal_summary()}")
        
        return "\n".join(parts) if parts else "No profile information available."
    
    def _extract_legal_entities(
        self,
        query: str,
        answer: str,
        profile
    ) -> dict:
        """
        Extract legal entities from query/answer.
        
        This is a simple heuristic-based extraction.
        In production, use NER or LLM-based extraction.
        """
        updates = {}
        
        # Detect wrongful termination
        if any(word in query.lower() for word in ["fired", "terminated", "dismissed"]):
            if "sue" in query.lower() or "legal" in query.lower():
                updates["legal_issues"] = {
                    "wrongful_termination": LegalIssue(
                        issue_type="wrongful_termination",
                        parties_involved=[profile.employment.company] if profile.employment and profile.employment.company else [],
                        status="investigating"
                    ).dict()
                }
        
        return updates
