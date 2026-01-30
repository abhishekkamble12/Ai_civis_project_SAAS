#!/usr/bin/env python3
"""
Voice Context Hardening System Evaluation Script

This script provides comprehensive evaluation of the voice context hardening system using LangSmith:
- ASR confidence accuracy evaluation
- Voice conversation flow analysis
- Agent context management evaluation
- Performance benchmarking
- Real-time monitoring dashboard
"""
from __future__ import annotations

import asyncio
import logging
import os
import sys
import time
from datetime import datetime, timedelta
from typing import Dict, List, Any, Optional

# Add project root to path
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from app.voice.langsmith_integration import (
    LangSmithVoiceTracer,
    VoiceConversationMetrics,
    ASREvaluationMetrics,
    initialize_voice_tracer
)
from app.voice.enhanced_asr import create_enhanced_asr, ASRResult, ConfidenceLevel
from app.voice.state import VoiceConversationState, UserProfile

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


class VoiceSystemEvaluator:
    """Comprehensive evaluator for voice context hardening system"""
    
    def __init__(self):
        self.tracer = initialize_voice_tracer(
            project_name="voice-context-hardening-evaluation",
            api_key=None,  # Use environment variable
            endpoint=None  # Use environment variable
        )
        
        if not self.tracer or not self.tracer.client:
            raise RuntimeError("LangSmith client not available. Check LANGSMITH_API_KEY environment variable.")
        
        logger.info("Voice system evaluator initialized with LangSmith")
    
    async def create_asr_evaluation_dataset(self) -> bool:
        """Create evaluation dataset for ASR confidence testing"""
        logger.info("Creating ASR evaluation dataset...")
        
        # Generate diverse test cases for ASR confidence evaluation
        examples = []
        
        # High confidence examples
        high_confidence_texts = [
            "Hello, how are you today?",
            "I need help with my healthcare insurance.",
            "Can you explain the legal requirements for this contract?",
            "What is the weather forecast for tomorrow?",
            "Please schedule a meeting for next Tuesday at 3 PM."
        ]
        
        for text in high_confidence_texts:
            examples.append({
                "inputs": {"text": text, "audio_quality": "high"},
                "outputs": {
                    "confidence": 0.85 + (len(text) / 1000),  # Simulate high confidence
                    "should_process": True,
                    "should_clarify": False,
                    "expected_level": "high"
                },
                "metadata": {"category": "high_confidence", "text_length": len(text)}
            })
        
        # Medium confidence examples
        medium_confidence_texts = [
            "Um, I think I need...",
            "The thing about, you know...",
            "Can you help with... uh...",
            "I'm looking for information on...",
            "What about the... the process?"
        ]
        
        for text in medium_confidence_texts:
            examples.append({
                "inputs": {"text": text, "audio_quality": "medium"},
                "outputs": {
                    "confidence": 0.55 + (len(text) / 2000),  # Simulate medium confidence
                    "should_process": False,  # Wait for final
                    "should_clarify": False,
                    "expected_level": "medium"
                },
                "metadata": {"category": "medium_confidence", "text_length": len(text)}
            })
        
        # Low confidence examples
        low_confidence_texts = [
            "Uh...",
            "Hmm, maybe...",
            "I... uh... well...",
            "The... um...",
            "..."
        ]
        
        for text in low_confidence_texts:
            examples.append({
                "inputs": {"text": text, "audio_quality": "low"},
                "outputs": {
                    "confidence": 0.2 + (len(text) / 5000),  # Simulate low confidence
                    "should_process": False,
                    "should_clarify": True,
                    "expected_level": "low"
                },
                "metadata": {"category": "low_confidence", "text_length": len(text)}
            })
        
        # Create dataset
        success = await self.tracer.create_evaluation_dataset(
            dataset_name="asr-confidence-evaluation",
            examples=examples,
            description="Evaluation dataset for ASR confidence processing accuracy"
        )
        
        if success:
            logger.info(f"Created ASR evaluation dataset with {len(examples)} examples")
        else:
            logger.error("Failed to create ASR evaluation dataset")
        
        return success
    
    async def create_conversation_evaluation_dataset(self) -> bool:
        """Create evaluation dataset for voice conversation flow"""
        logger.info("Creating conversation evaluation dataset...")
        
        examples = []
        
        # Successful conversation examples
        successful_conversations = [
            {
                "turns": [
                    {"user": "Hello, I need help with my insurance", "confidence": 0.9},
                    {"agent": "I can help you with insurance questions. What specific information do you need?"},
                    {"user": "What does my policy cover?", "confidence": 0.85},
                    {"agent": "Let me check your policy details..."}
                ],
                "metrics": {
                    "total_turns": 4,
                    "successful_turns": 4,
                    "interrupted_turns": 0,
                    "clarification_requests": 0,
                    "average_confidence": 0.875,
                    "agent_handoffs": 1,
                    "context_violations": 0
                }
            },
            {
                "turns": [
                    {"user": "I have a legal question", "confidence": 0.8},
                    {"agent": "I'll connect you with our legal expert..."},
                    {"user": "Thank you", "confidence": 0.95}
                ],
                "metrics": {
                    "total_turns": 3,
                    "successful_turns": 3,
                    "interrupted_turns": 0,
                    "clarification_requests": 0,
                    "average_confidence": 0.875,
                    "agent_handoffs": 1,
                    "context_violations": 0
                }
            }
        ]
        
        for i, conv in enumerate(successful_conversations):
            examples.append({
                "inputs": {"conversation_turns": conv["turns"]},
                "outputs": conv["metrics"],
                "metadata": {"category": "successful", "conversation_id": f"success_{i}"}
            })
        
        # Challenging conversation examples
        challenging_conversations = [
            {
                "turns": [
                    {"user": "Um... I need... uh...", "confidence": 0.3},
                    {"agent": "I didn't catch that clearly. Could you please repeat?"},
                    {"user": "I need help with insurance", "confidence": 0.8},
                    {"agent": "I can help you with insurance questions..."}
                ],
                "metrics": {
                    "total_turns": 4,
                    "successful_turns": 3,
                    "interrupted_turns": 0,
                    "clarification_requests": 1,
                    "average_confidence": 0.55,
                    "agent_handoffs": 0,
                    "context_violations": 0
                }
            }
        ]
        
        for i, conv in enumerate(challenging_conversations):
            examples.append({
                "inputs": {"conversation_turns": conv["turns"]},
                "outputs": conv["metrics"],
                "metadata": {"category": "challenging", "conversation_id": f"challenge_{i}"}
            })
        
        # Create dataset
        success = await self.tracer.create_evaluation_dataset(
            dataset_name="voice-conversation-evaluation",
            examples=examples,
            description="Evaluation dataset for voice conversation flow analysis"
        )
        
        if success:
            logger.info(f"Created conversation evaluation dataset with {len(examples)} examples")
        else:
            logger.error("Failed to create conversation evaluation dataset")
        
        return success
    
    async def run_asr_confidence_evaluation(self) -> Dict[str, Any]:
        """Run comprehensive ASR confidence evaluation"""
        logger.info("Running ASR confidence evaluation...")
        
        try:
            results = await self.tracer.evaluate_asr_confidence_accuracy(
                dataset_name="asr-confidence-evaluation",
                evaluation_config={
                    "confidence_thresholds": {
                        "high": 0.7,
                        "medium": 0.5,
                        "low": 0.0
                    },
                    "evaluation_timestamp": datetime.now().isoformat()
                }
            )
            
            logger.info("ASR confidence evaluation completed")
            return results
            
        except Exception as e:
            logger.error(f"ASR confidence evaluation failed: {e}")
            return {"error": str(e)}
    
    async def benchmark_performance(self) -> Dict[str, Any]:
        """Benchmark voice system performance"""
        logger.info("Running performance benchmarks...")
        
        # Create test conversation state
        user_profile = UserProfile(user_id="benchmark-user")
        conversation_state = VoiceConversationState(
            session_id="benchmark-session",
            user_id="benchmark-user",
            user_profile=user_profile
        )
        
        # Create enhanced ASR for testing
        enhanced_asr = create_enhanced_asr(
            language="en",
            confidence_threshold=0.7,
            fallback_threshold=0.5,
            conversation_state=conversation_state,
            enable_langsmith=True
        )
        
        # Performance metrics
        metrics = {
            "confidence_processing_time": [],
            "state_update_time": [],
            "callback_execution_time": [],
            "memory_usage": []
        }
        
        # Test confidence processing performance
        test_texts = [
            "Hello, how are you?",
            "I need help with my insurance policy.",
            "Can you explain the legal requirements?",
            "What is the weather forecast?",
            "Please schedule a meeting."
        ]
        
        for text in test_texts:
            # Test confidence processing
            start_time = time.time()
            
            result = enhanced_asr._create_enhanced_result(
                text=text,
                confidence=0.8,
                is_final=True,
                language="en"
            )
            
            processing_time = (time.time() - start_time) * 1000  # Convert to ms
            metrics["confidence_processing_time"].append(processing_time)
            
            # Test state update
            start_time = time.time()
            conversation_state.update_confidence(0.8, text, True)
            state_update_time = (time.time() - start_time) * 1000
            metrics["state_update_time"].append(state_update_time)
            
            # Trace performance metrics
            await self.tracer.trace_performance_metric(
                metric_name="confidence_processing_latency",
                metric_value=processing_time,
                metric_unit="milliseconds",
                session_id="benchmark-session",
                user_id="benchmark-user",
                component="enhanced_asr",
                metadata={"text_length": len(text)}
            )
        
        # Calculate summary statistics
        summary = {
            "avg_confidence_processing_ms": sum(metrics["confidence_processing_time"]) / len(metrics["confidence_processing_time"]),
            "max_confidence_processing_ms": max(metrics["confidence_processing_time"]),
            "avg_state_update_ms": sum(metrics["state_update_time"]) / len(metrics["state_update_time"]),
            "max_state_update_ms": max(metrics["state_update_time"]),
            "total_tests": len(test_texts),
            "benchmark_timestamp": datetime.now().isoformat()
        }
        
        logger.info(f"Performance benchmark completed: {summary}")
        return summary
    
    async def generate_analytics_report(self, hours: int = 24) -> Dict[str, Any]:
        """Generate comprehensive analytics report"""
        logger.info(f"Generating analytics report for last {hours} hours...")
        
        try:
            analytics = await self.tracer.get_conversation_analytics(
                time_range_hours=hours
            )
            
            # Add additional analysis
            if "error" not in analytics:
                analytics["report_generated"] = datetime.now().isoformat()
                analytics["time_range_hours"] = hours
                
                # Calculate derived metrics
                if analytics["total_events"] > 0:
                    analytics["events_per_hour"] = analytics["total_events"] / hours
                    
                    # Confidence quality score
                    conf_dist = analytics["confidence_distribution"]
                    total_conf_events = sum(conf_dist.values())
                    if total_conf_events > 0:
                        analytics["confidence_quality_score"] = (
                            conf_dist["high"] * 1.0 + 
                            conf_dist["medium"] * 0.6 + 
                            conf_dist["low"] * 0.2
                        ) / total_conf_events
            
            logger.info("Analytics report generated successfully")
            return analytics
            
        except Exception as e:
            logger.error(f"Failed to generate analytics report: {e}")
            return {"error": str(e)}
    
    async def run_comprehensive_evaluation(self) -> Dict[str, Any]:
        """Run comprehensive evaluation of the voice system"""
        logger.info("Starting comprehensive voice system evaluation...")
        
        results = {
            "evaluation_timestamp": datetime.now().isoformat(),
            "datasets_created": {},
            "asr_evaluation": {},
            "performance_benchmark": {},
            "analytics_report": {}
        }
        
        try:
            # Create evaluation datasets
            logger.info("Creating evaluation datasets...")
            results["datasets_created"]["asr"] = await self.create_asr_evaluation_dataset()
            results["datasets_created"]["conversation"] = await self.create_conversation_evaluation_dataset()
            
            # Run ASR evaluation
            logger.info("Running ASR confidence evaluation...")
            results["asr_evaluation"] = await self.run_asr_confidence_evaluation()
            
            # Run performance benchmarks
            logger.info("Running performance benchmarks...")
            results["performance_benchmark"] = await self.benchmark_performance()
            
            # Generate analytics report
            logger.info("Generating analytics report...")
            results["analytics_report"] = await self.generate_analytics_report()
            
            # Overall evaluation summary
            results["summary"] = {
                "datasets_created_successfully": all(results["datasets_created"].values()),
                "asr_evaluation_completed": "error" not in results["asr_evaluation"],
                "performance_benchmark_completed": "error" not in results["performance_benchmark"],
                "analytics_report_generated": "error" not in results["analytics_report"],
                "evaluation_duration_seconds": time.time() - results.get("start_time", time.time())
            }
            
            logger.info("Comprehensive evaluation completed successfully")
            
        except Exception as e:
            logger.error(f"Comprehensive evaluation failed: {e}")
            results["error"] = str(e)
        
        return results


async def main():
    """Main evaluation script"""
    print("🎤 Voice Context Hardening System Evaluation")
    print("=" * 50)
    
    try:
        # Initialize evaluator
        evaluator = VoiceSystemEvaluator()
        
        # Run comprehensive evaluation
        results = await evaluator.run_comprehensive_evaluation()
        
        # Display results
        print("\n📊 Evaluation Results:")
        print("-" * 30)
        
        if "error" in results:
            print(f"❌ Evaluation failed: {results['error']}")
            return
        
        summary = results.get("summary", {})
        
        print(f"✅ Datasets created: {summary.get('datasets_created_successfully', False)}")
        print(f"✅ ASR evaluation: {summary.get('asr_evaluation_completed', False)}")
        print(f"✅ Performance benchmark: {summary.get('performance_benchmark_completed', False)}")
        print(f"✅ Analytics report: {summary.get('analytics_report_generated', False)}")
        
        # Performance summary
        perf = results.get("performance_benchmark", {})
        if "error" not in perf:
            print(f"\n⚡ Performance Summary:")
            print(f"   Average confidence processing: {perf.get('avg_confidence_processing_ms', 0):.2f}ms")
            print(f"   Average state update: {perf.get('avg_state_update_ms', 0):.2f}ms")
        
        # Analytics summary
        analytics = results.get("analytics_report", {})
        if "error" not in analytics:
            print(f"\n📈 Analytics Summary:")
            print(f"   Total events: {analytics.get('total_events', 0)}")
            print(f"   Success rate: {analytics.get('success_rate', 0):.2%}")
            print(f"   Unique sessions: {analytics.get('unique_sessions', 0)}")
            print(f"   Confidence quality score: {analytics.get('confidence_quality_score', 0):.2f}")
        
        print(f"\n🕒 Evaluation completed in {summary.get('evaluation_duration_seconds', 0):.2f} seconds")
        print("\n🔗 View detailed results in LangSmith dashboard:")
        print("   https://smith.langchain.com/")
        
    except Exception as e:
        print(f"❌ Evaluation script failed: {e}")
        return 1
    
    return 0


if __name__ == "__main__":
    exit_code = asyncio.run(main())
    sys.exit(exit_code)