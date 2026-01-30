"""
Canonical Voice Conversation State Manager

This module provides the single source of truth for voice conversations,
fixing context fragmentation and ensuring proper state persistence.
"""
from __future__ import annotations

import asyncio
import logging
import uuid
from datetime import datetime
from typing import Any, Dict, List, Optional, Union
from enum import Enum

from langchain_core.messages import BaseMessage, HumanMessage, AIMessage
from pydantic import BaseModel, Field

from app.orchestration.state import (
    CollaborativeState, 
    UserProfile, 
    ThoughtStep, 
    AgentHandoff,
    RAGContext
)

logger = logging.getLogger(__name__)


class StreamState(str, Enum):
    """Voice stream states"""
    IDLE = "idle"
    LISTENING = "listening"
    PROCESSING = "processing"
    SPEAKING = "speaking"
    INTERRUPTED = "interrupted"
    ERROR = "error"


class LanguageContext(BaseModel):
    """Language context for multilingual voice sessions"""
    detected_language: str = "en"
    user_preference: str = "en"
    stt_language: str = "en"
    tts_voice: str = "aura-asteria-en"
    translation_needed: bool = False
    
    def update_from_metadata(self, metadata: Dict[str, Any]) -> None:
        """Update language context from participant metadata"""
        if "language" in metadata:
            self.user_preference = metadata["language"]
            self.detected_language = metadata["language"]
            self.stt_language = metadata["language"]
            
            # Update TTS voice based on language
            voice_map = {
                "en": "aura-asteria-en",
                "hi": "aura-asteria-en",  # Fallback to English
                "es": "aura-asteria-en",  # Add more as available
            }
            self.tts_voice = voice_map.get(self.user_preference, "aura-asteria-en")
            
            # Determine if translation is needed
            self.translation_needed = self.user_preference != "en"


class VoiceConversationState(BaseModel):
    """
    Canonical state for voice conversations - Single Source of Truth
    
    This replaces fragmented state management across voice pipeline
    and provides consistent context for all voice operations.
    """
    # Core identifiers
    session_id: str
    user_id: str
    room_name: Optional[str] = None
    
    # User profile and conversation
    user_profile: UserProfile
    conversation_history: List[BaseMessage] = Field(default_factory=list)
    
    # Agent context and collaboration
    agent_context: Dict[str, Any] = Field(default_factory=dict)
    current_agent: Optional[str] = None
    handoff_queue: List[AgentHandoff] = Field(default_factory=list)
    handoff_responses: Dict[str, str] = Field(default_factory=dict)
    thought_trace: List[ThoughtStep] = Field(default_factory=list)
    
    # RAG and knowledge context
    rag_context: RAGContext = Field(default_factory=RAGContext)
    shared_context: str = ""
    
    # Voice-specific state
    current_stream_state: StreamState = StreamState.IDLE
    language_context: LanguageContext = Field(default_factory=LanguageContext)
    
    # Current interaction
    current_user_input: Optional[str] = None
    current_agent_response: Optional[str] = None
    partial_response_chunks: List[str] = Field(default_factory=list)
    
    # Interruption handling
    was_interrupted: bool = False
    interruption_point: Optional[str] = None
    resume_context: Optional[str] = None
    
    # Timestamps and metadata
    created_at: datetime = Field(default_factory=datetime.now)
    last_updated: datetime = Field(default_factory=datetime.now)
    
    # ASR confidence tracking
    current_asr_confidence: float = 0.0
    partial_utterances: List[Dict[str, Any]] = Field(default_factory=list)
    confidence_threshold: float = 0.7  # Default confidence threshold
    fallback_threshold: float = 0.5    # Fallback threshold for clarification
    
    # Turn and session management
    current_turn_id: Optional[str] = None
    turn_start_time: Optional[datetime] = None
    
    def update_confidence(self, confidence: float, text: str, is_final: bool = False) -> None:
        """Update ASR confidence and track partial utterances"""
        self.current_asr_confidence = confidence
        self.last_updated = datetime.now()
        
        # Track partial utterance
        utterance = {
            "text": text,
            "confidence": confidence,
            "is_final": is_final,
            "timestamp": datetime.now().isoformat()
        }
        self.partial_utterances.append(utterance)
        
        # Keep only recent partial utterances (last 10)
        if len(self.partial_utterances) > 10:
            self.partial_utterances = self.partial_utterances[-10:]
    
    def should_process_utterance(self) -> bool:
        """Determine if current utterance should be processed based on confidence"""
        return self.current_asr_confidence >= self.confidence_threshold
    
    def should_request_clarification(self) -> bool:
        """Determine if clarification should be requested due to low confidence"""
        return self.current_asr_confidence < self.fallback_threshold
    
    def get_confidence_status(self) -> str:
        """Get human-readable confidence status"""
        if self.current_asr_confidence >= self.confidence_threshold:
            return "high"
        elif self.current_asr_confidence >= self.fallback_threshold:
            return "medium"
        else:
            return "low"