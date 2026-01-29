from __future__ import annotations

from typing import Optional, Dict, Any
import logging

import asyncpg
from fastapi import Depends, FastAPI, Request
from langchain_core.messages import HumanMessage
from pydantic import BaseModel

from app.config import settings
from app.orchestration.graph import build_supervisor_graph
from app.orchestration.state import SupervisorState, UserContext
from app.memory.postgres import PostgresMemory


logger = logging.getLogger(__name__)


class ChatResponse(BaseModel):
    session_id: str
    reply: str
    routed_agent: str | None


app = FastAPI(title="Multi-Agent Supervisor System")
graph_app = build_supervisor_graph()


async def get_db_pool(request: Request) -> Optional[asyncpg.Pool]:
    """
    Get or create an asyncpg pool attached to the FastAPI app state.

    If Postgres is unavailable, return None so the app can run in a
    degraded, in-memory-only mode instead of failing hard.
    """
    if hasattr(request.app.state, "db_pool"):
        return request.app.state.db_pool  # type: ignore[return-value]

    try:
        request.app.state.db_pool = await asyncpg.create_pool(
            dsn=settings.database_url,
            min_size=1,
            max_size=10,
        )
        return request.app.state.db_pool  # type: ignore[return-value]
    except Exception as exc:  # asyncpg.PostgresError, OSError, etc.
        logger.warning("Postgres not available, running without DB: %s", exc)
        request.app.state.db_pool = None
        return None


async def get_user_context(
    request: Request,
    pool: Optional[asyncpg.Pool] = Depends(get_db_pool),
) -> UserContext:
    """
    Hydrate user context from Postgres based on `user_id`.

    If the user does not exist or Postgres is unavailable, return
    a default \"Guest\" profile.
    """
    # Parse JSON body best-effort; fall back to anonymous guest if anything fails
    try:
        body: Dict[str, Any] = await request.json()
    except Exception:
        body = {}

    user_id = str(body.get("user_id") or "guest-user")

    if pool is None:
        return UserContext(
            user_id=user_id,
            static_context={
                "name": "Guest",
                "role": "guest",
                "technical_level": "beginner",
            },
            episodic_memory=[],
        )

    async with pool.acquire() as conn:
        row = await conn.fetchrow(
            """
            SELECT user_id, static_context, episodic_memory
            FROM user_profiles
            WHERE user_id = $1
            """,
            user_id,
        )

    if row is None:
        return UserContext(
            user_id=user_id,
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
    request: Request,
    user_context: UserContext = Depends(get_user_context),
    pool: Optional[asyncpg.Pool] = Depends(get_db_pool),
) -> ChatResponse:
    """
    Primary conversational endpoint backed by the supervisor graph.

    `user_context` is hydrated from Postgres and injected into the initial graph state.
    If Postgres is unavailable, the endpoint still works but without persistence.
    """
    # Parse request body
    body: Dict[str, Any] = await request.json()
    user_id = str(body.get("user_id") or "guest-user")
    session_id = str(body.get("session_id") or "session-unknown")
    message = str(body.get("message") or "")

    memory: Optional[PostgresMemory] = PostgresMemory(pool) if pool is not None else None

    # 1. Persist User Message (best-effort)
    if memory is not None:
        await memory.write_turn(
            session_id=session_id,
            user_id=user_id,
            role="user",
            content=message,
        )

    initial_state: SupervisorState = {
        "messages": [HumanMessage(content=message)],
        "user_context": user_context,
        "user_language": "English",
        "next_agent": None,
        "pending_agents": [],
        "final_response": None,
        "session_id": session_id,
        "shared_context": "",
        "agent_results": {},
        "task_type": "single",
    }

    result_state: SupervisorState = await graph_app.ainvoke(initial_state)  # type: ignore[assignment]
    reply = result_state.get("final_response") or ""
    routed_agent = next(iter(result_state.get("agent_results", {}).keys()), None)

    # 2. Persist Assistant Reply (best-effort)
    if memory is not None:
        await memory.write_turn(
            session_id=session_id,
            user_id=user_id,
            role="assistant",
            content=reply,
            agent_name=routed_agent,
        )

    return ChatResponse(
        session_id=session_id,
        reply=reply,
        routed_agent=routed_agent,
    )
