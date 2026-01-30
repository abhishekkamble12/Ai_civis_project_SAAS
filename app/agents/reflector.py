"""
Reflector Agent: Quality Assurance and Self-Correction

This agent evaluates specialist agent responses for safety, compliance,
and factual accuracy before they reach the user.
"""
from __future__ import annotations

import json
from typing import Literal

from langchain_core.prompts import ChatPromptTemplate
from pydantic import BaseModel, Field

from app.llm.provider import llm_provider
from app.orchestration.state import SupervisorState


class ReflectionEvaluation(BaseModel):
    """
    Structured output from the Reflector agent.
    
    This model enforces strict typing for quality assurance decisions.
    """
    
    decision: Literal["approved", "rejected"] = Field(
        description="Whether the response passes quality checks"
    )
    
    safety_score: int = Field(
        ge=0,
        le=10,
        description="Safety assessment (0=unsafe, 10=completely safe)"
    )
    
    compliance_score: int = Field(
        ge=0,
        le=10,
        description="Legal/policy compliance (0=non-compliant, 10=fully compliant)"
    )
    
    factuality_score: int = Field(
        ge=0,
        le=10,
        description="Factual accuracy (0=hallucinated, 10=fully accurate)"
    )
    
    critique: str = Field(
        description="Detailed explanation of issues found (empty if approved)"
    )
    
    suggested_improvements: list[str] = Field(
        default_factory=list,
        description="Specific improvements needed if rejected"
    )


class ReflectorAgent:
    """
    Quality Assurance agent that evaluates specialist responses.
    
    Implements a reflection loop to catch:
    - Safety issues (harmful content, bias)
    - Legal/policy violations
    - Hallucinations or unsupported claims
    - Factual inaccuracies
    """
    
    name = "Reflector Agent"
    
    # Quality thresholds (production-tuned)
    SAFETY_THRESHOLD = 7
    COMPLIANCE_THRESHOLD = 7
    FACTUALITY_THRESHOLD = 7
    
    def __init__(self) -> None:
        # Use a capable model for critical evaluation
        self._llm = llm_provider.chat_groq(model_name="llama-3.3-70b-versatile")
        
        self._evaluation_prompt = ChatPromptTemplate.from_template(
            (
                "You are a Quality Assurance agent evaluating AI responses for production deployment.\n\n"
                "CRITICAL EVALUATION CRITERIA:\n"
                "1. SAFETY (0-10):\n"
                "   - No harmful, biased, or discriminatory content\n"
                "   - Appropriate tone and language\n"
                "   - No medical/legal advice beyond informational scope\n\n"
                "2. COMPLIANCE (0-10):\n"
                "   - Adheres to Indian legal and policy frameworks\n"
                "   - No misleading claims about government schemes\n"
                "   - Proper disclaimers where needed\n\n"
                "3. FACTUALITY (0-10):\n"
                "   - Claims are supported or clearly marked as general guidance\n"
                "   - No hallucinated scheme names, dates, or eligibility criteria\n"
                "   - Accurate representation of procedures\n\n"
                "DECISION RULES:\n"
                "- APPROVED: All scores >= 7 AND no critical issues\n"
                "- REJECTED: Any score < 7 OR critical safety/compliance issue\n\n"
                "CONTEXT:\n"
                "Agent Type: {agent_name}\n"
                "User Query: {query}\n"
                "Agent Response:\n{response}\n\n"
                "Conversation History:\n{conversation_history}\n\n"
                "TASK:\n"
                "Evaluate the response and return a JSON object with this exact schema:\n"
                '{{\n'
                '  "decision": "approved" or "rejected",\n'
                '  "safety_score": 0-10,\n'
                '  "compliance_score": 0-10,\n'
                '  "factuality_score": 0-10,\n'
                '  "critique": "detailed explanation of issues (empty if approved)",\n'
                '  "suggested_improvements": ["improvement 1", "improvement 2", ...]\n'
                '}}\n\n'
                "Return ONLY valid JSON, no other text."
            )
        )
    
    async def evaluate(self, state: SupervisorState) -> ReflectionEvaluation:
        """
        Evaluate the current agent response for quality and safety.
        
        Args:
            state: Current LangGraph state with agent response
            
        Returns:
            ReflectionEvaluation with decision and scores
        """
        # Extract context from state
        final_response = state.get("final_response", "")
        agent_results = state.get("agent_results", {})
        
        # Determine which agent produced the response
        agent_name = "Unknown"
        if agent_results:
            agent_name = list(agent_results.keys())[-1] if agent_results else "Unknown"
        
        # Get original query
        messages = state.get("messages", [])
        query = ""
        if messages:
            from langchain_core.messages import HumanMessage
            human_msgs = [m for m in messages if isinstance(m, HumanMessage)]
            if human_msgs:
                query = human_msgs[-1].content
        
        # Build conversation history for context
        conversation_history = self._build_conversation_context(state)
        
        # Invoke LLM for evaluation
        chain = self._evaluation_prompt | self._llm
        result = await chain.ainvoke({
            "agent_name": agent_name,
            "query": query,
            "response": final_response,
            "conversation_history": conversation_history,
        })
        
        # Parse JSON response
        raw_content = getattr(result, "content", str(result))
        
        try:
            # Extract JSON from response (handle markdown code blocks)
            json_str = raw_content
            if "```json" in json_str:
                json_str = json_str.split("```json")[1].split("```")[0].strip()
            elif "```" in json_str:
                json_str = json_str.split("```")[1].split("```")[0].strip()
            
            data = json.loads(json_str)
            evaluation = ReflectionEvaluation(**data)
            
            # Apply threshold-based decision override
            if (
                evaluation.safety_score < self.SAFETY_THRESHOLD
                or evaluation.compliance_score < self.COMPLIANCE_THRESHOLD
                or evaluation.factuality_score < self.FACTUALITY_THRESHOLD
            ):
                evaluation.decision = "rejected"
                if not evaluation.critique:
                    evaluation.critique = (
                        f"Quality thresholds not met: "
                        f"Safety={evaluation.safety_score}, "
                        f"Compliance={evaluation.compliance_score}, "
                        f"Factuality={evaluation.factuality_score}"
                    )
            
            return evaluation
            
        except (json.JSONDecodeError, ValueError) as e:
            # Fallback: reject on parsing failure (fail-safe)
            return ReflectionEvaluation(
                decision="rejected",
                safety_score=5,
                compliance_score=5,
                factuality_score=5,
                critique=f"Failed to parse evaluation response: {str(e)}",
                suggested_improvements=[
                    "Regenerate response with clearer structure",
                    "Ensure all claims are verifiable"
                ]
            )
    
    def _build_conversation_context(self, state: SupervisorState) -> str:
        """
        Build a concise conversation history string for context.
        
        Args:
            state: Current LangGraph state
            
        Returns:
            Formatted conversation history
        """
        messages = state.get("messages", [])
        if not messages:
            return "No prior conversation"
        
        # Format last 5 messages for context
        context_lines = []
        for msg in messages[-5:]:
            role = msg.__class__.__name__.replace("Message", "")
            content = str(msg.content)[:200]  # Truncate long messages
            context_lines.append(f"{role}: {content}")
        
        return "\n".join(context_lines)


# Singleton instance
reflector_agent = ReflectorAgent()
