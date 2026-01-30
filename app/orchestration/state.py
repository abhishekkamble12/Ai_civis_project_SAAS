"""
Collaborative Multi-Agent State Definition

This module defines the state for a true agentic system with:
1. Thought traces for visible reasoning
2. Structured user profiles (entity graph)
3. Agent-to-agent handoff capabilities
4. RAG context management for retrieval-augmented generation
"""
from __future__ import annotations

from typing import Any, Dict, List, Literal, Optional
from datetime import datetime

from langchain_core.messages import BaseMessage
from pydantic import BaseModel, Field


# ============================================================================
# RAG CONTEXT MANAGEMENT
# ============================================================================

class RAGContext(BaseModel):
    """
    Structured RAG context for managing retrieved information across agents.
    
    This ensures retrieved context is properly bounded, deduplicated,
    and accessible to downstream agents without overwhelming the context window.
    """
    retrieved_chunks: List[Dict[str, Any]] = Field(
        default_factory=list,
        description="Retrieved document chunks with metadata"
    )
    citations: List[str] = Field(
        default_factory=list,
        description="Citation strings for retrieved chunks"
    )
    retrieval_query: Optional[str] = None
    retrieval_timestamp: Optional[datetime] = None
    total_context_length: int = 0
    
    def add_retrieved_chunk(
        self,
        content: str,
        source: str,
        chunk_id: str,
        relevance_score: float,
        metadata: Optional[Dict[str, Any]] = None
    ) -> None:
        """Add a retrieved chunk with deduplication."""
        # Check for duplicates
        for existing in self.retrieved_chunks:
            if existing["chunk_id"] == chunk_id:
                return  # Already exists
        
        chunk_data = {
            "content": content,
            "source": source,
            "chunk_id": chunk_id,
            "relevance_score": relevance_score,
            "metadata": metadata or {}
        }
        
        self.retrieved_chunks.append(chunk_data)
        self.total_context_length += len(content)
    
    def get_context_summary(self) -> str:
        """Get a summary of retrieved context for agents."""
        if not self.retrieved_chunks:
            return "No retrieved context available."
        
        sources = set(chunk["source"] for chunk in self.retrieved_chunks)
        return (
            f"Retrieved {len(self.retrieved_chunks)} chunks from {len(sources)} sources. "
            f"Total context: {self.total_context_length} characters."
        )
    
    def get_bounded_context(self, max_length: int = 4000) -> str:
        """Get retrieved context bounded by length limit."""
        if not self.retrieved_chunks:
            return ""
        
        context_parts = []
        current_length = 0
        
        # Sort by relevance score
        sorted_chunks = sorted(
            self.retrieved_chunks,
            key=lambda x: x["relevance_score"],
            reverse=True
        )
        
        for i, chunk in enumerate(sorted_chunks):
            content = chunk["content"]
            if current_length + len(content) > max_length:
                break
            
            citation_id = f"[{i+1}]"
            context_parts.append(f"{citation_id} {content}")
            current_length += len(content)
        
        return "\n\n".join(context_parts)
    
    def clear(self) -> None:
        """Clear all retrieved context."""
        self.retrieved_chunks.clear()
        self.citations.clear()
        self.retrieval_query = None
        self.retrieval_timestamp = None
        self.total_context_length = 0


# ============================================================================
# UPGRADE 3: Semantic Memory - Entity Graph
# ============================================================================

class MedicalCondition(BaseModel):
    """Structured medical condition entity."""
    name: str
    severity: Optional[str] = None  # "mild" | "moderate" | "severe"
    is_disability: Optional[bool] = None
    first_mentioned: datetime = Field(default_factory=datetime.now)
    last_updated: datetime = Field(default_factory=datetime.now)


class EmploymentStatus(BaseModel):
    """Structured employment entity."""
    status: Literal["employed", "unemployed", "fired", "resigned", "retired"]
    company: Optional[str] = None
    reason: Optional[str] = None  # e.g., "back pain", "performance"
    date: Optional[str] = None
    last_updated: datetime = Field(default_factory=datetime.now)


class LegalIssue(BaseModel):
    """Structured legal issue entity."""
    issue_type: str  # e.g., "wrongful termination", "discrimination"
    parties_involved: List[str] = Field(default_factory=list)
    status: Optional[str] = None  # "investigating" | "resolved" | "pending"
    last_updated: datetime = Field(default_factory=datetime.now)


class UserProfile(BaseModel):
    """
    Structured user profile - The Entity Graph.
    
    This replaces string-based memory with semantic entities.
    Agents can query specific fields instead of parsing chat logs.
    """
    user_id: str
    name: Optional[str] = None
    
    # Medical entities
    medical_conditions: Dict[str, MedicalCondition] = Field(default_factory=dict)
    
    # Employment entities
    employment: Optional[EmploymentStatus] = None
    
    # Legal entities
    legal_issues: Dict[str, LegalIssue] = Field(default_factory=dict)
    
    # Demographics
    age: Optional[int] = None
    location: Optional[str] = None
    
    # Preferences
    language: str = "English"
    technical_level: str = "intermediate"
    
    # Metadata
    created_at: datetime = Field(default_factory=datetime.now)
    last_updated: datetime = Field(default_factory=datetime.now)
    
    def get_medical_summary(self) -> str:
        """Get human-readable medical summary."""
        if not self.medical_conditions:
            return "No medical conditions recorded."
        
        conditions = []
        for name, condition in self.medical_conditions.items():
            severity = f" ({condition.severity})" if condition.severity else ""
            disability = " [protected disability]" if condition.is_disability else ""
            conditions.append(f"- {name}{severity}{disability}")
        
        return "\n".join(conditions)
    
    def get_employment_summary(self) -> str:
        """Get human-readable employment summary."""
        if not self.employment:
            return "No employment information recorded."
        
        status = self.employment.status
        company = f" at {self.employment.company}" if self.employment.company else ""
        reason = f" (reason: {self.employment.reason})" if self.employment.reason else ""
        
        return f"Status: {status}{company}{reason}"
    
    def get_legal_summary(self) -> str:
        """Get human-readable legal summary."""
        if not self.legal_issues:
            return "No legal issues recorded."
        
        issues = []
        for issue_type, issue in self.legal_issues.items():
            status = f" [{issue.status}]" if issue.status else ""
            issues.append(f"- {issue_type}{status}")
        
        return "\n".join(issues)


# ============================================================================
# UPGRADE 2: God Mode Observability - Thought Trace
# ============================================================================

class ThoughtStep(BaseModel):
    """
    A single step in the agent's reasoning process.
    
    This makes collaboration visible to users.
    """
    step_number: int
    agent: str  # Which agent is thinking
    action: Literal["analyzing", "consulting", "synthesizing", "responding", "retrieving"]
    target_agent: Optional[str] = None  # If consulting another agent
    reason: str  # Why this action is needed
    timestamp: datetime = Field(default_factory=datetime.now)
    
    def to_display(self) -> str:
        """Format for frontend display."""
        if self.action == "consulting":
            return f"💭 {self.agent} → Consulting {self.target_agent}: {self.reason}"
        elif self.action == "analyzing":
            return f"🔍 {self.agent} → Analyzing: {self.reason}"
        elif self.action == "synthesizing":
            return f"🧠 {self.agent} → Synthesizing: {self.reason}"
        elif self.action == "retrieving":
            return f"📚 {self.agent} → Retrieving: {self.reason}"
        else:
            return f"✅ {self.agent} → {self.reason}"


# ============================================================================
# UPGRADE 1: Collaborative Handoff - Agent Commands
# ============================================================================

class AgentHandoff(BaseModel):
    """
    Command for agent-to-agent handoff.
    
    This enables true collaboration without returning to user.
    """
    from_agent: str
    to_agent: str
    query: str  # Specific question for the target agent
    context: str  # Why this handoff is needed
    return_to_sender: bool = True  # Should response come back to sender?


class CollaborativeState(BaseModel):
    """
    Enhanced state for collaborative multi-agent system with RAG support.
    
    Key upgrades:
    1. thought_trace: Visible reasoning for users
    2. user_profile: Structured entity graph (not strings)
    3. pending_handoffs: Agent-to-agent communication queue
    4. rag_context: Managed retrieval context across agents
    """
    
    # Standard LangGraph fields
    messages: List[BaseMessage] = Field(default_factory=list)
    
    # UPGRADE 2: Thought Trace (God Mode Observability)
    thought_trace: List[ThoughtStep] = Field(
        default_factory=list,
        description="Visible reasoning trace showing agent collaboration"
    )
    
    # UPGRADE 3: Structured User Profile (Entity Graph)
    user_profile: UserProfile
    
    # UPGRADE 1: Collaborative Handoff
    pending_handoffs: List[AgentHandoff] = Field(
        default_factory=list,
        description="Queue of agent-to-agent handoffs"
    )
    current_agent: Optional[str] = None
    handoff_responses: Dict[str, str] = Field(
        default_factory=dict,
        description="Responses from consulted agents"
    )
    
    # NEW: RAG Context Management
    rag_context: RAGContext = Field(
        default_factory=RAGContext,
        description="Retrieved context from RAG system"
    )
    
    # Language and translation
    user_language: str = "English"
    
    # Orchestration
    next_agent: Optional[str] = None
    final_response: Optional[str] = None
    
    # Session
    session_id: str
    
    # Context
    shared_context: str = ""
    agent_results: Dict[str, str] = Field(default_factory=dict)
    
    # Reflection (from existing system)
    _reflection_evaluation: Optional[Dict[str, Any]] = None
    _reflection_critique: Optional[str] = None
    _reflection_improvements: Optional[List[str]] = None
    _reflection_count: int = 0
    
    class Config:
        arbitrary_types_allowed = True
    
    def add_thought(
        self,
        agent: str,
        action: Literal["analyzing", "consulting", "synthesizing", "responding", "retrieving"],
        reason: str,
        target_agent: Optional[str] = None
    ) -> None:
        """Add a thought step to the trace."""
        step = ThoughtStep(
            step_number=len(self.thought_trace) + 1,
            agent=agent,
            action=action,
            target_agent=target_agent,
            reason=reason
        )
        self.thought_trace.append(step)
    
    def request_handoff(
        self,
        from_agent: str,
        to_agent: str,
        query: str,
        context: str
    ) -> None:
        """Request a handoff to another agent."""
        handoff = AgentHandoff(
            from_agent=from_agent,
            to_agent=to_agent,
            query=query,
            context=context
        )
        self.pending_handoffs.append(handoff)
        
        # Add to thought trace
        self.add_thought(
            agent=from_agent,
            action="consulting",
            reason=context,
            target_agent=to_agent
        )
    
    def get_handoff_response(self, from_agent: str, to_agent: str) -> Optional[str]:
        """Get response from a consulted agent."""
        key = f"{from_agent}→{to_agent}"
        return self.handoff_responses.get(key)
    
    def store_handoff_response(
        self,
        from_agent: str,
        to_agent: str,
        response: str
    ) -> None:
        """Store response from a consulted agent."""
        key = f"{from_agent}→{to_agent}"
        self.handoff_responses[key] = response
    
    def get_all_context_for_agent(self, max_rag_length: int = 4000) -> str:
        """
        Get comprehensive context for an agent including RAG context.
        
        This method provides agents with:
        1. Retrieved RAG context (bounded)
        2. Shared context from other agents
        3. Handoff responses
        
        Args:
            max_rag_length: Maximum length for RAG context
            
        Returns:
            Formatted context string
        """
        context_parts = []
        
        # Add RAG context if available
        rag_context = self.rag_context.get_bounded_context(max_rag_length)
        if rag_context:
            context_parts.append("=== RETRIEVED KNOWLEDGE ===")
            context_parts.append(rag_context)
            context_parts.append("=== END RETRIEVED KNOWLEDGE ===")
        
        # Add shared context
        if self.shared_context:
            context_parts.append("=== SHARED CONTEXT ===")
            context_parts.append(self.shared_context)
            context_parts.append("=== END SHARED CONTEXT ===")
        
        # Add handoff responses
        if self.handoff_responses:
            context_parts.append("=== AGENT CONSULTATIONS ===")
            for key, response in self.handoff_responses.items():
                context_parts.append(f"{key}: {response}")
            context_parts.append("=== END CONSULTATIONS ===")
        
        return "\n\n".join(context_parts) if context_parts else ""


# ============================================================================
# Legacy TypedDict for backward compatibility
# ============================================================================

from typing import TypedDict


class UserStaticContext(TypedDict, total=False):
    """Static, profile-like information about the user."""
    name: str
    role: str
    technical_level: str


class UserContext(TypedDict):
    """Legacy user context for backward compatibility."""
    user_id: str
    static_context: UserStaticContext
    episodic_memory: List[str]


class SupervisorState(TypedDict):
    """
    Legacy state definition for backward compatibility.
    
    New code should use CollaborativeState instead.
    """
    messages: List[BaseMessage]
    user_context: UserContext
    user_language: str
    next_agent: Optional[str]
    pending_agents: List[str]
    final_response: Optional[str]
    session_id: str
    shared_context: str
    agent_results: Dict[str, str]
    task_type: str
