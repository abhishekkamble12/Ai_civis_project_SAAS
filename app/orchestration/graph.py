from __future__ import annotations

from langchain_core.messages import HumanMessage
from langgraph.graph import END, StateGraph

from app.agents.reflector import reflector_agent
from app.agents.supervisor import SupervisorAgent
from app.agents.translator import translator_agent
from app.orchestration.state import SupervisorState


supervisor = SupervisorAgent()


async def _translate_input_node(state: SupervisorState) -> SupervisorState:
    """
    Entry-point node: detect user language and translate input to English.
    """
    return await translator_agent.translate_input(state)


async def _route_node(state: SupervisorState) -> SupervisorState:
    """LangGraph node: choose next agent based on latest (English) user message."""
    human_messages = [m for m in state["messages"] if isinstance(m, HumanMessage)]
    query = human_messages[-1].content if human_messages else ""
    return await supervisor.route(state, query)


async def _agent_node(state: SupervisorState) -> SupervisorState:
    """LangGraph node: run the selected agent."""
    human_messages = [m for m in state["messages"] if isinstance(m, HumanMessage)]
    query = human_messages[-1].content if human_messages else ""
    return await supervisor.run_next_agent(state, query)


async def _localize_output_node(state: SupervisorState) -> SupervisorState:
    """
    Final node: translate the final English response back to the user's language.
    """
    return await translator_agent.localize_output(state)


async def _reflect_node(state: SupervisorState) -> SupervisorState:
    """
    Quality Assurance node: evaluate agent response for safety, compliance, and accuracy.
    
    This node implements the reflection loop for self-correction.
    """
    evaluation = await reflector_agent.evaluate(state)
    
    # Store evaluation in state for debugging/logging
    state["_reflection_evaluation"] = evaluation.model_dump()  # type: ignore
    
    if evaluation.decision == "rejected":
        # Store critique for agent to use in regeneration
        state["_reflection_critique"] = evaluation.critique
        state["_reflection_improvements"] = evaluation.suggested_improvements
        
        # Increment reflection counter to prevent infinite loops
        reflection_count = state.get("_reflection_count", 0)  # type: ignore
        state["_reflection_count"] = reflection_count + 1  # type: ignore
    
    return state


def _should_continue(state: SupervisorState) -> str:
    """Conditional edge: continue to agent or finish (localize output)."""
    if state.get("next_agent"):
        return "agent"
    return "end"


def _should_reflect_or_end(state: SupervisorState) -> str:
    """
    Conditional edge after agent execution: route to reflection or directly to localization.
    
    Routes to reflection for quality assurance before finalizing response.
    """
    # Always reflect after agent execution (quality gate)
    return "reflect"


def _should_regenerate_or_localize(state: SupervisorState) -> str:
    """
    Conditional edge after reflection: approve and localize, or reject and regenerate.
    
    Decision logic:
    - If approved: proceed to localization
    - If rejected AND under max retries: regenerate with critique
    - If rejected AND max retries exceeded: proceed anyway (fail-open for availability)
    """
    evaluation = state.get("_reflection_evaluation")  # type: ignore
    reflection_count = state.get("_reflection_count", 0)  # type: ignore
    
    MAX_REFLECTION_LOOPS = 2  # Production limit to prevent infinite loops
    
    if not evaluation:
        # No evaluation found, proceed (fail-open)
        return "localize"
    
    if evaluation.get("decision") == "approved":
        return "localize"
    
    # Rejected: check if we should retry
    if reflection_count < MAX_REFLECTION_LOOPS:
        # Regenerate with critique
        return "regenerate"
    else:
        # Max retries exceeded, proceed with current response (fail-open)
        # In production, log this for monitoring
        return "localize"


async def _regenerate_node(state: SupervisorState) -> SupervisorState:
    """
    Regeneration node: re-invoke the agent with reflection critique.
    
    This node provides the agent with specific feedback to improve its response.
    """
    # Get the agent that produced the response
    agent_results = state.get("agent_results", {})
    if not agent_results:
        # No agent to regenerate, proceed
        return state
    
    last_agent_name = list(agent_results.keys())[-1]
    
    # Map agent names to keys
    agent_key_map = {
        "Healthcare Benefit Agent": "healthcare",
        "Legal Reasoner Agent": "legal",
        "Procedure Guide Agent": "procedure",
        "RAG Expert Agent": "rag_expert",
    }
    
    agent_key = agent_key_map.get(last_agent_name)
    if not agent_key:
        # Unknown agent, cannot regenerate
        return state
    
    # Set next_agent to trigger regeneration
    state["next_agent"] = agent_key
    
    # Append critique to shared_context for agent to see
    critique = state.get("_reflection_critique", "")  # type: ignore
    improvements = state.get("_reflection_improvements", [])  # type: ignore
    
    feedback = f"\n\n[QUALITY FEEDBACK - Please address these issues]\n{critique}\n"
    if improvements:
        feedback += "Suggested improvements:\n"
        for i, improvement in enumerate(improvements, 1):
            feedback += f"{i}. {improvement}\n"
    
    current_context = state.get("shared_context", "")
    state["shared_context"] = current_context + feedback
    
    # Re-run the agent node
    human_messages = [m for m in state["messages"] if isinstance(m, HumanMessage)]
    query = human_messages[-1].content if human_messages else ""
    
    return await supervisor.run_next_agent(state, query)


def build_supervisor_graph():
    """
    Construct the LangGraph app with reflection loop for self-correction.
    
    Graph Flow:
    1. translate_input: Detect and translate user input to English
    2. route: Supervisor selects appropriate specialist agent
    3. agent: Execute specialist agent
    4. reflect: Quality assurance evaluation
    5. Conditional:
       - If approved: localize_output → END
       - If rejected (< max retries): regenerate → reflect (loop)
       - If rejected (max retries): localize_output → END (fail-open)
    """
    graph = StateGraph(SupervisorState)
    
    # Add all nodes
    graph.add_node("translate_input", _translate_input_node)
    graph.add_node("route", _route_node)
    graph.add_node("agent", _agent_node)
    graph.add_node("reflect", _reflect_node)
    graph.add_node("regenerate", _regenerate_node)
    graph.add_node("localize_output", _localize_output_node)

    # Entry: translate user input into English before routing
    graph.set_entry_point("translate_input")
    graph.add_edge("translate_input", "route")

    # After routing, either go to agent or directly to localization/end
    graph.add_conditional_edges(
        "route",
        _should_continue,
        {
            "agent": "agent",
            "end": "localize_output",
        },
    )

    # After agent execution, always go to reflection for QA
    graph.add_conditional_edges(
        "agent",
        _should_reflect_or_end,
        {
            "reflect": "reflect",
        },
    )
    
    # After reflection, decide: approve → localize, or reject → regenerate
    graph.add_conditional_edges(
        "reflect",
        _should_regenerate_or_localize,
        {
            "localize": "localize_output",
            "regenerate": "regenerate",
        },
    )
    
    # After regeneration, go back to reflection (loop)
    graph.add_edge("regenerate", "reflect")
    
    # After localization, end
    graph.add_edge("localize_output", END)

    app = graph.compile()
    return app


