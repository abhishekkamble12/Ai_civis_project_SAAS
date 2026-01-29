from __future__ import annotations

from typing import Optional, Dict, Any
import logging

import asyncpg
from fastapi import Depends, FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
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


class HistoryMessage(BaseModel):
    role: str
    content: str
    agent_name: str | None
    created_at: str


class HistoryResponse(BaseModel):
    session_id: str
    messages: list[HistoryMessage]


app = FastAPI(title="Multi-Agent Supervisor System")

# Configure CORS to allow frontend requests
app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:5173",  # Vite default dev server
        "http://localhost:3000",  # Alternative React dev server
        "http://127.0.0.1:5173",
        "http://127.0.0.1:3000",
    ],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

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
    
    # Inject memory into state for agent access
    if memory is not None:
        initial_state["_memory"] = memory  # type: ignore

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
        
        # 3. Update episodic memory with conversation topic
        if routed_agent and reply:
            topic_summary = f"Discussed {routed_agent} topic: {message[:50]}..."
            await memory.update_episodic_memory(user_id, topic_summary)

    return ChatResponse(
        session_id=session_id,
        reply=reply,
        routed_agent=routed_agent,
    )


@app.get("/v1/history/{session_id}", response_model=HistoryResponse)
async def get_history(
    session_id: str,
    pool: Optional[asyncpg.Pool] = Depends(get_db_pool),
) -> HistoryResponse:
    """Get chat history for a session. Returns empty list if session doesn't exist."""
    if pool is None:
        return HistoryResponse(session_id=session_id, messages=[])
    
    try:
        async with pool.acquire() as conn:
            rows = await conn.fetch(
                """
                SELECT role, content, agent_name, created_at
                FROM chat_history
                WHERE session_id = $1
                ORDER BY created_at ASC
                """,
                session_id,
            )
        
        messages = [
            HistoryMessage(
                role=row["role"],
                content=row["content"],
                agent_name=row["agent_name"],
                created_at=row["created_at"].isoformat(),
            )
            for row in rows
        ]
        
        return HistoryResponse(session_id=session_id, messages=messages)
    
    except Exception as e:
        logger.warning(f"Failed to fetch history for session {session_id}: {e}")
        # Return empty history instead of failing
        return HistoryResponse(session_id=session_id, messages=[])
