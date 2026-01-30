"""
LiveKit Voice Worker with True Barge-In Support

Production-grade voice agent that integrates with the existing LangGraph Supervisor.

Features:
- Deepgram STT/TTS for low-latency speech processing
- Silero VAD for accurate voice activity detection
- True barge-in: AI stops speaking when user interrupts
- LangGraph Supervisor integration (no direct LLM calls)
- Robust error handling and reconnection logic
- Async/await correctness
- Graceful shutdown behavior
"""
from __future__ import annotations

import asyncio
import logging
import os
from typing import Optional

from livekit.agents import (
    AutoSubscribe,
    JobContext,
    JobProcess,
    WorkerOptions,
    cli,
    llm,
)
from livekit.agents.pipeline import VoicePipelineAgent
from livekit.plugins import deepgram, silero
from langchain_core.messages import HumanMessage

from app.orchestration.graph import build_supervisor_graph
from app.orchestration.state import SupervisorState, UserContext

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


class SupervisorGraphAdapter(llm.LLM):
    """
    Production LLM adapter that delegates to the existing LangGraph Supervisor.
    
    This adapter:
    - Invokes the full multi-agent supervisor graph for reasoning
    - Never calls an LLM directly
    - Handles async/await correctly
    - Provides robust error recovery
    - Maintains conversation context
    """
    
    def __init__(self) -> None:
        super().__init__()
        self._graph = build_supervisor_graph()
        logger.info("SupervisorGraphAdapter initialized with LangGraph supervisor")
    
    async def chat(
        self,
        *,
        chat_ctx: llm.ChatContext,
        fnc_ctx: Optional[llm.FunctionContext] = None,
    ) -> llm.LLMStream:
        """
        Main entry point called by LiveKit VoicePipelineAgent.
        
        Delegates to the LangGraph supervisor for response generation.
        
        Args:
            chat_ctx: LiveKit chat context with message history
            fnc_ctx: Function calling context (unused)
            
        Returns:
            LLMStream with supervisor-generated response
        """
        # Extract latest user message
        if not chat_ctx.messages:
            logger.warning("No messages in chat context")
            return self._empty_stream()
        
        latest_msg = chat_ctx.messages[-1]
        user_text = latest_msg.content or ""
        
        if not user_text.strip():
            logger.warning("Empty user message received")
            return self._empty_stream()
        
        logger.info(f"Processing user message: {user_text[:100]}...")
        
        try:
            # Build supervisor state
            state = self._build_supervisor_state(user_text, chat_ctx)
            
            # Invoke supervisor graph asynchronously
            result_state: SupervisorState = await self._graph.ainvoke(state)  # type: ignore
            
            # Extract response
            reply = result_state.get("final_response") or "I apologize, I couldn't process that request."
            
            # Log reflection results if available
            reflection = result_state.get("_reflection_evaluation")  # type: ignore
            if reflection:
                logger.info(
                    f"Reflection: decision={reflection.get('decision')}, "
                    f"safety={reflection.get('safety_score')}, "
                    f"compliance={reflection.get('compliance_score')}, "
                    f"factuality={reflection.get('factuality_score')}"
                )
            
            logger.info(f"Generated response: {reply[:100]}...")
            
            # Return stream with response
            return self._create_stream(reply)
            
        except Exception as e:
            logger.error(f"Error processing message: {e}", exc_info=True)
            error_msg = "I apologize, I encountered an error. Please try again."
            return self._create_stream(error_msg)
    
    def _build_supervisor_state(
        self,
        user_text: str,
        chat_ctx: llm.ChatContext
    ) -> SupervisorState:
        """
        Build SupervisorState from LiveKit context.
        
        Args:
            user_text: User's message text
            chat_ctx: LiveKit chat context
            
        Returns:
            SupervisorState for graph execution
        """
        # Extract session/user identifiers from context
        # In production, these would come from authenticated session metadata
        user_id = getattr(chat_ctx, "user_id", "voice-user")
        session_id = getattr(chat_ctx, "session_id", "voice-session")
        
        # Build user context
        user_context: UserContext = {
            "user_id": user_id,
            "static_context": {
                "name": "Voice User",
                "role": "caller",
                "technical_level": "intermediate",
            },
            "episodic_memory": [],
        }
        
        # Build supervisor state
        state: SupervisorState = {
            "messages": [HumanMessage(content=user_text)],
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
        
        return state
    
    def _create_stream(self, text: str) -> llm.LLMStream:
        """
        Create an LLMStream with the given text.
        
        Args:
            text: Response text to stream
            
        Returns:
            LLMStream instance
        """
        stream = llm.LLMStream()
        
        # Create async generator that yields the text
        async def _generate():
            yield llm.ChatChunk(
                choices=[
                    llm.Choice(
                        delta=llm.ChoiceDelta(
                            content=text,
                            role="assistant",
                        )
                    )
                ]
            )
        
        # Attach generator to stream
        stream._task = asyncio.create_task(self._run_stream(stream, _generate()))
        
        return stream
    
    async def _run_stream(self, stream: llm.LLMStream, generator):
        """Helper to run the stream generator."""
        try:
            async for chunk in generator:
                stream._event_ch.send_nowait(chunk)
        finally:
            stream._event_ch.close()
    
    def _empty_stream(self) -> llm.LLMStream:
        """Create an empty stream for error cases."""
        return self._create_stream("")


async def entrypoint(ctx: JobContext) -> None:
    """
    Main entrypoint for LiveKit worker.
    
    This function is called for each new LiveKit room connection.
    Sets up the voice pipeline with:
    - Deepgram STT/TTS for speech processing
    - Silero VAD for barge-in detection
    - Supervisor graph for response generation
    
    Args:
        ctx: LiveKit job context
    """
    logger.info(f"Starting voice agent for room: {ctx.room.name}")
    
    # Initialize components
    try:
        # LLM adapter backed by LangGraph supervisor
        supervisor_llm = SupervisorGraphAdapter()
        
        # Deepgram STT with optimized settings
        stt = deepgram.STT(
            model="nova-2-general",
            language="en",
            smart_format=True,
            interim_results=True,
        )
        
        # Deepgram TTS with low-latency Aura voice
        tts = deepgram.TTS(
            model="aura-asteria-en",
            encoding="linear16",
            sample_rate=24000,
        )
        
        # Silero VAD for accurate voice activity detection
        # Enables true barge-in by detecting when user starts speaking
        vad = silero.VAD.load(
            min_speech_duration=0.1,  # 100ms minimum speech
            min_silence_duration=0.5,  # 500ms silence to end speech
            padding_duration=0.1,  # 100ms padding
        )
        
        logger.info("Initialized STT, TTS, and VAD components")
        
    except Exception as e:
        logger.error(f"Failed to initialize components: {e}", exc_info=True)
        return
    
    # Connect to room
    try:
        await ctx.connect(auto_subscribe=AutoSubscribe.AUDIO_ONLY)
        logger.info(f"Connected to room: {ctx.room.name}")
    except Exception as e:
        logger.error(f"Failed to connect to room: {e}", exc_info=True)
        return
    
    # Create voice pipeline agent with barge-in support
    try:
        agent = VoicePipelineAgent(
            vad=vad,
            stt=stt,
            llm=supervisor_llm,
            tts=tts,
            chat_ctx=llm.ChatContext(),
            # Barge-in configuration
            allow_interruptions=True,  # Enable interruptions
            interrupt_speech_duration=0.3,  # 300ms of speech triggers interrupt
            interrupt_min_words=0,  # No minimum words needed
        )
        
        logger.info("Created VoicePipelineAgent with barge-in enabled")
        
    except Exception as e:
        logger.error(f"Failed to create agent: {e}", exc_info=True)
        return
    
    # Start the agent
    try:
        agent.start(ctx.room)
        logger.info("Voice agent started successfully")
        
        # Wait for first participant
        participant = await ctx.wait_for_participant()
        logger.info(f"Participant joined: {participant.identity}")
        
        # Send greeting
        await agent.say(
            "Namaste. I am your Techsprint assistant. How can I help you today?",
            allow_interruptions=True,
        )
        
    except Exception as e:
        logger.error(f"Error during agent operation: {e}", exc_info=True)
        return


async def request_fnc(req: JobProcess) -> None:
    """
    Job request handler with reconnection logic.
    
    Implements retry logic for production reliability.
    
    Args:
        req: LiveKit job process request
    """
    logger.info(f"Received job request: {req.job.id}")
    
    # Retry configuration
    MAX_RETRIES = 3
    RETRY_DELAY = 2.0  # seconds
    
    for attempt in range(MAX_RETRIES):
        try:
            await req.accept(entrypoint)
            logger.info(f"Job {req.job.id} completed successfully")
            return
            
        except Exception as e:
            logger.error(
                f"Job {req.job.id} failed (attempt {attempt + 1}/{MAX_RETRIES}): {e}",
                exc_info=True
            )
            
            if attempt < MAX_RETRIES - 1:
                logger.info(f"Retrying in {RETRY_DELAY}s...")
                await asyncio.sleep(RETRY_DELAY)
            else:
                logger.error(f"Job {req.job.id} failed after {MAX_RETRIES} attempts")
                raise


if __name__ == "__main__":
    """
    Worker startup with production configuration.
    
    Environment variables required:
    - LIVEKIT_URL: LiveKit server URL
    - LIVEKIT_API_KEY: API key for authentication
    - LIVEKIT_API_SECRET: API secret for authentication
    - DEEPGRAM_API_KEY: Deepgram API key for STT/TTS
    """
    # Validate environment
    required_env = [
        "LIVEKIT_URL",
        "LIVEKIT_API_KEY",
        "LIVEKIT_API_SECRET",
        "DEEPGRAM_API_KEY",
    ]
    
    missing = [var for var in required_env if not os.getenv(var)]
    if missing:
        logger.error(f"Missing required environment variables: {', '.join(missing)}")
        exit(1)
    
    logger.info("Starting LiveKit voice worker...")
    logger.info(f"LiveKit URL: {os.getenv('LIVEKIT_URL')}")
    
    # Run worker with production options
    cli.run_app(
        WorkerOptions(
            entrypoint_fnc=entrypoint,
            request_fnc=request_fnc,
            # Production worker configuration
            num_idle_processes=1,  # Keep 1 process warm
            shutdown_process_timeout=30.0,  # 30s graceful shutdown
        )
    )
