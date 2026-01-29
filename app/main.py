from __future__ import annotations

from typing import Any, Dict

import asyncpg
from fastapi import Depends, FastAPI, Request
from pydantic import BaseModel
from langchain_core.messages import HumanMessage

from app.config import settings
from app.orchestration.graph import build_supervisor_graph
from app.orchestration.state import SupervisorState, UserContext
from app.memory.postgres import PostgresMemory


class ChatRequest(BaseModel):
    user_id: str
    session_id: str
    message: str


class ChatResponse(BaseModel):
    session_id: str
    reply: str
    routed_agent: str | None


app = FastAPI(title="Multi-Agent Supervisor System")
graph_app = build_supervisor_graph()


async def get_db_pool(request: Request) -> asyncpg.Pool:
    """
    Get or create an asyncpg pool attached to the FastAPI app state.

    This avoids using module-level globals while still reusing connections.
    """
    if not hasattr(request.app.state, "db_pool"):
        request.app.state.db_pool = await asyncpg.create_pool(
            dsn=settings.database_url,
            min_size=1,
            max_size=10,
        )
    return request.app.state.db_pool


async def get_user_context(
    chat_request: ChatRequest = Depends(),
    pool: asyncpg.Pool = Depends(get_db_pool),
) -> UserContext:
    """
    Hydrate user context from Postgres based on `user_id`.

    If the user does not exist, return a default \"Guest\" profile.
    """
    async with pool.acquire() as conn:
        row = await conn.fetchrow(
            """
            SELECT user_id, static_context, episodic_memory
            FROM user_profiles
            WHERE user_id = $1
            """,
            chat_request.user_id,
        )

    if row is None:
        return UserContext(
            user_id=chat_request.user_id,
            static_context={
                "name": "Guest",
                "role": "guest",
                "technical_level": "beginner",
            },
            episodic_memory=[],
        )

    static_context = row["static_context"] or {}
    episodic_memory = row["episodic_memory"] or []

    return UserContext(
        user_id=row["user_id"],
        static_context=static_context,
        episodic_memory=episodic_memory,
    )


@app.post("/v1/chat", response_model=ChatResponse)
async def chat(
    request: ChatRequest,
    user_context: UserContext = Depends(get_user_context),
    pool: asyncpg.Pool = Depends(get_db_pool),
) -> ChatResponse:
    """
    Primary conversational endpoint backed by the supervisor graph.

    `user_context` is hydrated from Postgres and injected into the initial graph state.
    """
    memory = PostgresMemory(pool)

    # 1. Persist User Message
    await memory.write_turn(
        session_id=request.session_id,
        user_id=request.user_id,
        role="user",
        content=request.message,
    )

    initial_state: SupervisorState = {
        "messages": [HumanMessage(content=request.message)],
        "user_context": user_context,
        "next_agent": None,
        "pending_agents": [],
        "final_response": None,
        "session_id": request.session_id,
        "shared_context": "",
        "agent_results": {},
        "task_type": "single",
    }

    result_state: SupervisorState = await graph_app.ainvoke(initial_state)  # type: ignore[assignment]
    reply = result_state.get("final_response") or ""
    routed_agent = next(iter(result_state.get("agent_results", {}).keys()), None)

    # 2. Persist Assistant Reply
    await memory.write_turn(
        session_id=request.session_id,
        user_id=request.user_id,
        role="assistant",
        content=reply,
        agent_name=routed_agent,
    )

    return ChatResponse(
        session_id=request.session_id,
        reply=reply,
        routed_agent=routed_agent,
    )

