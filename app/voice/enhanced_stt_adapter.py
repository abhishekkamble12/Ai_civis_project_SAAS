"""
Enhanced STT Adapter for LiveKit Integration

This adapter integrates the EnhancedASREngine with LiveKit's STT interface,
providing confidence-based processing while maintaining compatibility.
"""
from __future__ import annotations

import asyncio
import logging
from typing import AsyncIterator, Optional

from livekit.agents import stt
from livekit.plugins import deepgram

from app.voice.enhanced_asr import EnhancedASREngine, ASRResult, ConfidenceLevel, ASRConfig
from app.voice.state import VoiceConversationState

logger = logging.getLogger(__name__)


class EnhancedSTT(stt.STT):
    """
    LiveKit STT implementation that uses enhanced confidence-based processing.
    
    This implementation:
    - Uses Deepgram STT as the base engine
    - Adds confidence thresholds and processing decisions
    - Provides clarification requests for low-confidence results
    - Integrates with conversation state management
    """
    
    def __init__(
        self,
        *,
        model: str = "nova-2-general",
        language: str = "en",
        confidence_threshold: float = 0.7,
        fallback_threshold: float = 0.5,
        smart_format: bool = True,
        interim_results: bool = True,
        api_key: Optional[str] = None,
        conversation_state: Optional[VoiceConversationState] = None,
        enable_clarification: bool = True,
        enable_langsmith: bool = True
    ):
        super().__init__(
            capabilities=stt.STTCapabilities(
                streaming=True,
                interim_results=interim_results
            )
        )
        
        # Configuration
        self._model = model
        self._language = language
        self._confidence_threshold = confidence_threshold
        self._fallback_threshold = fallback_threshold
        self._smart_format = smart_format
        self._interim_results = interim_results
        self._api_key = api_key
        self._conversation_state = conversation_state
        self._clarification_enabled = enable_clarification
        self._enable_langsmith = enable_langsmith
        
        # Base Deepgram STT
        self._base_stt = deepgram.STT(
            model=model,
            language=language,
            smart_format=smart_format,
            interim_results=interim_results,
            api_key=api_key
        )
        
        # Confidence tracking
        self._confidence_history: list[float] = []
        self._last_result: Optional[ASRResult] = None
        self._clarification_requested = False
        
        # LangSmith setup
        if enable_langsmith:
            self._setup_langsmith()
        else:
            self._voice_tracer = None
        
        logger.info(
            f"Enhanced STT initialized: model={model}, language={language}, "
            f"confidence_threshold={confidence_threshold}, fallback_threshold={fallback_threshold}"
        )
    
    def _setup_langsmith(self) -> None:
        """Setup LangSmith tracing for STT evaluation"""
        try:
            from app.voice.langsmith_integration import initialize_voice_tracer
            
            # Initialize the global voice tracer
            self._voice_tracer = initialize_voice_tracer(
                project_name="voice-context-hardening-stt",
                api_key=None,  # Will use environment variable
                endpoint=None  # Will use environment variable
            )
            
            if self._voice_tracer and self._voice_tracer.client:
                logger.info("LangSmith voice tracing enabled for STT")
            else:
                logger.warning("LangSmith voice tracer initialized but client unavailable")
                self._voice_tracer = None
                
        except ImportError:
            logger.warning("LangSmith not available")
            self._voice_tracer = None
        except Exception as e:
            logger.warning(f"Failed to setup LangSmith: {e}")
            self._voice_tracer = None
    
    async def recognize(
        self,
        buffer: stt.SpeechStream,
        *,
        language: Optional[str] = None
    ) -> AsyncIterator[stt.SpeechEvent]:
        """
        Enhanced recognition with confidence-based processing.
        
        Args:
            buffer: Audio stream buffer
            language: Override language (optional)
            
        Yields:
            SpeechEvent with confidence-enhanced processing
        """
        effective_language = language or self._language
        
        try:
            # Use base STT for recognition
            async for event in self._base_stt.recognize(buffer, language=effective_language):
                # Process with confidence enhancement
                enhanced_event = await self._enhance_speech_event(event, effective_language)
                
                if enhanced_event:
                    yield enhanced_event
                    
        except Exception as e:
            logger.error(f"Enhanced STT recognition error: {e}", exc_info=True)
            raise
    
    async def _enhance_speech_event(
        self, 
        event: stt.SpeechEvent, 
        language: str
    ) -> Optional[stt.SpeechEvent]:
        """
        Enhance speech event with confidence-based processing.
        
        Args:
            event: Original speech event from base STT
            language: Language code
            
        Returns:
            Enhanced speech event or None if filtered
        """
        try:
            if not event.alternatives:
                return event
            
            # Get primary alternative
            primary_alt = event.alternatives[0]
            text = primary_alt.text
            
            # Extract or estimate confidence
            confidence = self._extract_confidence(primary_alt)
            
            # Create enhanced result for processing
            asr_result = ASRResult(
                text=text,
                confidence=confidence,
                is_final=(event.type == stt.SpeechEventType.FINAL_TRANSCRIPT),
                timestamp=asyncio.get_event_loop().time(),
                confidence_level=self._get_confidence_level(confidence),
                should_process=self._should_process(confidence, event.type == stt.SpeechEventType.FINAL_TRANSCRIPT),
                should_clarify=self._should_clarify(confidence, event.type == stt.SpeechEventType.FINAL_TRANSCRIPT),
                language=language
            )
            
            self._last_result = asr_result
            
            # Update conversation state
            if self._conversation_state:
                self._conversation_state.update_confidence(
                    confidence=confidence,
                    text=text,
                    is_final=asr_result.is_final
                )
            
            # Track confidence
            self._confidence_history.append(confidence)
            if len(self._confidence_history) > 100:
                self._confidence_history = self._confidence_history[-100:]
            
            # Handle low confidence
            if asr_result.should_clarify and self._clarification_enabled:
                await self._request_clarification(asr_result)
                return None  # Filter out low confidence results
            
            # Handle medium confidence - only pass final results
            if (asr_result.confidence_level == ConfidenceLevel.MEDIUM and 
                not asr_result.is_final):
                logger.debug(f"Waiting for final result (medium confidence: {confidence:.3f})")
                return None
            
            # Only pass results that should be processed
            if not asr_result.should_process:
                return None
            
            # Enhance the event with confidence metadata
            enhanced_event = self._create_enhanced_event(event, asr_result)
            
            # Trace to LangSmith if enabled
            if self._voice_tracer and asr_result.is_final:
                asyncio.create_task(self._trace_to_langsmith(asr_result))
            
            return enhanced_event
            
        except Exception as e:
            logger.error(f"Error enhancing speech event: {e}", exc_info=True)
            return event  # Return original event to avoid breaking pipeline
    
    def _extract_confidence(self, alternative: stt.SpeechData) -> float:
        """Extract confidence from speech alternative"""
        try:
            if hasattr(alternative, 'confidence') and alternative.confidence is not None:
                return float(alternative.confidence)
            
            # Fallback: estimate confidence
            return self._estimate_confidence(alternative.text)
            
        except Exception:
            return 0.5  # Default medium confidence
    
    def _estimate_confidence(self, text: str) -> float:
        """Estimate confidence based on text characteristics"""
        if not text or not text.strip():
            return 0.0
        
        text = text.strip()
        
        # Simple heuristics
        length_factor = min(len(text) / 50.0, 1.0)
        word_factor = min(len(text.split()) / 10.0, 1.0)
        unique_chars = len(set(text.lower()))
        diversity_factor = min(unique_chars / 20.0, 1.0)
        
        estimated = (length_factor + word_factor + diversity_factor) / 3.0
        return max(0.1, min(0.9, estimated))
    
    def _get_confidence_level(self, confidence: float) -> ConfidenceLevel:
        """Get confidence level based on thresholds"""
        if confidence >= self._confidence_threshold:
            return ConfidenceLevel.HIGH
        elif confidence >= self._fallback_threshold:
            return ConfidenceLevel.MEDIUM
        else:
            return ConfidenceLevel.LOW
    
    def _should_process(self, confidence: float, is_final: bool) -> bool:
        """Determine if result should be processed"""
        if confidence >= self._confidence_threshold:
            return True  # High confidence - always process
        elif confidence >= self._fallback_threshold:
            return is_final  # Medium confidence - only final results
        else:
            return False  # Low confidence - don't process
    
    def _should_clarify(self, confidence: float, is_final: bool) -> bool:
        """Determine if clarification should be requested"""
        return confidence < self._fallback_threshold and is_final
    
    def _create_enhanced_event(
        self, 
        original_event: stt.SpeechEvent, 
        asr_result: ASRResult
    ) -> stt.SpeechEvent:
        """Create enhanced speech event with confidence metadata"""
        
        # Create enhanced alternative
        enhanced_alt = stt.SpeechData(
            text=asr_result.text,
            confidence=asr_result.confidence,
            language=asr_result.language
        )
        
        # Create enhanced event
        enhanced_event = stt.SpeechEvent(
            type=original_event.type,
            alternatives=[enhanced_alt]
        )
        
        # Add confidence metadata
        enhanced_event.confidence = asr_result.confidence
        enhanced_event.confidence_level = asr_result.confidence_level.value
        enhanced_event.should_process = asr_result.should_process
        
        logger.debug(
            f"Enhanced speech event: confidence={asr_result.confidence:.3f}, "
            f"level={asr_result.confidence_level.value}, "
            f"final={asr_result.is_final}"
        )
        
        return enhanced_event
    
    async def _request_clarification(self, asr_result: ASRResult) -> None:
        """Request clarification for low-confidence results"""
        if self._clarification_requested:
            return
        
        self._clarification_requested = True
        
        logger.info(
            f"Low confidence detected: {asr_result.confidence:.3f} - "
            f"'{asr_result.text}' (requesting clarification)"
        )
        
        # Clear low confidence input from conversation state
        if self._conversation_state:
            self._conversation_state.current_user_input = None
        
        # Reset flag after delay
        asyncio.create_task(self._reset_clarification_flag())
    
    async def _reset_clarification_flag(self) -> None:
        """Reset clarification flag after delay"""
        await asyncio.sleep(3.0)
        self._clarification_requested = False
    
    async def _trace_to_langsmith(self, asr_result: ASRResult) -> None:
        """Trace ASR result to LangSmith for evaluation and monitoring"""
        if not self._voice_tracer:
            return
        
        try:
            # Calculate processing time (mock for now)
            processing_time_ms = 75.0  # This would be actual processing time
            
            # Get session info
            session_id = "unknown"
            user_id = "unknown"
            
            if self._conversation_state:
                session_id = self._conversation_state.session_id
                user_id = self._conversation_state.user_id
            
            # Trace STT recognition event
            await self._voice_tracer.trace_asr_recognition(
                asr_result=asr_result,
                session_id=session_id,
                user_id=user_id,
                processing_time_ms=processing_time_ms,
                metadata={
                    "component": "enhanced_stt",
                    "model": self._model,
                    "language": self._language,
                    "thresholds": {
                        "confidence_threshold": self._confidence_threshold,
                        "fallback_threshold": self._fallback_threshold
                    }
                }
            )
            
        except Exception as e:
            logger.warning(f"Failed to trace STT to LangSmith: {e}")
    
    def get_confidence_stats(self) -> dict:
        """Get confidence statistics"""
        if not self._confidence_history:
            return {"status": "no_data"}
        
        history = self._confidence_history
        return {
            "current_confidence": history[-1],
            "average_confidence": sum(history) / len(history),
            "min_confidence": min(history),
            "max_confidence": max(history),
            "high_confidence_ratio": len([c for c in history if c >= self._confidence_threshold]) / len(history),
            "low_confidence_ratio": len([c for c in history if c < self._fallback_threshold]) / len(history),
            "total_results": len(history)
        }
    
    def get_last_result(self) -> Optional[ASRResult]:
        """Get last ASR result"""
        return self._last_result
    
    def reset_session(self) -> None:
        """Reset session state"""
        self._confidence_history.clear()
        self._last_result = None
        self._clarification_requested = False
        logger.info("Enhanced STT session reset")


def create_enhanced_stt(
    *,
    model: str = "nova-2-general",
    language: str = "en",
    confidence_threshold: float = 0.7,
    fallback_threshold: float = 0.5,
    api_key: Optional[str] = None,
    conversation_state: Optional[VoiceConversationState] = None,
    enable_clarification: bool = True,
    enable_langsmith: bool = True
) -> EnhancedSTT:
    """
    Factory function to create enhanced STT for LiveKit integration.
    
    Args:
        model: Deepgram model to use
        language: Language code for recognition
        confidence_threshold: Minimum confidence for immediate processing
        fallback_threshold: Minimum confidence before requesting clarification
        api_key: Deepgram API key (optional)
        conversation_state: Optional conversation state for integration
        enable_clarification: Enable automatic clarification requests
        enable_langsmith: Enable LangSmith tracing
        
    Returns:
        Configured EnhancedSTT instance
    """
    return EnhancedSTT(
        model=model,
        language=language,
        confidence_threshold=confidence_threshold,
        fallback_threshold=fallback_threshold,
        api_key=api_key,
        conversation_state=conversation_state,
        enable_clarification=enable_clarification,
        enable_langsmith=enable_langsmith
    )