from __future__ import annotations

from langchain_core.messages import HumanMessage
from langgraph.graph import END, StateGraph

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


def _should_continue(state: SupervisorState) -> str:
    """Conditional edge: continue to agent or finish (localize output)."""
    if state.get("next_agent"):
        return "agent"
    return "end"


def build_supervisor_graph():
    """Construct the LangGraph app used by the API layer."""
    graph = StateGraph(SupervisorState)
    graph.add_node("translate_input", _translate_input_node)
    graph.add_node("route", _route_node)
    graph.add_node("agent", _agent_node)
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

    # After agent execution, always localize output then end
    graph.add_edge("agent", "localize_output")
    graph.add_edge("localize_output", END)

    app = graph.compile()
    return app


