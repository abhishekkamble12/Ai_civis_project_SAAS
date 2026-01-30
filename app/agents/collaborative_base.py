"""
Collaborative Agent Base Classes

This module defines the new agent interface for collaborative multi-agent systems.
"""
from __future__ import annotations

from abc import ABC, abstractmethod
from dataclasses import dataclass
from typing import Dict, List, Optional

from pydantic import BaseModel

from app.orchestration.state import CollaborativeState, UserProfile


@dataclass
class CollaborativeAgentInput:
    """
    Input for collaborative agents.
    
    Includes structured user profile instead of string context.
    """
    query: str
    session_id: str
    user_profile: UserProfile  # UPGRADE 3: Structured entities
    
    # Handoff context (if this agent was called by another agent)
    calling_agent: Optional[str] = None
    handoff_context: Optional[str] = None
    
    # Responses from other agents (if any)
    agent_responses: Dict[str, str] = None
    
    def __post_init__(self):
        if self.agent_responses is None:
            self.agent_responses = {}


class AgentDecision(BaseModel):
    """
    Decision made by an agent.
    
    Can be:
    - answer: Provide final answer to user
    - handoff: Consult another agent
    - update_profile: Update user profile entities
    """
    decision_type: str  # "answer" | "handoff" | "update_profile"
    
    # For "answer" decision
    answer: Optional[str] = None
    
    # For "handoff" decision
    target_agent: Optional[str] = None
    handoff_query: Optional[str] = None
    handoff_reason: Optional[str] = None
    
    # For "update_profile" decision
    profile_updates: Optional[Dict[str, any]] = None


class CollaborativeAgent(ABC):
    """
    Base class for collaborative agents.
    
    Key differences from old Agent:
    1. Can request handoffs to other agents
    2. Receives structured user profile (not strings)
    3. Can update user profile entities
    4. Returns AgentDecision (not just string)
    """
    
    name: str
    
    @abstractmethod
    async def run(
        self,
        agent_input: CollaborativeAgentInput,
        state: CollaborativeState
    ) -> AgentDecision:
        """
        Execute agent logic.
        
        Args:
            agent_input: Input with query and structured profile
            state: Full collaborative state (for handoffs)
            
        Returns:
            AgentDecision: What the agent wants to do next
        """
        pass
    
    def can_handle(self, query: str, user_profile: UserProfile) -> float:
        """
        Determine if this agent can handle the query.
        
        Returns:
            Confidence score 0.0-1.0
        """
        return 0.5  # Default: neutral
    
    def needs_consultation(
        self,
        query: str,
        user_profile: UserProfile
    ) -> Optional[tuple[str, str]]:
        """
        Determine if this agent needs to consult another agent.
        
        Returns:
            (target_agent, reason) or None
        """
        return None
