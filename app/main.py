from __future__ import annotations

from typing import Optional, Dict, Any
import logging
import os
from datetime import timedelta

import asyncpg
from fastapi import Depends, FastAPI, Request, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import StreamingResponse, JSONResponse
import json
from langchain_core.messages import HumanMessage
from pydantic import BaseModel

from app.config import settings
from app.orchestration.graph import build_supervisor_graph
from app.orchestration.state import SupervisorState, UserContext
from app.memory.postgres import PostgresMemory

# RAG System Imports
from app.memory.hybrid_qdrant import get_rag_system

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
    # During local development allow all origins to avoid CORS misconfigurations.
    # In production this should be restricted to known origins.
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

graph_app = build_supervisor_graph()


@app.on_event("startup")
async def startup_event():
    """Initialize RAG system on startup."""
    try:
        logger.info("🚀 Initializing RAG system...")
        if not settings.rag_enabled:
            logger.info("ℹ️ RAG system initialization skipped (RAG_ENABLED=False)")
            return

        rag_system = await get_rag_system()

        # Perform health check
        is_healthy = await rag_system.health_check()
        if is_healthy:
            logger.info("✅ RAG system initialized successfully")
        else:
            logger.warning("⚠️ RAG system initialized but health check failed")

        # Log collection stats (best-effort)
        stats = await rag_system.get_collection_stats()
        logger.info(f"📊 RAG collection stats: {stats}")
        
    except Exception as e:
        logger.error(f"❌ Failed to initialize RAG system: {e}")
        logger.warning("⚠️ Continuing without RAG - system will use fallback responses")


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
    user_id: str,
    pool: Optional[asyncpg.Pool],
) -> UserContext:
    """
    Hydrate user context from Postgres based on `user_id`.

    If the user does not exist or Postgres is unavailable, return
    a default \"Guest\" profile.
    """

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


class ChatRequest(BaseModel):
    user_id: Optional[str] = None
    session_id: Optional[str] = None
    message: str
    user_language: Optional[str] = None


@app.post("/v1/chat", response_model=ChatResponse)
async def chat(
    chat_request: ChatRequest,
    request: Request,
    pool: Optional[asyncpg.Pool] = Depends(get_db_pool),
) -> ChatResponse:
    """
    Primary conversational endpoint backed by the supervisor graph.

    `user_context` is hydrated from Postgres and injected into the initial graph state.
    Conversation history is loaded and passed to the graph for context-aware responses.
    """
    try:
        # Extract and validate request fields
        user_id = str(chat_request.user_id or "guest-user")
        session_id = str(chat_request.session_id or "session-unknown")
        message = chat_request.message.strip()
        user_language = str(chat_request.user_language or "English")
        
        if not message:
            return JSONResponse(
                {"detail": "Missing required field: 'message'. Please provide a non-empty message."},
                status_code=400
            )
        
        # Get user context
        user_context = await get_user_context(user_id, pool)

        memory: Optional[PostgresMemory] = None
        if pool is not None:
            memory = PostgresMemory(pool)

        # 1. Load conversation history (CRITICAL FIX: Load before processing)
        from langchain_core.messages import AIMessage
        
        conversation_messages = []
        if memory is not None:
            # Load last 30 messages for context
            history = await memory.get_chat_history(session_id, limit=30)
            
            # Convert to LangChain messages
            for hist_msg in history:
                if hist_msg["role"] == "user":
                    conversation_messages.append(HumanMessage(content=hist_msg["content"]))
                elif hist_msg["role"] == "assistant":
                    # Preserve agent name for context
                    agent_name = hist_msg.get("agent_name")
                    if agent_name:
                        conversation_messages.append(
                            AIMessage(content=hist_msg["content"], name=agent_name)
                        )
                    else:
                        conversation_messages.append(AIMessage(content=hist_msg["content"]))
        
        # 2. Append current user message
        conversation_messages.append(HumanMessage(content=message))
        
        # 3. Persist current user message
        if memory is not None:
            await memory.save_chat_message(
                session_id=session_id,
                user_id=user_id,
                role="user",
                content=message,
            )

        # 4. Build initial state with FULL conversation history
        initial_state: SupervisorState = {
            "messages": conversation_messages,  # Full history + current message
            "user_context": user_context,
            "user_language": user_language,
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

        # 5. Execute graph with full context
        result_state: SupervisorState = await graph_app.ainvoke(initial_state)  # type: ignore[assignment]
        reply = result_state.get("final_response") or ""
        routed_agent = next(iter(result_state.get("agent_results", {}).keys()), None)

        # 6. Persist assistant reply
        if memory is not None:
            await memory.save_chat_message(
                session_id=session_id,
                user_id=user_id,
                role="assistant",
                content=reply,
                agent_name=routed_agent,
            )
            
            # 7. Update episodic memory with conversation topic
            if routed_agent and reply:
                topic_summary = f"Discussed {routed_agent} topic: {message[:50]}..."
                await memory.update_episodic_memory(user_id, topic_summary)
            
            # 8. Extract and save user details (name, etc.) if mentioned
            await memory.extract_and_save_user_details(user_id, message, reply)

        return ChatResponse(
            session_id=session_id,
            reply=reply,
            routed_agent=routed_agent,
        )
    except Exception as exc:
        logger.exception("Chat handler failed: %s", exc)
        return JSONResponse({"detail": f"Internal server error: {str(exc)}"}, status_code=500)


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


# ============================================================================
# RAG SYSTEM ENDPOINTS
# ============================================================================

@app.get("/v1/rag/health")
async def rag_health_check():
    """Check RAG system health."""
    try:
        rag_system = await get_rag_system()
        is_healthy = await rag_system.health_check()
        stats = await rag_system.get_collection_stats()
        
        return {
            "healthy": is_healthy,
            "stats": stats,
            "message": "RAG system operational" if is_healthy else "RAG system has issues"
        }
    except Exception as e:
        logger.error(f"RAG health check failed: {e}")
        return {
            "healthy": False,
            "stats": {},
            "message": f"RAG system error: {str(e)}"
        }


class AddDocumentRequest(BaseModel):
    content: str
    source: str
    metadata: Optional[Dict[str, Any]] = None


@app.post("/v1/rag/documents")
async def add_document(request: AddDocumentRequest):
    """Add a document to the RAG system."""
    try:
        rag_system = await get_rag_system()
        chunk_id = await rag_system.add_document(
            content=request.content,
            source=request.source,
            metadata=request.metadata
        )
        
        return {
            "success": True,
            "chunk_id": chunk_id,
            "message": "Document added successfully"
        }
    except Exception as e:
        logger.error(f"Failed to add document: {e}")
        return {
            "success": False,
            "chunk_id": None,
            "message": f"Failed to add document: {str(e)}"
        }


class SearchRequest(BaseModel):
    query: str
    limit: int = 5
    min_score: float = 0.1


@app.post("/v1/rag/search")
async def search_documents(request: SearchRequest):
    """Search documents in the RAG system."""
    try:
        rag_system = await get_rag_system()
        results = await rag_system.hybrid_search(
            query=request.query,
            limit=request.limit,
            min_score=request.min_score
        )
        
        return {
            "success": True,
            "results": [result.to_dict() for result in results],
            "count": len(results)
        }
    except Exception as e:
        logger.error(f"Search failed: {e}")
        return {
            "success": False,
            "results": [],
            "count": 0,
            "message": f"Search failed: {str(e)}"
        }


# ============================================================================
# LIVEKIT VOICE ENDPOINTS
# ============================================================================

try:
    from livekit import api
    LIVEKIT_AVAILABLE = True
except ImportError:
    LIVEKIT_AVAILABLE = False
    logger.warning("⚠️ LiveKit not installed. Voice features will be disabled.")


class VoiceTokenRequest(BaseModel):
    user_id: str
    session_id: str
    language: str = "en"


class VoiceTokenResponse(BaseModel):
    token: str
    url: str
    room_name: str


@app.post("/v1/voice/token", response_model=VoiceTokenResponse)
async def get_voice_token(request: VoiceTokenRequest) -> VoiceTokenResponse:
    """
    Generate LiveKit access token for voice conversations.
    
    This endpoint:
    1. Creates a unique room for the user session
    2. Generates a JWT token with appropriate permissions
    3. Includes user metadata (language, session_id) for the voice agent
    
    The token allows the frontend to connect to LiveKit and start a voice conversation.
    """
    if not LIVEKIT_AVAILABLE:
        raise HTTPException(
            status_code=503,
            detail="Voice features not available. LiveKit SDK not installed."
        )
    
    # Validate environment variables
    livekit_url = os.getenv("LIVEKIT_URL")
    livekit_api_key = os.getenv("LIVEKIT_API_KEY")
    livekit_api_secret = os.getenv("LIVEKIT_API_SECRET")
    
    if not all([livekit_url, livekit_api_key, livekit_api_secret]):
        raise HTTPException(
            status_code=500,
            detail="LiveKit not configured. Missing LIVEKIT_URL, LIVEKIT_API_KEY, or LIVEKIT_API_SECRET."
        )
    
    try:
        # Create unique room name for this session
        room_name = f"voice-{request.session_id}"
        
        # Generate access token
        token = api.AccessToken(livekit_api_key, livekit_api_secret)
        token.with_identity(request.user_id)
        token.with_name(f"User {request.user_id}")
        token.with_grants(
            api.VideoGrants(
                room_join=True,
                room=room_name,
                can_publish=True,
                can_subscribe=True,
            )
        )
        
        # Add metadata for voice agent
        token.with_metadata(
            {
                "user_id": request.user_id,
                "session_id": request.session_id,
                "language": request.language,
            }
        )
        
        # Set token expiration (1 hour)
        token.with_ttl(timedelta(hours=1))
        
        jwt_token = token.to_jwt()
        
        logger.info(
            f"🎤 Generated voice token for user={request.user_id}, "
            f"session={request.session_id}, language={request.language}"
        )
        
        return VoiceTokenResponse(
            token=jwt_token,
            url=livekit_url,
            room_name=room_name,
        )
        
    except Exception as e:
        logger.error(f"❌ Failed to generate voice token: {e}", exc_info=True)
        raise HTTPException(
            status_code=500,
            detail=f"Failed to generate voice token: {str(e)}"
        )


@app.get("/v1/voice/status")
async def voice_status():
    """
    Check if voice features are available.
    
    Returns:
    - available: Whether LiveKit is configured and available
    - url: LiveKit server URL (if configured)
    - message: Status message
    """
    livekit_url = os.getenv("LIVEKIT_URL")
    livekit_api_key = os.getenv("LIVEKIT_API_KEY")
    livekit_api_secret = os.getenv("LIVEKIT_API_SECRET")
    
    is_configured = all([livekit_url, livekit_api_key, livekit_api_secret])
    
    return {
        "available": LIVEKIT_AVAILABLE and is_configured,
        "url": livekit_url if is_configured else None,
        "message": (
            "Voice features available" if LIVEKIT_AVAILABLE and is_configured
            else "Voice features not configured" if not is_configured
            else "LiveKit SDK not installed"
        ),
    }


@app.post("/v1/chat/stream")
async def chat_stream(
    request: Request,
    pool: Optional[asyncpg.Pool] = Depends(get_db_pool),
):
    """
    Simple SSE wrapper that calls the existing `chat` handler and returns
    a single SSE `complete` event containing the full response.
    """
    try:
        # Parse request body manually since we can't use Pydantic model with streaming
        try:
            body = await request.json()
            logger.info(f"📥 Received body: {body} (type: {type(body)})")
        except Exception as json_error:
            logger.error(f"❌ JSON parsing failed: {json_error}")
            return JSONResponse(
                {"detail": f"Invalid JSON in request body: {str(json_error)}"},
                status_code=400
            )
        
        # Ensure body is a dictionary
        if not isinstance(body, dict):
            logger.error(f"❌ Body is not a dictionary: {type(body)}")
            return JSONResponse(
                {"detail": f"Request body must be a JSON object, got {type(body).__name__}"},
                status_code=400
            )
        
        # Extract and validate request fields
        user_id = str(body.get("user_id") or "guest-user")
        session_id = str(body.get("session_id") or "session-unknown")
        message = str(body.get("message") or "").strip()
        user_language = str(body.get("user_language") or "English")
        
        logger.info(f"🔍 Parsed request: user_id={user_id}, session_id={session_id}, message='{message[:50]}...', language={user_language}")
        
        if not message:
            return JSONResponse(
                {"detail": "Missing required field: 'message'. Please provide a non-empty message."},
                status_code=400
            )
        
        # Get user context
        user_context = await get_user_context(user_id, pool)

        memory: Optional[PostgresMemory] = None
        if pool is not None:
            memory = PostgresMemory(pool)

        # Load conversation history
        from langchain_core.messages import AIMessage
        
        conversation_messages = []
        if memory is not None:
            # Load last 30 messages for context
            history = await memory.get_chat_history(session_id, limit=30)
            
            # Convert to LangChain messages
            for hist_msg in history:
                if hist_msg["role"] == "user":
                    conversation_messages.append(HumanMessage(content=hist_msg["content"]))
                elif hist_msg["role"] == "assistant":
                    # Preserve agent name for context
                    agent_name = hist_msg.get("agent_name")
                    if agent_name:
                        conversation_messages.append(
                            AIMessage(content=hist_msg["content"], name=agent_name)
                        )
                    else:
                        conversation_messages.append(AIMessage(content=hist_msg["content"]))
        
        # Append current user message
        conversation_messages.append(HumanMessage(content=message))
        
        # Persist current user message
        if memory is not None:
            await memory.save_chat_message(
                session_id=session_id,
                user_id=user_id,
                role="user",
                content=message,
            )

        # Build initial state with FULL conversation history
        initial_state: SupervisorState = {
            "messages": conversation_messages,  # Full history + current message
            "user_context": user_context,
            "user_language": user_language,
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

        # Execute graph with full context
        logger.info("🔄 Executing supervisor graph...")
        result_state: SupervisorState = await graph_app.ainvoke(initial_state)  # type: ignore[assignment]
        reply = result_state.get("final_response") or ""
        routed_agent = next(iter(result_state.get("agent_results", {}).keys()), None)
        
        logger.info(f"✅ Graph execution complete: agent={routed_agent}, reply_length={len(reply)}")

        # Persist assistant reply
        if memory is not None:
            await memory.save_chat_message(
                session_id=session_id,
                user_id=user_id,
                role="assistant",
                content=reply,
                agent_name=routed_agent,
            )
            
            # Update episodic memory with conversation topic
            if routed_agent and reply:
                topic_summary = f"Discussed {routed_agent} topic: {message[:50]}..."
                await memory.update_episodic_memory(user_id, topic_summary)
            
            # Extract and save user details (name, etc.) if mentioned
            await memory.extract_and_save_user_details(user_id, message, reply)

        # Build SSE payload
        payload = {
            "type": "complete",
            "content": reply,
            "routed_agent": routed_agent,
            "dynamic_components": None,
        }

        async def event_generator():
            yield f"data: {json.dumps(payload)}\n\n"

        return StreamingResponse(event_generator(), media_type="text/event-stream")
        
    except Exception as exc:
        logger.exception("❌ Streaming endpoint failed: %s", exc)
        return JSONResponse({"detail": f"Internal server error: {str(exc)}"}, status_code=500)
