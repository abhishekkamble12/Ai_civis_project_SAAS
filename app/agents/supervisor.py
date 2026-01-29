from __future__ import annotations

from typing import Dict

from langchain_core.prompts import ChatPromptTemplate

from app.agents.base import AgentInput, AgentOutput
from app.agents.healthcare import HealthcareBenefitAgent
from app.agents.legal import LegalReasonerAgent
from app.agents.procedure import ProcedureGuideAgent
from app.agents.rag_agent import rag_agent
from app.llm.provider import llm_provider
from app.orchestration.state import SupervisorState, UserContext


class SupervisorAgent:
    """Supervisor that routes queries to domain agents and aggregates results."""

    def __init__(self) -> None:
        self._llm = llm_provider.chat_groq()
        self._router_prompt = ChatPromptTemplate.from_template(
            (
                "You are a router for a multi-agent system with these agents:\n"
                "- legal: legal reasoning and contracts\n"
                "- healthcare: healthcare benefits and schemes (e.g. PM-JAY)\n"
                "- procedure: step-by-step procedural guidance\n"
                "- rag_expert: specialized search for government schemes and policy documents (Best for complex policy questions)\n\n"
                "You are speaking to {user_name}, who is a {user_role} with a "
                "{technical_level} technical background.\n"
                "They previously worked on or discussed: {last_topic}.\n\n"
                "Given the user query and brief context, choose which ONE primary "
                "agent should handle it. Respond with exactly one of: "
                "\"legal\", \"healthcare\", \"procedure\", or \"rag_expert\".\n\n"
                "Episodic memory:\n{episodic_memory}\n\n"
                "Shared context:\n{shared_context}\n\n"
                "User query:\n{query}"
            )
        )

        self._agents = {
            "legal": LegalReasonerAgent(),
            "healthcare": HealthcareBenefitAgent(),
            "procedure": ProcedureGuideAgent(),
            "rag_expert": rag_agent,
        }

    @staticmethod
    def _extract_user_prompt_vars(user_context: UserContext, shared_context: str) -> Dict[str, str]:
        static = user_context.get("static_context", {})
        episodic = user_context.get("episodic_memory", [])

        name = static.get("name", "Guest")
        role = static.get("role", "guest")
        technical_level = static.get("technical_level", "beginner")

        last_topic = episodic[-1] if episodic else "no prior topics recorded"
        episodic_str = "\n".join(f"- {e}" for e in episodic) if episodic else "none"

        return {
            "user_name": name,
            "user_role": role,
            "technical_level": technical_level,
            "last_topic": last_topic,
            "episodic_memory": episodic_str,
            "shared_context": shared_context,
        }

    async def route(self, state: SupervisorState, query: str) -> SupervisorState:
        """Decide which agent should handle the current query."""
        user_context = state["user_context"]
        shared_context = state.get("shared_context", "")
        vars_for_prompt = self._extract_user_prompt_vars(user_context, shared_context)

        chain = self._router_prompt | self._llm
        result = await chain.ainvoke(
            {
                "query": query,
                **vars_for_prompt,
            }
        )
        content = getattr(result, "content", str(result)).strip().lower()

        if "rag" in content or "expert" in content:
            chosen = "rag_expert"
        elif "health" in content:
            chosen = "healthcare"
        elif "procedure" in content or "guide" in content:
            chosen = "procedure"
        elif "legal" in content or "law" in content or "contract" in content:
            chosen = "legal"
        else:
            # Fallback simple keyword routing based on the raw query
            text = query.lower()
            if any(w in text for w in ["health", "hospital", "pm-jay", "pmjay"]):
                chosen = "healthcare"
            elif any(w in text for w in ["law", "legal", "contract"]):
                chosen = "legal"
            elif any(w in text for w in ["scheme", "policy", "benefit", "apply"]):
                chosen = "rag_expert"
            else:
                chosen = "procedure"

        state["next_agent"] = chosen
        state["task_type"] = "single"
        return state

    async def run_next_agent(self, state: SupervisorState, query: str) -> SupervisorState:
        """Invoke the selected agent and store its result."""
        agent_key = state.get("next_agent")
        if not agent_key:
            return state

        agent = self._agents[agent_key]
        
        # Inject memory context from PostgreSQL
        short_term_context = ""
        memory = state.get("_memory")  # type: ignore
        
        if memory is not None:
            try:
                recent_turns = await memory.fetch_recent_turns(
                    session_id=state["session_id"], 
                    limit=20
                )
                short_term_context = "\n".join(recent_turns) if recent_turns else ""
            except Exception:
                # Graceful degradation if memory fetch fails
                short_term_context = ""
        
        agent_input = AgentInput(
            query=query,
            session_id=state["session_id"],
            user_id=state["user_context"]["user_id"],
            short_term_context=short_term_context,
            long_term_context="",  # TODO: Implement vector memory
            shared_context=state.get("shared_context", ""),
        )
        output: AgentOutput = await agent.run(agent_input)

        results = dict(state.get("agent_results") or {})
        results[agent.name] = output.answer
        state["agent_results"] = results
        state["final_response"] = output.answer
        state["next_agent"] = None
        return state

