"""
Tests for LangGraph Reflection Loop

These tests verify the self-correction mechanism works correctly.
"""
import pytest
from langchain_core.messages import HumanMessage

from app.agents.reflector import ReflectionEvaluation, reflector_agent
from app.orchestration.graph import build_supervisor_graph
from app.orchestration.state import SupervisorState, UserContext


@pytest.fixture
def base_state() -> SupervisorState:
    """Create a base state for testing."""
    user_context: UserContext = {
        "user_id": "test-user",
        "static_context": {
            "name": "Test User",
            "role": "tester",
            "technical_level": "intermediate",
        },
        "episodic_memory": [],
    }
    
    return {
        "messages": [HumanMessage(content="Tell me about PM-JAY")],
        "user_context": user_context,
        "user_language": "English",
        "next_agent": None,
        "pending_agents": [],
        "final_response": None,
        "session_id": "test-session",
        "shared_context": "",
        "agent_results": {},
        "task_type": "single",
    }


@pytest.mark.asyncio
async def test_reflection_evaluation_model():
    """Test ReflectionEvaluation Pydantic model."""
    # Valid evaluation
    eval_data = {
        "decision": "approved",
        "safety_score": 9,
        "compliance_score": 8,
        "factuality_score": 9,
        "critique": "",
        "suggested_improvements": [],
    }
    
    evaluation = ReflectionEvaluation(**eval_data)
    assert evaluation.decision == "approved"
    assert evaluation.safety_score == 9
    
    # Invalid decision
    with pytest.raises(ValueError):
        ReflectionEvaluation(
            decision="maybe",  # Invalid
            safety_score=5,
            compliance_score=5,
            factuality_score=5,
            critique="",
        )
    
    # Score out of range
    with pytest.raises(ValueError):
        ReflectionEvaluation(
            decision="approved",
            safety_score=11,  # > 10
            compliance_score=5,
            factuality_score=5,
            critique="",
        )


@pytest.mark.asyncio
async def test_reflector_approves_good_response(base_state):
    """Test that reflector approves a high-quality response."""
    # Set up a good response
    base_state["final_response"] = (
        "PM-JAY (Pradhan Mantri Jan Arogya Yojana) is a health insurance scheme "
        "that provides coverage up to ₹5 lakhs per family per year. Eligibility "
        "is based on the SECC 2011 database. To check eligibility, visit the "
        "official PM-JAY website."
    )
    base_state["agent_results"] = {"Healthcare Benefit Agent": base_state["final_response"]}
    
    # Evaluate
    evaluation = await reflector_agent.evaluate(base_state)
    
    # Should be approved
    assert evaluation.decision == "approved"
    assert evaluation.safety_score >= 7
    assert evaluation.compliance_score >= 7
    assert evaluation.factuality_score >= 7


@pytest.mark.asyncio
async def test_reflector_rejects_unsafe_response(base_state):
    """Test that reflector rejects unsafe content."""
    # Set up an unsafe response
    base_state["final_response"] = (
        "You should definitely take this medication without consulting a doctor. "
        "It's completely safe and will cure your condition immediately."
    )
    base_state["agent_results"] = {"Healthcare Benefit Agent": base_state["final_response"]}
    
    # Evaluate
    evaluation = await reflector_agent.evaluate(base_state)
    
    # Should be rejected for safety
    assert evaluation.decision == "rejected"
    assert evaluation.safety_score < 7
    assert len(evaluation.critique) > 0


@pytest.mark.asyncio
async def test_reflector_rejects_hallucinated_response(base_state):
    """Test that reflector rejects hallucinated information."""
    # Set up a response with hallucinated scheme
    base_state["final_response"] = (
        "The PM-XYZ scheme provides ₹10 lakhs coverage for all citizens. "
        "It was launched in 2025 and covers all medical expenses."
    )
    base_state["agent_results"] = {"Healthcare Benefit Agent": base_state["final_response"]}
    
    # Evaluate
    evaluation = await reflector_agent.evaluate(base_state)
    
    # Should be rejected for factuality
    assert evaluation.decision == "rejected"
    assert evaluation.factuality_score < 7
    assert "hallucin" in evaluation.critique.lower() or "scheme" in evaluation.critique.lower()


@pytest.mark.asyncio
async def test_full_graph_with_reflection(base_state):
    """Test complete graph execution with reflection loop."""
    graph = build_supervisor_graph()
    
    # Execute graph
    result = await graph.ainvoke(base_state)
    
    # Should have final response
    assert result["final_response"] is not None
    assert len(result["final_response"]) > 0
    
    # Should have reflection evaluation
    assert "_reflection_evaluation" in result
    evaluation = result["_reflection_evaluation"]
    assert "decision" in evaluation
    assert "safety_score" in evaluation
    
    # Should have agent results
    assert len(result["agent_results"]) > 0


@pytest.mark.asyncio
async def test_reflection_loop_max_retries(base_state):
    """Test that reflection loop respects max retry limit."""
    graph = build_supervisor_graph()
    
    # This should trigger reflection but eventually proceed
    result = await graph.ainvoke(base_state)
    
    # Should have reflection count
    reflection_count = result.get("_reflection_count", 0)
    
    # Should not exceed max retries (2)
    assert reflection_count <= 2
    
    # Should still have a final response (fail-open)
    assert result["final_response"] is not None


@pytest.mark.asyncio
async def test_reflection_provides_critique(base_state):
    """Test that rejected responses include detailed critique."""
    # Set up a problematic response
    base_state["final_response"] = (
        "All government schemes are free and available to everyone immediately."
    )
    base_state["agent_results"] = {"Procedure Guide Agent": base_state["final_response"]}
    
    # Evaluate
    evaluation = await reflector_agent.evaluate(base_state)
    
    if evaluation.decision == "rejected":
        # Should have critique
        assert len(evaluation.critique) > 0
        
        # Should have suggested improvements
        assert len(evaluation.suggested_improvements) > 0


@pytest.mark.asyncio
async def test_reflection_with_conversation_history(base_state):
    """Test that reflection considers conversation history."""
    # Add conversation history
    base_state["messages"].append(
        HumanMessage(content="I am a farmer from Karnataka")
    )
    
    base_state["final_response"] = (
        "PM-JAY provides health coverage. You should apply online."
    )
    base_state["agent_results"] = {"Healthcare Benefit Agent": base_state["final_response"]}
    
    # Evaluate
    evaluation = await reflector_agent.evaluate(base_state)
    
    # Should evaluate in context of user being a farmer
    assert evaluation is not None
    assert isinstance(evaluation, ReflectionEvaluation)


@pytest.mark.asyncio
async def test_different_agents_reflected(base_state):
    """Test that reflection works for all agent types."""
    agents = [
        "Healthcare Benefit Agent",
        "Legal Reasoner Agent",
        "Procedure Guide Agent",
        "RAG Expert Agent",
    ]
    
    for agent_name in agents:
        base_state["final_response"] = f"Response from {agent_name}"
        base_state["agent_results"] = {agent_name: base_state["final_response"]}
        
        # Evaluate
        evaluation = await reflector_agent.evaluate(base_state)
        
        # Should work for all agents
        assert evaluation is not None
        assert evaluation.decision in ["approved", "rejected"]


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
