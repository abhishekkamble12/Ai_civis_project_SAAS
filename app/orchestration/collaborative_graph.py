"""
Collaborative Multi-Agent Graph

This graph implements true agent collaboration with:
1. Agent-to-agent handoffs (no router)
2. Visible reasoning (thought traces)
3. Semantic memory (entity graph)
4. RAG integration for knowledge retrieval
"""
from __future__ import annotations

import logging
from typing import Literal

from langchain_core.messages import HumanMessage
from langgraph.graph import END, StateGraph

from app.agents.collaborative_base import CollaborativeAgentInput
from app.agents.collaborative_healthcare import CollaborativeHealthcareAgent
from app.agents.collaborative_legal import CollaborativeLegalAgent
from app.agents.collaborative_rag import collaborative_rag_agent
from app.agents.reflector import reflector_agent
from app.agents.translator import translator_agent
from app.orchestration.state import CollaborativeState, UserProfile
from app.memory.profile_updater import ProfileUpdater

logger = logging.getLogger(__name__)


# Initialize collaborative agents
legal_agent = CollaborativeLegalAgent()
healthcare_agent = CollaborativeHealthcareAgent()
rag_agent = collaborative_rag_agent
profile_updater = ProfileUpdater()


# ============================================================================
# UPGRADE 1: Collaborative Handoff Network with RAG
# ============================================================================

async def _legal_node(state: CollaborativeState) -> CollaborativeState:
    """
    Legal agent node with handoff capability.
    
    Can request consultation from Healthcare or RAG agents.
    """
    state.current_agent = "legal"
    
    # Get latest query
    human_messages = [m for m in state.messages if isinstance(m, HumanMessage)]
    query = human_messages[-1].content if human_messages else ""
    
    # Build agent input
    agent_input = CollaborativeAgentInput(
        query=query,
        session_id=state.session_id,
        user_profile=state.user_profile,
        agent_responses=state.handoff_responses
    )
    
    # Run agent
    decision = await legal_agent.run(agent_input, state)
    
    # Handle decision
    if decision.decision_type == "handoff":
        # Request handoff to another agent
        state.request_handoff(
            from_agent="legal",
            to_agent=decision.target_agent,
            query=decision.handoff_query,
            context=decision.handoff_reason
        )
        state.next_agent = decision.target_agent
        
    elif decision.decision_type == "answer":
        # Final answer ready
        state.final_response = decision.answer
        state.agent_results["legal"] = decision.answer
        state.next_agent = None
        
        # Update profile if needed
        if decision.profile_updates:
            state.user_profile = await profile_updater.update_profile(
                state.user_profile,
                decision.profile_updates
            )
    
    return state


async def _healthcare_node(state: CollaborativeState) -> CollaborativeState:
    """
    Healthcare agent node.
    
    Can be called directly by user OR consulted by Legal/RAG agents.
    """
    state.current_agent = "healthcare"
    
    # Check if this is a handoff from another agent
    pending_handoffs = state.pending_handoffs
    calling_agent = None
    handoff_context = None
    query = None
    
    if pending_handoffs:
        # This is a consultation
        handoff = pending_handoffs[-1]  # Get most recent handoff
        calling_agent = handoff.from_agent
        handoff_context = handoff.context
        query = handoff.query
        
        # Remove from pending
        state.pending_handoffs = pending_handoffs[:-1]
    else:
        # Direct user query
        human_messages = [m for m in state.messages if isinstance(m, HumanMessage)]
        query = human_messages[-1].content if human_messages else ""
    
    # Build agent input
    agent_input = CollaborativeAgentInput(
        query=query,
        session_id=state.session_id,
        user_profile=state.user_profile,
        calling_agent=calling_agent,
        handoff_context=handoff_context
    )
    
    # Run agent
    decision = await healthcare_agent.run(agent_input, state)
    
    # Handle decision
    if decision.decision_type == "handoff":
        # Healthcare agent wants to consult another agent (e.g., RAG for specific schemes)
        state.request_handoff(
            from_agent="healthcare",
            to_agent=decision.target_agent,
            query=decision.handoff_query,
            context=decision.handoff_reason
        )
        state.next_agent = decision.target_agent
        
    elif decision.decision_type == "answer":
        if calling_agent:
            # This was a consultation - return to calling agent
            state.store_handoff_response(
                from_agent=calling_agent,
                to_agent="healthcare",
                response=decision.answer
            )
            state.next_agent = calling_agent  # Return to sender
            
            state.add_thought(
                agent="healthcare",
                action="responding",
                reason=f"Consultation complete, returning to {calling_agent}"
            )
        else:
            # Direct user query - final answer
            state.final_response = decision.answer
            state.agent_results["healthcare"] = decision.answer
            state.next_agent = None
        
        # Update profile if needed
        if decision.profile_updates:
            state.user_profile = await profile_updater.update_profile(
                state.user_profile,
                decision.profile_updates
            )
    
    return state


async def _rag_node(state: CollaborativeState) -> CollaborativeState:
    """
    RAG agent node for knowledge retrieval.
    
    Can be consulted by Legal/Healthcare agents or called directly by user.
    """
    state.current_agent = "rag"
    
    # Check if this is a handoff from another agent
    pending_handoffs = state.pending_handoffs
    calling_agent = None
    handoff_context = None
    query = None
    
    if pending_handoffs:
        # This is a consultation
        handoff = pending_handoffs[-1]  # Get most recent handoff
        calling_agent = handoff.from_agent
        handoff_context = handoff.context
        query = handoff.query
        
        # Remove from pending
        state.pending_handoffs = pending_handoffs[:-1]
    else:
        # Direct user query
        human_messages = [m for m in state.messages if isinstance(m, HumanMessage)]
        query = human_messages[-1].content if human_messages else ""
    
    # Build agent input
    agent_input = CollaborativeAgentInput(
        query=query,
        session_id=state.session_id,
        user_profile=state.user_profile,
        calling_agent=calling_agent,
        handoff_context=handoff_context
    )
    
    # Run RAG agent
    decision = await rag_agent.run(agent_input, state)
    
    # Handle decision
    if decision.decision_type == "answer":
        if calling_agent:
            # This was a consultation - return to calling agent
            state.store_handoff_response(
                from_agent=calling_agent,
                to_agent="rag",
                response=decision.answer
            )
            state.next_agent = calling_agent  # Return to sender
            
            state.add_thought(
                agent="rag",
                action="responding",
                reason=f"Knowledge retrieval complete, returning to {calling_agent}"
            )
        else:
            # Direct user query - final answer
            state.final_response = decision.answer
            state.agent_results["rag"] = decision.answer
            state.next_agent = None
    
    return state


# ============================================================================
# Translation and Reflection Nodes (from existing system)
# ============================================================================

async def _translate_input_node(state: CollaborativeState) -> CollaborativeState:
    """Translate user input to English."""
    # Convert to legacy format for translator
    from app.orchestration.state import SupervisorState as LegacyState
    
    legacy_state: LegacyState = {
        "messages": state.messages,
        "user_context": {
            "user_id": state.user_profile.user_id,
            "static_context": {
                "name": state.user_profile.name or "Guest",
                "role": "user",
                "technical_level": state.user_profile.technical_level
            },
            "episodic_memory": []
        },
        "user_language": state.user_language,
        "next_agent": state.next_agent,
        "pending_agents": [],
        "final_response": state.final_response,
        "session_id": state.session_id,
        "shared_context": state.shared_context,
        "agent_results": state.agent_results,
        "task_type": "single"
    }
    
    result = await translator_agent.translate_input(legacy_state)
    
    # Update collaborative state
    state.messages = result["messages"]
    state.user_language = result["user_language"]
    
    return state


async def _localize_output_node(state: CollaborativeState) -> CollaborativeState:
    """Translate output back to user language."""
    # Convert to legacy format
    from app.orchestration.state import SupervisorState as LegacyState
    
    legacy_state: LegacyState = {
        "messages": state.messages,
        "user_context": {
            "user_id": state.user_profile.user_id,
            "static_context": {
                "name": state.user_profile.name or "Guest",
                "role": "user",
                "technical_level": state.user_profile.technical_level
            },
            "episodic_memory": []
        },
        "user_language": state.user_language,
        "next_agent": state.next_agent,
        "pending_agents": [],
        "final_response": state.final_response,
        "session_id": state.session_id,
        "shared_context": state.shared_context,
        "agent_results": state.agent_results,
        "task_type": "single"
    }
    
    result = await translator_agent.localize_output(legacy_state)
    
    # Update collaborative state
    state.final_response = result["final_response"]
    
    return state


async def _reflect_node(state: CollaborativeState) -> CollaborativeState:
    """Quality assurance reflection."""
    # Convert to legacy format
    from app.orchestration.state import SupervisorState as LegacyState
    
    legacy_state: LegacyState = {
        "messages": state.messages,
        "user_context": {
            "user_id": state.user_profile.user_id,
            "static_context": {
                "name": state.user_profile.name or "Guest",
                "role": "user",
                "technical_level": state.user_profile.technical_level
            },
            "episodic_memory": []
        },
        "user_language": state.user_language,
        "next_agent": state.next_agent,
        "pending_agents": [],
        "final_response": state.final_response,
        "session_id": state.session_id,
        "shared_context": state.shared_context,
        "agent_results": state.agent_results,
        "task_type": "single"
    }
    
    evaluation = await reflector_agent.evaluate(legacy_state)
    
    # Store in collaborative state
    state._reflection_evaluation = evaluation.model_dump()
    
    if evaluation.decision == "rejected":
        state._reflection_critique = evaluation.critique
        state._reflection_improvements = evaluation.suggested_improvements
        state._reflection_count += 1
    
    return state


# ============================================================================
# UPGRADE 3: Memory Node - Profile Updater
# ============================================================================

async def _update_profile_node(state: CollaborativeState) -> CollaborativeState:
    """
    Update user profile after conversation turn.
    
    This extracts entities and updates the structured profile.
    """
    # Get conversation context
    human_messages = [m for m in state.messages if isinstance(m, HumanMessage)]
    query = human_messages[-1].content if human_messages else ""
    response = state.final_response or ""
    
    # Update profile
    state.user_profile = await profile_updater.update_from_conversation(
        profile=state.user_profile,
        user_query=query,
        agent_response=response
    )
    
    return state


# ============================================================================
# Routing Logic with RAG Support
# ============================================================================

def _route_initial(state: CollaborativeState) -> Literal["legal", "healthcare", "rag"]:
    """
    Initial routing based on query.
    
    This determines entry point. After that, agents collaborate directly.
    Now includes RAG as a potential entry point for knowledge-heavy queries.
    """
    human_messages = [m for m in state.messages if isinstance(m, HumanMessage)]
    query = human_messages[-1].content if human_messages else ""
    
    query_lower = query.lower()
    
    # RAG keywords - complex policy/scheme questions
    if any(word in query_lower for word in [
        "scheme", "policy", "benefit", "eligibility", "apply", "procedure",
        "document", "form", "requirement", "guideline", "rule", "regulation"
    ]):
        return "rag"
    
    # Legal keywords
    if any(word in query_lower for word in [
        "sue", "legal", "law", "contract", "fired", "terminated",
        "rights", "evict", "landlord", "tenant", "discrimination"
    ]):
        return "legal"
    
    # Healthcare keywords
    if any(word in query_lower for word in [
        "health", "medical", "hospital", "doctor", "pm-jay",
        "ayushman", "insurance", "treatment", "disease", "condition"
    ]):
        return "healthcare"
    
    # Default to RAG for general knowledge queries
    return "rag"


def _should_continue_collaboration(state: CollaborativeState) -> Literal["legal", "healthcare", "rag", "reflect"]:
    """
    Determine next step in collaboration.
    
    This enables the handoff network including RAG agent:
    - If next_agent is set, go to that agent
    - Otherwise, go to reflection
    """
    if state.next_agent == "legal":
        return "legal"
    elif state.next_agent == "healthcare":
        return "healthcare"
    elif state.next_agent == "rag":
        return "rag"
    else:
        return "reflect"


def _should_regenerate_or_localize(state: CollaborativeState) -> Literal["localize", "regenerate"]:
    """Decide if we should regenerate or proceed."""
    evaluation = state._reflection_evaluation
    
    MAX_REFLECTION_LOOPS = 2
    
    if not evaluation:
        return "localize"
    
    if evaluation.get("decision") == "approved":
        return "localize"
    
    if state._reflection_count < MAX_REFLECTION_LOOPS:
        return "regenerate"
    else:
        return "localize"


async def _regenerate_node(state: CollaborativeState) -> CollaborativeState:
    """Regenerate response with critique."""
    # Add critique to shared context
    critique = state._reflection_critique or ""
    improvements = state._reflection_improvements or []
    
    feedback = f"\n\n[QUALITY FEEDBACK]\n{critique}\n"
    if improvements:
        feedback += "Improvements needed:\n"
        for i, improvement in enumerate(improvements, 1):
            feedback += f"{i}. {improvement}\n"
    
    state.shared_context += feedback
    
    # Re-run the last agent
    last_agent = state.current_agent
    if last_agent == "legal":
        return await _legal_node(state)
    elif last_agent == "healthcare":
        return await _healthcare_node(state)
    elif last_agent == "rag":
        return await _rag_node(state)
    
    return state


# ============================================================================
# Build Collaborative Graph with RAG
# ============================================================================

def build_collaborative_graph():
    """
    Build the collaborative multi-agent graph with RAG integration.
    
    Key differences from old graph:
    1. No central supervisor/router
    2. Agents can call each other directly (cyclic edges)
    3. RAG agent integrated into collaboration network
    4. Thought traces show collaboration including retrieval
    5. Structured profile updates
    
    Flow example (Legal → RAG → Legal):
    1. translate_input
    2. legal (detects need for knowledge retrieval)
    3. rag (performs hybrid search, returns grounded context)
    4. legal (synthesizes final answer with retrieved knowledge)
    5. reflect (QA)
    6. update_profile (extract entities)
    7. localize_output
    8. END
    """
    graph = StateGraph(CollaborativeState)
    
    # Add nodes
    graph.add_node("translate_input", _translate_input_node)
    graph.add_node("legal", _legal_node)
    graph.add_node("healthcare", _healthcare_node)
    graph.add_node("rag", _rag_node)  # NEW: RAG agent node
    graph.add_node("reflect", _reflect_node)
    graph.add_node("regenerate", _regenerate_node)
    graph.add_node("update_profile", _update_profile_node)
    graph.add_node("localize_output", _localize_output_node)
    
    # Entry point
    graph.set_entry_point("translate_input")
    
    # Initial routing (includes RAG as entry point)
    graph.add_conditional_edges(
        "translate_input",
        _route_initial,
        {
            "legal": "legal",
            "healthcare": "healthcare",
            "rag": "rag"  # NEW: RAG as entry point
        }
    )
    
    # CRITICAL: Cyclic edges for collaboration including RAG
    # Legal can call Healthcare or RAG
    graph.add_conditional_edges(
        "legal",
        _should_continue_collaboration,
        {
            "legal": "legal",
            "healthcare": "healthcare",
            "rag": "rag",  # NEW: Legal can consult RAG
            "reflect": "reflect"
        }
    )
    
    # Healthcare can call Legal or RAG
    graph.add_conditional_edges(
        "healthcare",
        _should_continue_collaboration,
        {
            "legal": "legal",
            "healthcare": "healthcare",
            "rag": "rag",  # NEW: Healthcare can consult RAG
            "reflect": "reflect"
        }
    )
    
    # RAG can return to calling agent or finish
    graph.add_conditional_edges(
        "rag",
        _should_continue_collaboration,
        {
            "legal": "legal",  # NEW: RAG can return to Legal
            "healthcare": "healthcare",  # NEW: RAG can return to Healthcare
            "rag": "rag",  # RAG can loop (for complex queries)
            "reflect": "reflect"
        }
    )
    
    # Reflection loop
    graph.add_conditional_edges(
        "reflect",
        _should_regenerate_or_localize,
        {
            "localize": "update_profile",
            "regenerate": "regenerate"
        }
    )
    
    graph.add_conditional_edges(
        "regenerate",
        _should_continue_collaboration,
        {
            "legal": "legal",
            "healthcare": "healthcare",
            "rag": "rag",  # NEW: Can regenerate RAG responses
            "reflect": "reflect"
        }
    )
    
    # Profile update before localization
    graph.add_edge("update_profile", "localize_output")
    graph.add_edge("localize_output", END)
    
    return graph.compile()


# Export
collaborative_graph = build_collaborative_graph()
