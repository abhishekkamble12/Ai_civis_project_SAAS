"""
Enhanced ASR Engine with Confidence Thresholds

This module provides an enhanced ASR wrapper that adds:
- Configurable confidence thresholds (0.7 default, 0.5 fallback)
- Confidence-based processing decisions
- Partial recognition confidence tracking
- Real-time confidence assessment
- Integration with canonical conversation state

Requirements: 4.1, 4.4, 4.5, 9.1
"""
from __future__ import annotations

import asyncio
import logging
import time
from typing import Any, Dict, List, Optional, Callable, AsyncIterator
from dataclasses import dataclass
from enum import Enum

from livekit.plugins import deepgram
from livekit.agents import stt

from app.voice.state import VoiceConversationState

logger = logging.getLogger(__name__)


class ConfidenceLevel(str, Enum):
    """ASR confidence levels"""
    HIGH = "high"      # >= 0.7 - Process immediately
    MEDIUM = "medium"  # 0.5-0.7 - Wait for complete utterance
    LOW = "low"        # < 0.5 - Request clarification


@dataclass
class ASRResult:
    """Enhanced ASR result with confidence tracking"""
    text: str
    confidence: float
    is_final: bool
    timestamp: float
    confidence_level: ConfidenceLevel
    should_process: bool
    should_clarify: bool
    language: Optional[str] = None


class ASRConfig:
    """Configuration for enhanced ASR engine"""
    
    def __init__(
        self,
        confidence_threshold: float = 0.7,
        fallback_threshold: float = 0.5,
        partial_results: bool = True,
        language: str = "en",
        model: str = "nova-2-general",
        smart_format: bool = True,
        interim_results: bool = True,
        enable_langsmith_tracing: bool = True
    ):
        self.confidence_threshold = confidence_threshold
        self.fallback_threshold = fallback_threshold
        self.partial_results = partial_results
        self.language = language
        self.model = model
        self.smart_format = smart_format
        self.interim_results = interim_results
        self.enable_langsmith_tracing = enable_langsmith_tracing
        
        # Validate thresholds
        if not 0.0 <= fallback_threshold <= confidence_threshold <= 1.0:
            raise ValueError(
                f"Invalid thresholds: fallback_threshold ({fallback_threshold}) "
                f"must be <= confidence_threshold ({confidence_threshold}) "
                f"and both must be between 0.0 and 1.0"
            )


class EnhancedASREngine:
    """
    Enhanced ASR Engine with confidence thresholds and processing decisions.
    
    This wrapper enhances the base Deepgram STT with:
    - Configurable confidence thresholds
    - Confidence-based processing decisions
    - Partial recognition tracking
    - Real-time confidence assessment
    - Integration with voice conversation state
    """
    
    def __init__(
        self,
        config: ASRConfig,
        conversation_state: Optional[VoiceConversationState] = None,
        api_key: Optional[str] = None
    ):
        self.config = config
        self.conversation_state = conversation_state
        self._api_key = api_key
        
        # Initialize base Deepgram STT (allow None API key for testing)
        if api_key or not self._is_testing_mode():
            self._base_stt = deepgram.STT(
                model=config.model,
                language=config.language,
                smart_format=config.smart_format,
                interim_results=config.interim_results,
                api_key=api_key
            )
        else:
            # Mock STT for testing
            self._base_stt = None
            logger.info("Using mock STT for testing (no API key provided)")
        
        # Confidence tracking
        self._confidence_history: List[float] = []
        self._partial_results: List[ASRResult] = []
        self._session_active = False
        
        # Callbacks
        self._on_confidence_change: Optional[Callable[[ASRResult], None]] = None
        self._on_low_confidence: Optional[Callable[[ASRResult], None]] = None
        self._on_high_confidence: Optional[Callable[[ASRResult], None]] = None
        
        # LangSmith tracing setup
        if config.enable_langsmith_tracing:
            self._setup_langsmith_tracing()
        else:
            self._langsmith_client = None
        
        logger.info(
            f"Enhanced ASR initialized: confidence_threshold={config.confidence_threshold}, "
            f"fallback_threshold={config.fallback_threshold}, language={config.language}"
        )
    
    def _is_testing_mode(self) -> bool:
        """Check if we're in testing mode (no API key required)"""
        import os
        return (
            os.getenv("PYTEST_CURRENT_TEST") is not None or
            os.getenv("TESTING") == "1" or
            not os.getenv("DEEPGRAM_API_KEY")
        )
    
    def _setup_langsmith_tracing(self) -> None:
        """Setup LangSmith tracing for ASR evaluation and monitoring"""
        try:
            from app.voice.langsmith_integration import initialize_voice_tracer
            
            # Initialize the global voice tracer
            self._voice_tracer = initialize_voice_tracer(
                project_name="voice-context-hardening-asr",
                api_key=None,  # Will use environment variable
                endpoint=None  # Will use environment variable
            )
            
            if self._voice_tracer and self._voice_tracer.client:
                logger.info("LangSmith voice tracing enabled for ASR")
            else:
                logger.warning("LangSmith voice tracer initialized but client unavailable")
                self._voice_tracer = None
                
        except ImportError:
            logger.warning("LangSmith not available, voice tracing disabled")
            self._voice_tracer = None
        except Exception as e:
            logger.warning(f"Failed to setup LangSmith voice tracing: {e}")
            self._voice_tracer = None
    
    def set_confidence_callbacks(
        self,
        on_confidence_change: Optional[Callable[[ASRResult], None]] = None,
        on_low_confidence: Optional[Callable[[ASRResult], None]] = None,
        on_high_confidence: Optional[Callable[[ASRResult], None]] = None
    ) -> None:
        """Set callbacks for confidence level changes"""
        self._on_confidence_change = on_confidence_change
        self._on_low_confidence = on_low_confidence
        self._on_high_confidence = on_high_confidence
    
    async def recognize(
        self,
        audio_stream: AsyncIterator[bytes],
        language: Optional[str] = None
    ) -> AsyncIterator[ASRResult]:
        """
        Enhanced recognition with confidence thresholds.
        
        Args:
            audio_stream: Audio data stream
            language: Override language (optional)
            
        Yields:
            ASRResult with confidence assessment and processing decisions
        """
        self._session_active = True
        effective_language = language or self.config.language
        
        try:
            # Start base STT recognition
            async for result in self._base_stt.recognize(audio_stream, language=effective_language):
                # Extract confidence from result
                confidence = self._extract_confidence(result)
                
                # Create enhanced result
                enhanced_result = self._create_enhanced_result(
                    text=result.text,
                    confidence=confidence,
                    is_final=result.is_final,
                    language=effective_language
                )
                
                # Update conversation state if available
                if self.conversation_state:
                    self.conversation_state.update_confidence(
                        confidence=confidence,
                        text=result.text,
                        is_final=result.is_final
                    )
                
                # Track confidence history
                self._confidence_history.append(confidence)
                if len(self._confidence_history) > 100:  # Keep last 100 results
                    self._confidence_history = self._confidence_history[-100:]
                
                # Store partial result
                self._partial_results.append(enhanced_result)
                if len(self._partial_results) > 20:  # Keep last 20 results
                    self._partial_results = self._partial_results[-20:]
                
                # Trigger callbacks
                await self._trigger_callbacks(enhanced_result)
                
                # Log confidence for monitoring
                if enhanced_result.is_final:
                    logger.info(
                        f"ASR final result: confidence={confidence:.3f}, "
                        f"level={enhanced_result.confidence_level}, "
                        f"text='{result.text[:50]}...'"
                    )
                
                # Trace to LangSmith if enabled
                if self._voice_tracer and enhanced_result.is_final:
                    await self._trace_to_langsmith(enhanced_result)
                
                yield enhanced_result
                
        except Exception as e:
            logger.error(f"ASR recognition error: {e}", exc_info=True)
            raise
        finally:
            self._session_active = False
    
    def _extract_confidence(self, result: stt.SpeechEvent) -> float:
        """
        Extract confidence score from STT result.
        
        Deepgram provides confidence in the alternatives array.
        If not available, estimate based on result characteristics.
        """
        try:
            # Try to get confidence from Deepgram result
            if hasattr(result, 'alternatives') and result.alternatives:
                alternative = result.alternatives[0]
                if hasattr(alternative, 'confidence'):
                    return float(alternative.confidence)
            
            # Fallback: estimate confidence based on text characteristics
            return self._estimate_confidence(result.text)
            
        except Exception as e:
            logger.warning(f"Failed to extract confidence: {e}")
            return 0.5  # Default medium confidence
    
    def _estimate_confidence(self, text: str) -> float:
        """
        Estimate confidence based on text characteristics.
        
        This is a fallback when actual confidence is not available.
        """
        if not text or not text.strip():
            return 0.0
        
        # Simple heuristics for confidence estimation
        text = text.strip()
        
        # Length-based confidence (longer utterances tend to be more confident)
        length_factor = min(len(text) / 50.0, 1.0)  # Normalize to 50 chars
        
        # Word count factor (more words = higher confidence)
        word_count = len(text.split())
        word_factor = min(word_count / 10.0, 1.0)  # Normalize to 10 words
        
        # Character diversity (more diverse = higher confidence)
        unique_chars = len(set(text.lower()))
        diversity_factor = min(unique_chars / 20.0, 1.0)  # Normalize to 20 unique chars
        
        # Combine factors
        estimated_confidence = (length_factor + word_factor + diversity_factor) / 3.0
        
        # Ensure reasonable bounds
        return max(0.1, min(0.9, estimated_confidence))
    
    def _create_enhanced_result(
        self,
        text: str,
        confidence: float,
        is_final: bool,
        language: Optional[str] = None
    ) -> ASRResult:
        """Create enhanced ASR result with confidence assessment"""
        
        # Determine confidence level
        if confidence >= self.config.confidence_threshold:
            confidence_level = ConfidenceLevel.HIGH
            should_process = True
            should_clarify = False
        elif confidence >= self.config.fallback_threshold:
            confidence_level = ConfidenceLevel.MEDIUM
            should_process = is_final  # Only process final results for medium confidence
            should_clarify = False
        else:
            confidence_level = ConfidenceLevel.LOW
            should_process = False
            should_clarify = is_final  # Request clarification for final low-confidence results
        
        return ASRResult(
            text=text,
            confidence=confidence,
            is_final=is_final,
            timestamp=time.time(),
            confidence_level=confidence_level,
            should_process=should_process,
            should_clarify=should_clarify,
            language=language
        )
    
    async def _trigger_callbacks(self, result: ASRResult) -> None:
        """Trigger appropriate callbacks based on confidence level"""
        try:
            # Always trigger confidence change callback
            if self._on_confidence_change:
                self._on_confidence_change(result)
            
            # Trigger specific callbacks
            if result.confidence_level == ConfidenceLevel.LOW and self._on_low_confidence:
                self._on_low_confidence(result)
            elif result.confidence_level == ConfidenceLevel.HIGH and self._on_high_confidence:
                self._on_high_confidence(result)
                
        except Exception as e:
            logger.error(f"Error in confidence callback: {e}", exc_info=True)
    
    async def _trace_to_langsmith(self, result: ASRResult) -> None:
        """Trace ASR result to LangSmith for evaluation and monitoring"""
        if not self._voice_tracer:
            return
        
        try:
            # Calculate processing time (mock for now)
            processing_time_ms = 50.0  # This would be actual processing time
            
            # Get session info
            session_id = "unknown"
            user_id = "unknown"
            
            if self.conversation_state:
                session_id = self.conversation_state.session_id
                user_id = self.conversation_state.user_id
            
            # Trace ASR recognition event
            await self._voice_tracer.trace_asr_recognition(
                asr_result=result,
                session_id=session_id,
                user_id=user_id,
                processing_time_ms=processing_time_ms,
                metadata={
                    "model": self.config.model,
                    "language": self.config.language,
                    "thresholds": {
                        "confidence_threshold": self.config.confidence_threshold,
                        "fallback_threshold": self.config.fallback_threshold
                    }
                }
            )
            
            # Trace confidence decision
            decision = "process" if result.should_process else ("clarify" if result.should_clarify else "wait")
            reasoning = f"Confidence {result.confidence:.3f} is {result.confidence_level.value}"
            
            await self._voice_tracer.trace_confidence_decision(
                confidence=result.confidence,
                decision=decision,
                reasoning=reasoning,
                session_id=session_id,
                user_id=user_id,
                thresholds={
                    "confidence_threshold": self.config.confidence_threshold,
                    "fallback_threshold": self.config.fallback_threshold
                },
                metadata={
                    "text_length": len(result.text),
                    "is_final": result.is_final,
                    "language": result.language
                }
            )
            
        except Exception as e:
            logger.warning(f"Failed to trace to LangSmith: {e}")
    
    def get_confidence_stats(self) -> Dict[str, Any]:
        """Get confidence statistics for monitoring"""
        if not self._confidence_history:
            return {"status": "no_data"}
        
        history = self._confidence_history
        return {
            "current_confidence": history[-1] if history else 0.0,
            "average_confidence": sum(history) / len(history),
            "min_confidence": min(history),
            "max_confidence": max(history),
            "high_confidence_ratio": len([c for c in history if c >= self.config.confidence_threshold]) / len(history),
            "low_confidence_ratio": len([c for c in history if c < self.config.fallback_threshold]) / len(history),
            "total_results": len(history),
            "session_active": self._session_active
        }
    
    def get_recent_results(self, count: int = 10) -> List[ASRResult]:
        """Get recent ASR results for analysis"""
        return self._partial_results[-count:] if self._partial_results else []
    
    def reset_session(self) -> None:
        """Reset session state and clear history"""
        self._confidence_history.clear()
        self._partial_results.clear()
        self._session_active = False
        
        if self.conversation_state:
            self.conversation_state.partial_utterances.clear()
            self.conversation_state.current_asr_confidence = 0.0
        
        logger.info("ASR session reset")
    
    def update_config(self, **kwargs) -> None:
        """Update ASR configuration dynamically"""
        for key, value in kwargs.items():
            if hasattr(self.config, key):
                setattr(self.config, key, value)
                logger.info(f"Updated ASR config: {key}={value}")
            else:
                logger.warning(f"Unknown config parameter: {key}")
        
        # Validate thresholds after update
        if not 0.0 <= self.config.fallback_threshold <= self.config.confidence_threshold <= 1.0:
            logger.error("Invalid threshold configuration after update")
            raise ValueError("Invalid threshold configuration")


# Factory function for easy integration
def create_enhanced_asr(
    language: str = "en",
    confidence_threshold: float = 0.7,
    fallback_threshold: float = 0.5,
    conversation_state: Optional[VoiceConversationState] = None,
    api_key: Optional[str] = None,
    enable_langsmith: bool = True
) -> EnhancedASREngine:
    """
    Factory function to create enhanced ASR engine with sensible defaults.
    
    Args:
        language: Language code for recognition
        confidence_threshold: Minimum confidence for immediate processing
        fallback_threshold: Minimum confidence before requesting clarification
        conversation_state: Optional conversation state for integration
        api_key: Deepgram API key (optional, can use environment variable)
        enable_langsmith: Enable LangSmith tracing for evaluation
        
    Returns:
        Configured EnhancedASREngine instance
    """
    config = ASRConfig(
        confidence_threshold=confidence_threshold,
        fallback_threshold=fallback_threshold,
        language=language,
        enable_langsmith_tracing=enable_langsmith
    )
    
    return EnhancedASREngine(
        config=config,
        conversation_state=conversation_state,
        api_key=api_key
    )