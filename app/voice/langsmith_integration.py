"""
LangSmith Integration for Voice Context Hardening

This module provides comprehensive LangSmith integration for:
- ASR confidence evaluation and tracing
- Voice conversation flow monitoring
- Agent context management evaluation
- Performance metrics tracking
- Real-time voice interaction analysis
"""
from __future__ import annotations

import asyncio
import logging
import time
import uuid
from datetime import datetime
from typing import Any, Dict, List, Optional, Union
from dataclasses import dataclass, asdict
from enum import Enum

from langsmith import Client
from langsmith.schemas import Run, Example
from langsmith.evaluation import evaluate

from app.voice.enhanced_asr import ASRResult, ConfidenceLevel
from app.voice.state import VoiceConversationState

logger = logging.getLogger(__name__)


class VoiceEventType(str, Enum):
    """Types of voice events to trace"""
    ASR_RECOGNITION = "asr_recognition"
    CONFIDENCE_DECISION = "confidence_decision"
    AGENT_HANDOFF = "agent_handoff"
    CONTEXT_INJECTION = "context_injection"
    VOICE_CONVERSATION = "voice_conversation"
    BARGE_IN = "barge_in"
    CLARIFICATION_REQUEST = "clarification_request"
    PERFORMANCE_METRIC = "performance_metric"


@dataclass
class VoiceTraceData:
    """Structured data for voice event tracing"""
    event_type: VoiceEventType
    session_id: str
    user_id: str
    timestamp: float
    data: Dict[str, Any]
    metadata: Dict[str, Any]
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary for LangSmith"""
        return {
            "event_type": self.event_type.value,
            "session_id": self.session_id,
            "user_id": self.user_id,
            "timestamp": self.timestamp,
            "datetime": datetime.fromtimestamp(self.timestamp).isoformat(),
            "data": self.data,
            "metadata": self.metadata
        }


@dataclass
class ASREvaluationMetrics:
    """Metrics for ASR evaluation"""
    confidence_accuracy: float
    processing_decision_accuracy: float
    clarification_precision: float
    clarification_recall: float
    latency_ms: float
    throughput_events_per_second: float


@dataclass
class VoiceConversationMetrics:
    """Metrics for voice conversation evaluation"""
    total_turns: int
    successful_turns: int
    interrupted_turns: int
    clarification_requests: int
    average_confidence: float
    conversation_duration_seconds: float
    agent_handoffs: int
    context_violations: int


class LangSmithVoiceTracer:
    """
    LangSmith integration for voice context hardening evaluation and tracing.
    
    This class provides:
    - Real-time voice event tracing
    - ASR confidence evaluation
    - Voice conversation flow analysis
    - Performance metrics collection
    - Automated evaluation datasets
    """
    
    def __init__(
        self,
        project_name: str = "voice-context-hardening",
        api_key: Optional[str] = None,
        endpoint: Optional[str] = None,
        enable_async_tracing: bool = True
    ):
        self.project_name = project_name
        self.enable_async_tracing = enable_async_tracing
        
        # Initialize LangSmith client
        try:
            import os
            self.client = Client(
                api_key=api_key or os.getenv("LANGSMITH_API_KEY"),
                api_url=endpoint or os.getenv("LANGSMITH_ENDPOINT", "https://api.smith.langchain.com")
            )
            logger.info(f"LangSmith tracer initialized for project: {project_name}")
        except Exception as e:
            logger.error(f"Failed to initialize LangSmith client: {e}")
            self.client = None
        
        # Trace buffers for batch processing
        self._trace_buffer: List[VoiceTraceData] = []
        self._buffer_size = 100
        self._last_flush = time.time()
        self._flush_interval = 30.0  # seconds
        
        # Evaluation datasets
        self._asr_evaluation_dataset = "asr-confidence-evaluation"
        self._conversation_evaluation_dataset = "voice-conversation-evaluation"
        
        # Start background flush task
        if self.enable_async_tracing and self.client:
            asyncio.create_task(self._background_flush())
    
    async def trace_asr_recognition(
        self,
        asr_result: ASRResult,
        session_id: str,
        user_id: str,
        processing_time_ms: float,
        metadata: Optional[Dict[str, Any]] = None
    ) -> None:
        """
        Trace ASR recognition event with confidence analysis.
        
        Args:
            asr_result: Enhanced ASR result with confidence data
            session_id: Voice session identifier
            user_id: User identifier
            processing_time_ms: Processing time in milliseconds
            metadata: Additional metadata
        """
        if not self.client:
            return
        
        trace_data = VoiceTraceData(
            event_type=VoiceEventType.ASR_RECOGNITION,
            session_id=session_id,
            user_id=user_id,
            timestamp=time.time(),
            data={
                "text": asr_result.text,
                "confidence": asr_result.confidence,
                "confidence_level": asr_result.confidence_level.value,
                "is_final": asr_result.is_final,
                "should_process": asr_result.should_process,
                "should_clarify": asr_result.should_clarify,
                "language": asr_result.language,
                "processing_time_ms": processing_time_ms
            },
            metadata=metadata or {}
        )
        
        await self._add_trace(trace_data)
    
    async def trace_confidence_decision(
        self,
        confidence: float,
        decision: str,
        reasoning: str,
        session_id: str,
        user_id: str,
        thresholds: Dict[str, float],
        metadata: Optional[Dict[str, Any]] = None
    ) -> None:
        """
        Trace confidence-based processing decision.
        
        Args:
            confidence: ASR confidence score
            decision: Processing decision (process, wait, clarify)
            reasoning: Reasoning for the decision
            session_id: Voice session identifier
            user_id: User identifier
            thresholds: Confidence thresholds used
            metadata: Additional metadata
        """
        if not self.client:
            return
        
        trace_data = VoiceTraceData(
            event_type=VoiceEventType.CONFIDENCE_DECISION,
            session_id=session_id,
            user_id=user_id,
            timestamp=time.time(),
            data={
                "confidence": confidence,
                "decision": decision,
                "reasoning": reasoning,
                "thresholds": thresholds,
                "confidence_level": self._get_confidence_level(confidence, thresholds)
            },
            metadata=metadata or {}
        )
        
        await self._add_trace(trace_data)
    
    async def trace_voice_conversation(
        self,
        conversation_state: VoiceConversationState,
        turn_data: Dict[str, Any],
        metrics: VoiceConversationMetrics,
        metadata: Optional[Dict[str, Any]] = None
    ) -> None:
        """
        Trace complete voice conversation turn.
        
        Args:
            conversation_state: Current conversation state
            turn_data: Data for this conversation turn
            metrics: Conversation metrics
            metadata: Additional metadata
        """
        if not self.client:
            return
        
        trace_data = VoiceTraceData(
            event_type=VoiceEventType.VOICE_CONVERSATION,
            session_id=conversation_state.session_id,
            user_id=conversation_state.user_id,
            timestamp=time.time(),
            data={
                "turn_data": turn_data,
                "metrics": asdict(metrics),
                "current_agent": conversation_state.current_agent,
                "stream_state": conversation_state.current_stream_state.value,
                "language": conversation_state.language_context.detected_language,
                "confidence_status": conversation_state.get_confidence_status()
            },
            metadata=metadata or {}
        )
        
        await self._add_trace(trace_data)
    
    async def trace_agent_handoff(
        self,
        from_agent: str,
        to_agent: str,
        context_transferred: Dict[str, Any],
        session_id: str,
        user_id: str,
        handoff_reason: str,
        metadata: Optional[Dict[str, Any]] = None
    ) -> None:
        """
        Trace agent handoff event.
        
        Args:
            from_agent: Source agent identifier
            to_agent: Target agent identifier
            context_transferred: Context data transferred
            session_id: Voice session identifier
            user_id: User identifier
            handoff_reason: Reason for handoff
            metadata: Additional metadata
        """
        if not self.client:
            return
        
        trace_data = VoiceTraceData(
            event_type=VoiceEventType.AGENT_HANDOFF,
            session_id=session_id,
            user_id=user_id,
            timestamp=time.time(),
            data={
                "from_agent": from_agent,
                "to_agent": to_agent,
                "context_transferred": context_transferred,
                "handoff_reason": handoff_reason,
                "context_size": len(str(context_transferred))
            },
            metadata=metadata or {}
        )
        
        await self._add_trace(trace_data)
    
    async def trace_barge_in_event(
        self,
        interrupted_content: str,
        interruption_point: float,
        session_id: str,
        user_id: str,
        recovery_successful: bool,
        metadata: Optional[Dict[str, Any]] = None
    ) -> None:
        """
        Trace barge-in interruption event.
        
        Args:
            interrupted_content: Content that was interrupted
            interruption_point: Point in content where interruption occurred
            session_id: Voice session identifier
            user_id: User identifier
            recovery_successful: Whether recovery was successful
            metadata: Additional metadata
        """
        if not self.client:
            return
        
        trace_data = VoiceTraceData(
            event_type=VoiceEventType.BARGE_IN,
            session_id=session_id,
            user_id=user_id,
            timestamp=time.time(),
            data={
                "interrupted_content": interrupted_content,
                "interruption_point": interruption_point,
                "recovery_successful": recovery_successful,
                "content_length": len(interrupted_content)
            },
            metadata=metadata or {}
        )
        
        await self._add_trace(trace_data)
    
    async def trace_performance_metric(
        self,
        metric_name: str,
        metric_value: float,
        metric_unit: str,
        session_id: str,
        user_id: str,
        component: str,
        metadata: Optional[Dict[str, Any]] = None
    ) -> None:
        """
        Trace performance metric.
        
        Args:
            metric_name: Name of the metric
            metric_value: Metric value
            metric_unit: Unit of measurement
            session_id: Voice session identifier
            user_id: User identifier
            component: Component that generated the metric
            metadata: Additional metadata
        """
        if not self.client:
            return
        
        trace_data = VoiceTraceData(
            event_type=VoiceEventType.PERFORMANCE_METRIC,
            session_id=session_id,
            user_id=user_id,
            timestamp=time.time(),
            data={
                "metric_name": metric_name,
                "metric_value": metric_value,
                "metric_unit": metric_unit,
                "component": component
            },
            metadata=metadata or {}
        )
        
        await self._add_trace(trace_data)
    
    async def evaluate_asr_confidence_accuracy(
        self,
        dataset_name: Optional[str] = None,
        evaluation_config: Optional[Dict[str, Any]] = None
    ) -> Dict[str, Any]:
        """
        Evaluate ASR confidence accuracy using LangSmith evaluation framework.
        
        Args:
            dataset_name: Name of evaluation dataset
            evaluation_config: Configuration for evaluation
            
        Returns:
            Evaluation results
        """
        if not self.client:
            return {"error": "LangSmith client not available"}
        
        dataset_name = dataset_name or self._asr_evaluation_dataset
        
        try:
            # Define evaluation metrics
            def confidence_accuracy_evaluator(run: Run, example: Example) -> Dict[str, Any]:
                """Evaluate confidence accuracy"""
                if not run.outputs or not example.outputs:
                    return {"score": 0.0, "key": "confidence_accuracy"}
                
                predicted_confidence = run.outputs.get("confidence", 0.0)
                actual_confidence = example.outputs.get("confidence", 0.0)
                
                # Calculate accuracy based on confidence level classification
                predicted_level = self._classify_confidence(predicted_confidence)
                actual_level = self._classify_confidence(actual_confidence)
                
                accuracy = 1.0 if predicted_level == actual_level else 0.0
                
                return {
                    "score": accuracy,
                    "key": "confidence_accuracy",
                    "predicted_level": predicted_level,
                    "actual_level": actual_level
                }
            
            def processing_decision_evaluator(run: Run, example: Example) -> Dict[str, Any]:
                """Evaluate processing decision accuracy"""
                if not run.outputs or not example.outputs:
                    return {"score": 0.0, "key": "processing_decision"}
                
                predicted_decision = run.outputs.get("should_process", False)
                actual_decision = example.outputs.get("should_process", False)
                
                accuracy = 1.0 if predicted_decision == actual_decision else 0.0
                
                return {
                    "score": accuracy,
                    "key": "processing_decision",
                    "predicted": predicted_decision,
                    "actual": actual_decision
                }
            
            # Run evaluation
            results = evaluate(
                lambda inputs: self._mock_asr_prediction(inputs),
                data=dataset_name,
                evaluators=[confidence_accuracy_evaluator, processing_decision_evaluator],
                experiment_prefix="asr-confidence-eval",
                metadata=evaluation_config or {}
            )
            
            logger.info(f"ASR confidence evaluation completed: {results}")
            return results
            
        except Exception as e:
            logger.error(f"ASR evaluation failed: {e}")
            return {"error": str(e)}
    
    async def create_evaluation_dataset(
        self,
        dataset_name: str,
        examples: List[Dict[str, Any]],
        description: str = ""
    ) -> bool:
        """
        Create evaluation dataset in LangSmith.
        
        Args:
            dataset_name: Name of the dataset
            examples: List of example data
            description: Dataset description
            
        Returns:
            Success status
        """
        if not self.client:
            return False
        
        try:
            # Create dataset
            dataset = self.client.create_dataset(
                dataset_name=dataset_name,
                description=description
            )
            
            # Add examples
            for example in examples:
                self.client.create_example(
                    dataset_id=dataset.id,
                    inputs=example.get("inputs", {}),
                    outputs=example.get("outputs", {}),
                    metadata=example.get("metadata", {})
                )
            
            logger.info(f"Created evaluation dataset '{dataset_name}' with {len(examples)} examples")
            return True
            
        except Exception as e:
            logger.error(f"Failed to create evaluation dataset: {e}")
            return False
    
    async def get_conversation_analytics(
        self,
        session_id: Optional[str] = None,
        user_id: Optional[str] = None,
        time_range_hours: int = 24
    ) -> Dict[str, Any]:
        """
        Get conversation analytics from LangSmith traces.
        
        Args:
            session_id: Filter by session ID
            user_id: Filter by user ID
            time_range_hours: Time range for analysis
            
        Returns:
            Analytics data
        """
        if not self.client:
            return {"error": "LangSmith client not available"}
        
        try:
            # Query traces
            filters = {
                "project_name": self.project_name,
                "start_time": datetime.now().timestamp() - (time_range_hours * 3600)
            }
            
            if session_id:
                filters["metadata.session_id"] = session_id
            if user_id:
                filters["metadata.user_id"] = user_id
            
            runs = list(self.client.list_runs(**filters))
            
            # Analyze traces
            analytics = {
                "total_events": len(runs),
                "event_types": {},
                "confidence_distribution": {"high": 0, "medium": 0, "low": 0},
                "average_processing_time": 0.0,
                "success_rate": 0.0,
                "sessions": set(),
                "users": set()
            }
            
            processing_times = []
            successful_events = 0
            
            for run in runs:
                # Event type distribution
                event_type = run.extra.get("event_type", "unknown")
                analytics["event_types"][event_type] = analytics["event_types"].get(event_type, 0) + 1
                
                # Confidence distribution
                if "confidence_level" in run.outputs:
                    level = run.outputs["confidence_level"]
                    if level in analytics["confidence_distribution"]:
                        analytics["confidence_distribution"][level] += 1
                
                # Processing time
                if "processing_time_ms" in run.outputs:
                    processing_times.append(run.outputs["processing_time_ms"])
                
                # Success tracking
                if run.status == "success":
                    successful_events += 1
                
                # Session and user tracking
                if "session_id" in run.extra:
                    analytics["sessions"].add(run.extra["session_id"])
                if "user_id" in run.extra:
                    analytics["users"].add(run.extra["user_id"])
            
            # Calculate averages
            if processing_times:
                analytics["average_processing_time"] = sum(processing_times) / len(processing_times)
            
            if runs:
                analytics["success_rate"] = successful_events / len(runs)
            
            analytics["unique_sessions"] = len(analytics["sessions"])
            analytics["unique_users"] = len(analytics["users"])
            
            # Convert sets to counts for JSON serialization
            del analytics["sessions"]
            del analytics["users"]
            
            return analytics
            
        except Exception as e:
            logger.error(f"Failed to get conversation analytics: {e}")
            return {"error": str(e)}
    
    async def _add_trace(self, trace_data: VoiceTraceData) -> None:
        """Add trace to buffer for batch processing"""
        self._trace_buffer.append(trace_data)
        
        # Flush if buffer is full
        if len(self._trace_buffer) >= self._buffer_size:
            await self._flush_traces()
    
    async def _flush_traces(self) -> None:
        """Flush trace buffer to LangSmith"""
        if not self.client or not self._trace_buffer:
            return
        
        try:
            # Create runs for all traces
            for trace_data in self._trace_buffer:
                try:
                    run_id = str(uuid.uuid4())
                    
                    self.client.create_run(
                        id=run_id,
                        name=f"voice_{trace_data.event_type.value}",
                        run_type="llm",
                        inputs={"event_type": trace_data.event_type.value},
                        outputs=trace_data.data,
                        project_name=self.project_name,
                        extra=trace_data.metadata,
                        start_time=datetime.fromtimestamp(trace_data.timestamp),
                        end_time=datetime.fromtimestamp(trace_data.timestamp + 0.001)  # Minimal duration
                    )
                except Exception as trace_error:
                    logger.warning(f"Failed to create individual trace: {trace_error}")
                    continue
            
            logger.debug(f"Flushed {len(self._trace_buffer)} traces to LangSmith")
            self._trace_buffer.clear()
            self._last_flush = time.time()
            
        except Exception as e:
            logger.error(f"Failed to flush traces to LangSmith: {e}")
            # Don't clear buffer on error - will retry later
    
    async def _background_flush(self) -> None:
        """Background task to periodically flush traces"""
        while True:
            try:
                await asyncio.sleep(self._flush_interval)
                
                # Flush if interval has passed
                if time.time() - self._last_flush >= self._flush_interval:
                    await self._flush_traces()
                    
            except Exception as e:
                logger.error(f"Background flush error: {e}")
    
    def _get_confidence_level(self, confidence: float, thresholds: Dict[str, float]) -> str:
        """Get confidence level based on thresholds"""
        if confidence >= thresholds.get("confidence_threshold", 0.7):
            return "high"
        elif confidence >= thresholds.get("fallback_threshold", 0.5):
            return "medium"
        else:
            return "low"
    
    def _classify_confidence(self, confidence: float) -> str:
        """Classify confidence into levels"""
        if confidence >= 0.7:
            return "high"
        elif confidence >= 0.5:
            return "medium"
        else:
            return "low"
    
    def _mock_asr_prediction(self, inputs: Dict[str, Any]) -> Dict[str, Any]:
        """Mock ASR prediction for evaluation"""
        # This would be replaced with actual ASR prediction logic
        text = inputs.get("text", "")
        confidence = len(text) / 100.0  # Simple mock confidence
        confidence = min(max(confidence, 0.0), 1.0)
        
        return {
            "confidence": confidence,
            "should_process": confidence >= 0.7,
            "should_clarify": confidence < 0.5
        }
    
    async def cleanup(self) -> None:
        """Cleanup resources and flush remaining traces"""
        if self._trace_buffer:
            await self._flush_traces()
        logger.info("LangSmith voice tracer cleanup completed")


# Global tracer instance
_global_tracer: Optional[LangSmithVoiceTracer] = None


def get_voice_tracer() -> Optional[LangSmithVoiceTracer]:
    """Get global voice tracer instance"""
    return _global_tracer


def initialize_voice_tracer(
    project_name: str = "voice-context-hardening",
    api_key: Optional[str] = None,
    endpoint: Optional[str] = None
) -> LangSmithVoiceTracer:
    """Initialize global voice tracer"""
    global _global_tracer
    
    if _global_tracer is None:
        _global_tracer = LangSmithVoiceTracer(
            project_name=project_name,
            api_key=api_key,
            endpoint=endpoint
        )
    
    return _global_tracer


# Convenience functions for common tracing operations
async def trace_asr_event(
    asr_result: ASRResult,
    session_id: str,
    user_id: str,
    processing_time_ms: float,
    metadata: Optional[Dict[str, Any]] = None
) -> None:
    """Convenience function to trace ASR events"""
    tracer = get_voice_tracer()
    if tracer:
        await tracer.trace_asr_recognition(
            asr_result, session_id, user_id, processing_time_ms, metadata
        )


async def trace_conversation_turn(
    conversation_state: VoiceConversationState,
    turn_data: Dict[str, Any],
    metrics: VoiceConversationMetrics,
    metadata: Optional[Dict[str, Any]] = None
) -> None:
    """Convenience function to trace conversation turns"""
    tracer = get_voice_tracer()
    if tracer:
        await tracer.trace_voice_conversation(
            conversation_state, turn_data, metrics, metadata
        )


async def trace_performance(
    metric_name: str,
    metric_value: float,
    metric_unit: str,
    session_id: str,
    user_id: str,
    component: str,
    metadata: Optional[Dict[str, Any]] = None
) -> None:
    """Convenience function to trace performance metrics"""
    tracer = get_voice_tracer()
    if tracer:
        await tracer.trace_performance_metric(
            metric_name, metric_value, metric_unit, session_id, user_id, component, metadata
        )