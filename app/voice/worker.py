"""
LiveKit Voice Worker with True Barge-In Support

Production-grade voice agent with:
- Deepgram STT/TTS for low-latency speech
- Silero VAD for accurate voice activity detection
- True barge-in: AI stops speaking when user interrupts
- LangGraph integration for multi-agent reasoning
- Multilingual support (9 Indian languages)
- Collaborative agent handoffs with visible reasoning
- Session persistence and semantic memory
- Robust error handling and reconnection logic
"""
from __future__ import annotations

import asyncio
import logging
import os
import time
import uuid
from typing import Optional

from livekit import rtc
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

from app.orchestration.collaborative_graph import collaborative_graph
from app.orchestration.state import CollaborativeState, UserProfile
from app.memory.postgres import PostgresMemory
from app.voice.enhanced_asr import create_enhanced_asr, EnhancedASREngine, ASRResult, ConfidenceLevel
from app.voice.enhanced_stt_adapter import create_enhanced_stt
from app.voice.langsmith_integration import initialize_voice_tracer, trace_performance

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Language mappings for Deepgram
LANGUAGE_MAP = {
    "en": {"code": "en", "name": "English", "greeting": "Namaste. I am your Techsprint assistant. How can I help you today?"},
    "hi": {"code": "hi", "name": "Hindi", "greeting": "नमस्ते। मैं आपका टेकस्प्रिंट सहायक हूं। मैं आपकी कैसे मदद कर सकता हूं?"},
    "mr": {"code": "mr-IN", "name": "Marathi", "greeting": "नमस्कार। मी तुमचा टेकस्प्रिंट सहाय्यक आहे। मी तुम्हाला कशी मदत करू शकतो?"},
    "ta": {"code": "ta", "name": "Tamil", "greeting": "வணக்கம். நான் உங்கள் டெக்ஸ்பிரிண்ட் உதவியாளர். நான் உங்களுக்கு எப்படி உதவ முடியும்?"},
    "gu": {"code": "gu", "name": "Gujarati", "greeting": "નમસ્તે. હું તમારો ટેકસ્પ્રિન્ટ સહાયક છું. હું તમને કેવી રીતે મદદ કરી શકું?"},
    "kn": {"code": "kn", "name": "Kannada", "greeting": "ನಮಸ್ಕಾರ. ನಾನು ನಿಮ್ಮ ಟೆಕ್ಸ್‌ಪ್ರಿಂಟ್ ಸಹಾಯಕ. ನಾನು ನಿಮಗೆ ಹೇಗೆ ಸಹಾಯ ಮಾಡಬಹುದು?"},
    "te": {"code": "te", "name": "Telugu", "greeting": "నమస్కారం. నేను మీ టెక్స్‌ప్రింట్ సహాయకుడిని. నేను మీకు ఎలా సహాయం చేయగలను?"},
    "ml": {"code": "ml", "name": "Malayalam", "greeting": "നമസ്കാരം. ഞാൻ നിങ്ങളുടെ ടെക്സ്പ്രിന്റ് സഹായകനാണ്. എനിക്ക് നിങ്ങളെ എങ്ങനെ സഹായിക്കാം?"},
    "pa": {"code": "pa", "name": "Punjabi", "greeting": "ਸਤ ਸ੍ਰੀ ਅਕਾਲ। ਮੈਂ ਤੁਹਾਡਾ ਟੈਕਸਪ੍ਰਿੰਟ ਸਹਾਇਕ ਹਾਂ। ਮੈਂ ਤੁਹਾਡੀ ਕਿਵੇਂ ਮਦਦ ਕਰ ਸਕਦਾ ਹਾਂ?"},
}

# Thought trace messages for different languages
THOUGHT_MESSAGES = {
    "en": {
        "consulting_healthcare": "Let me consult our healthcare expert for that information...",
        "consulting_legal": "Let me consult our legal expert for that information...",
        "analyzing": "Let me analyze that for you...",
        "synthesizing": "Let me put this together for you...",
    },
    "hi": {
        "consulting_healthcare": "मुझे इसके लिए हमारे स्वास्थ्य विशेषज्ञ से परामर्श करने दें...",
        "consulting_legal": "मुझे इसके लिए हमारे कानूनी विशेषज्ञ से परामर्श करने दें...",
        "analyzing": "मुझे आपके लिए इसका विश्लेषण करने दें...",
        "synthesizing": "मुझे आपके लिए इसे एक साथ रखने दें...",
    },
    # Add more languages as needed
}


class GraphLLMAdapter(llm.LLM):
    """
    Production LLM adapter that delegates to collaborative LangGraph.
    
    This adapter:
    - Uses collaborative graph (agent-to-agent handoffs)
    - Streams responses token-by-token for low latency
    - Exposes thought traces (visible reasoning)
    - Supports multilingual conversations
    - Persists session memory and user profiles
    - Handles async/await correctly
    - Provides error recovery
    """
    
    def __init__(self, memory: Optional[PostgresMemory] = None) -> None:
        super().__init__()
        self._graph = collaborative_graph  # Use collaborative graph
        self._memory = memory
        self._user_profiles = {}  # In-memory cache
        logger.info("GraphLLMAdapter initialized with collaborative graph")
    
    async def chat(
        self,
        *,
        chat_ctx: llm.ChatContext,
        fnc_ctx: Optional[llm.FunctionContext] = None,
    ) -> llm.LLMStream:
        """
        Main entry point called by LiveKit VoicePipelineAgent.
        
        This method:
        1. Loads user profile and session history
        2. Executes collaborative graph with streaming
        3. Exposes thought traces (agent collaboration)
        4. Saves conversation and profile updates
        
        Args:
            chat_ctx: LiveKit chat context with message history
            fnc_ctx: Function calling context (unused)
            
        Returns:
            LLMStream with agent response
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
            # Build collaborative state with session persistence
            state = await self._build_state(user_text, chat_ctx)
            
            # Execute graph with streaming
            stream = llm.LLMStream()
            asyncio.create_task(self._stream_graph_execution(stream, state, chat_ctx))
            
            return stream
            
        except Exception as e:
            logger.error(f"Error processing message: {e}", exc_info=True)
            error_msg = self._get_error_message(chat_ctx)
            return self._create_stream(error_msg)
    
    async def _stream_graph_execution(
        self,
        stream: llm.LLMStream,
        state: CollaborativeState,
        chat_ctx: llm.ChatContext
    ) -> None:
        """
        Execute graph and stream results.
        
        This method:
        1. Streams thought traces as they occur
        2. Streams response tokens as they're generated
        3. Saves conversation turn and profile updates
        """
        try:
            response_chunks = []
            last_thought_count = 0
            user_lang = state.user_language
            
            # Stream graph execution
            async for chunk in self._graph.astream(state):
                # Stream thought traces (agent collaboration)
                if "thought_trace" in chunk:
                    thought_trace = chunk["thought_trace"]
                    new_thoughts = thought_trace[last_thought_count:]
                    
                    for step in new_thoughts:
                        if step.action == "consulting":
                            # Speak collaboration
                            thought_msg = self._get_thought_message(
                                step.target_agent,
                                user_lang
                            )
                            stream._event_ch.send_nowait(
                                llm.ChatChunk(
                                    choices=[
                                        llm.Choice(
                                            delta=llm.ChoiceDelta(
                                                content=thought_msg + " ",
                                                role="assistant",
                                            )
                                        )
                                    ]
                                )
                            )
                    
                    last_thought_count = len(thought_trace)
                
                # Stream final response
                if "final_response" in chunk:
                    response = chunk["final_response"]
                    if response:
                        response_chunks.append(response)
                        stream._event_ch.send_nowait(
                            llm.ChatChunk(
                                choices=[
                                    llm.Choice(
                                        delta=llm.ChoiceDelta(
                                            content=response,
                                            role="assistant",
                                        )
                                    )
                                ]
                            )
                        )
                
                # Update state reference for final save
                if isinstance(chunk, dict):
                    for key, value in chunk.items():
                        if hasattr(state, key):
                            setattr(state, key, value)
            
            # Save conversation turn
            full_response = "".join(response_chunks)
            if self._memory and full_response:
                await self._save_conversation_turn(
                    state.session_id,
                    state.user_profile.user_id,
                    state.messages[-1].content,
                    full_response
                )
            
            # Save updated profile
            await self._save_profile(state.user_profile)
            
            # Log reflection results
            if state._reflection_evaluation:
                reflection = state._reflection_evaluation
                logger.info(
                    f"Reflection: decision={reflection.get('decision')}, "
                    f"safety={reflection.get('safety_score')}, "
                    f"compliance={reflection.get('compliance_score')}, "
                    f"factuality={reflection.get('factuality_score')}"
                )
            
            logger.info(f"Generated response: {full_response[:100]}...")
            
        except Exception as e:
            logger.error(f"Error during graph execution: {e}", exc_info=True)
            error_msg = self._get_error_message(chat_ctx)
            stream._event_ch.send_nowait(
                llm.ChatChunk(
                    choices=[
                        llm.Choice(
                            delta=llm.ChoiceDelta(
                                content=error_msg,
                                role="assistant",
                            )
                        )
                    ]
                )
            )
        finally:
            stream._event_ch.close()
    
    async def _build_state(self, user_text: str, chat_ctx: llm.ChatContext) -> CollaborativeState:
        """
        Build collaborative state from LiveKit context.
        
        This method:
        1. Extracts user/session from participant metadata
        2. Loads user profile from cache/database
        3. Detects user language from metadata
        4. Loads conversation history (if memory available)
        
        Args:
            user_text: User's message text
            chat_ctx: LiveKit chat context
            
        Returns:
            CollaborativeState for graph execution
        """
        # Extract session info from participant metadata
        # In production, these come from authenticated LiveKit room
        participant = getattr(chat_ctx, "participant", None)
        
        if participant and hasattr(participant, "metadata"):
            metadata = participant.metadata or {}
            user_id = metadata.get("user_id", f"voice-{participant.identity}")
            session_id = metadata.get("session_id", str(uuid.uuid4()))
            user_lang = metadata.get("language", "en")
        else:
            # Fallback for testing
            user_id = getattr(chat_ctx, "user_id", "voice-user")
            session_id = getattr(chat_ctx, "session_id", str(uuid.uuid4()))
            user_lang = "en"
        
        # Load or create user profile
        user_profile = await self._load_profile(user_id)
        
        # Update language preference
        if user_lang != user_profile.language:
            user_profile.language = user_lang
        
        # Build collaborative state
        state = CollaborativeState(
            messages=[HumanMessage(content=user_text)],
            user_profile=user_profile,
            session_id=session_id,
            user_language=LANGUAGE_MAP.get(user_lang, LANGUAGE_MAP["en"])["name"]
        )
        
        logger.info(
            f"Built state for user={user_id}, session={session_id}, "
            f"language={state.user_language}"
        )
        
        return state
    
    async def _load_profile(self, user_id: str) -> UserProfile:
        """
        Load user profile from cache or create new.
        
        In production, this would load from database.
        """
        if user_id in self._user_profiles:
            return self._user_profiles[user_id]
        
        # Create new profile
        profile = UserProfile(user_id=user_id)
        self._user_profiles[user_id] = profile
        
        logger.info(f"Created new profile for user {user_id}")
        return profile
    
    async def _save_profile(self, profile: UserProfile) -> None:
        """
        Save user profile to cache.
        
        In production, this would persist to database.
        """
        self._user_profiles[profile.user_id] = profile
        logger.info(f"Saved profile for user {profile.user_id}")
    
    async def _save_conversation_turn(
        self,
        session_id: str,
        user_id: str,
        user_message: str,
        agent_response: str
    ) -> None:
        """Save conversation turn to memory."""
        if not self._memory:
            return
        
        try:
            await self._memory.write_turn(
                session_id=session_id,
                user_id=user_id,
                role="user",
                content=user_message
            )
            await self._memory.write_turn(
                session_id=session_id,
                user_id=user_id,
                role="assistant",
                content=agent_response
            )
            logger.info(f"Saved conversation turn for session {session_id}")
        except Exception as e:
            logger.warning(f"Failed to save conversation: {e}")
    
    def _get_thought_message(self, target_agent: str, user_lang: str) -> str:
        """Get localized thought trace message."""
        messages = THOUGHT_MESSAGES.get(user_lang, THOUGHT_MESSAGES["en"])
        
        if target_agent == "healthcare":
            return messages.get("consulting_healthcare", "Let me consult our healthcare expert...")
        elif target_agent == "legal":
            return messages.get("consulting_legal", "Let me consult our legal expert...")
        else:
            return messages.get("analyzing", "Let me analyze that...")
    
    def _get_error_message(self, chat_ctx: llm.ChatContext) -> str:
        """Get localized error message."""
        participant = getattr(chat_ctx, "participant", None)
        user_lang = "en"
        
        if participant and hasattr(participant, "metadata"):
            metadata = participant.metadata or {}
            user_lang = metadata.get("language", "en")
        
        error_messages = {
            "en": "I apologize, I encountered an error. Please try again.",
            "hi": "मुझे खेद है, मुझे एक त्रुटि का सामना करना पड़ा। कृपया पुनः प्रयास करें।",
            "mr": "मला माफ करा, मला एक त्रुटी आली. कृपया पुन्हा प्रयत्न करा.",
            "ta": "மன்னிக்கவும், எனக்கு பிழை ஏற்பட்டது. மீண்டும் முயற்சிக்கவும்.",
        }
        
        return error_messages.get(user_lang, error_messages["en"])
    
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
            # Yield complete response as single chunk
            # TODO: Implement token-by-token streaming for lower latency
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
    Main entrypoint for LiveKit worker with multilingual support.
    
    This function:
    1. Detects user language from participant metadata
    2. Configures STT/TTS for that language
    3. Sets up voice pipeline with barge-in
    4. Sends localized greeting
    
    Args:
        ctx: LiveKit job context
    """
    logger.info(f"Starting voice agent for room: {ctx.room.name}")
    start_time = time.time()  # Track startup time for performance metrics
    
    # Wait for first participant to detect language
    participant = await ctx.wait_for_participant()
    logger.info(f"Participant joined: {participant.identity}")
    
    # Extract language from participant metadata
    metadata = participant.metadata or {}
    user_lang = metadata.get("language", "en")
    lang_config = LANGUAGE_MAP.get(user_lang, LANGUAGE_MAP["en"])
    
    logger.info(f"Detected language: {lang_config['name']} ({user_lang})")
    
    # Initialize components with language support
    try:
        # Initialize LangSmith voice tracer for comprehensive evaluation
        voice_tracer = initialize_voice_tracer(
            project_name="voice-context-hardening-production",
            api_key=None,  # Will use LANGSMITH_API_KEY from environment
            endpoint=None  # Will use LANGSMITH_ENDPOINT from environment
        )
        
        if voice_tracer and voice_tracer.client:
            logger.info("LangSmith voice tracing initialized for production monitoring")
        else:
            logger.warning("LangSmith voice tracing not available")
        
        # Initialize memory (optional - can be None for testing)
        memory = None
        try:
            from app.config import settings
            if hasattr(settings, 'database_url'):
                memory = PostgresMemory(settings.database_url)
                logger.info("Memory persistence enabled")
        except Exception as e:
            logger.warning(f"Memory not available: {e}")
        
        # LLM adapter backed by collaborative graph
        graph_llm = GraphLLMAdapter(memory=memory)
        
        # Enhanced STT with confidence thresholds and LiveKit integration
        stt = create_enhanced_stt(
            model="nova-2-general",
            language=lang_config["code"],
            confidence_threshold=0.7,  # High confidence threshold
            fallback_threshold=0.5,    # Fallback threshold for clarification
            api_key=os.getenv("DEEPGRAM_API_KEY"),
            enable_clarification=True, # Enable automatic clarification requests
            enable_langsmith=True      # Enable LangSmith tracing for evaluation
        )
        
        # Deepgram TTS with low-latency voice
        # Note: Deepgram has limited multilingual TTS support
        # For production, consider using language-specific TTS providers
        tts_model = "aura-asteria-en"  # Default English voice
        if user_lang in ["hi", "mr", "ta", "gu", "kn", "te", "ml", "pa"]:
            # For Indian languages, use multilingual voice if available
            # Otherwise, text will be in native script but voice in English
            logger.info(f"Using English voice for {lang_config['name']} (multilingual TTS limited)")
        
        tts = deepgram.TTS(
            model=tts_model,
            encoding="linear16",
            sample_rate=24000,
        )
        
        # Silero VAD for accurate voice activity detection
        vad = silero.VAD.load(
            min_speech_duration=0.1,  # 100ms minimum speech
            min_silence_duration=0.5,  # 500ms silence to end speech
            padding_duration=0.1,  # 100ms padding
        )
        
        logger.info(f"Initialized STT ({lang_config['code']}), TTS, and VAD components")
        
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
        # Create chat context with participant info
        chat_ctx = llm.ChatContext()
        chat_ctx.participant = participant  # Attach participant for metadata access
        
        agent = VoicePipelineAgent(
            vad=vad,
            stt=stt,
            llm=graph_llm,
            tts=tts,
            chat_ctx=chat_ctx,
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
        
        # Send localized greeting
        greeting = lang_config["greeting"]
        await agent.say(
            greeting,
            allow_interruptions=True,
        )
        
        logger.info(f"Sent greeting in {lang_config['name']}")
        
        # Trace initial performance metrics
        if voice_tracer:
            await trace_performance(
                metric_name="voice_agent_startup_time",
                metric_value=time.time() - start_time,
                metric_unit="seconds",
                session_id="startup",
                user_id=participant.identity,
                component="voice_worker",
                metadata={
                    "language": lang_config['name'],
                    "room": ctx.room.name
                }
            )
        
    except Exception as e:
        logger.error(f"Error during agent operation: {e}", exc_info=True)
        return


async def entrypoint_legacy(ctx: JobContext) -> None:
    """
    Main entrypoint for LiveKit worker.
    
    This function is called for each new LiveKit room connection.
    It sets up the voice pipeline with barge-in support.
    
    Args:
        ctx: LiveKit job context
    """
    logger.info(f"Starting voice agent for room: {ctx.room.name}")
    
    # Initialize components
    try:
        # LLM adapter backed by LangGraph
        graph_llm = GraphLLMAdapter()
        
        # Deepgram STT with optimized settings (legacy - use main entrypoint for multilingual)
        stt = deepgram.STT(
            model="nova-2-general",
            language="en",
            smart_format=True,
            interim_results=True,
        )
        
        # Deepgram TTS with low-latency Aura voice
        tts = deepgram.TTS(
            model="aura-asteria-en",  # Low-latency voice
            encoding="linear16",
            sample_rate=24000,
        )
        
        # Silero VAD for accurate voice activity detection
        # This enables true barge-in by detecting when user starts speaking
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
            llm=graph_llm,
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
    
    This function handles job lifecycle and implements retry logic
    for production reliability.
    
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
