#!/usr/bin/env python3
"""
Test LangSmith Integration for Voice Context Hardening

Simple test script to verify LangSmith integration is working correctly.
"""
import asyncio
import logging
import os
import sys
import time

# Add project root to path
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from app.voice.langsmith_integration import initialize_voice_tracer, trace_asr_event, trace_performance
from app.voice.enhanced_asr import ASRResult, ConfidenceLevel

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


async def test_langsmith_integration():
    """Test LangSmith integration with sample data"""
    print("🧪 Testing LangSmith Integration for Voice Context Hardening")
    print("=" * 60)
    
    try:
        # Initialize voice tracer
        print("1. Initializing LangSmith voice tracer...")
        tracer = initialize_voice_tracer(
            project_name="voice-context-hardening-test",
            api_key=None,  # Use environment variable
            endpoint=None  # Use environment variable
        )
        
        if not tracer or not tracer.client:
            print("❌ LangSmith client not available. Check environment variables:")
            print("   - LANGSMITH_API_KEY")
            print("   - LANGSMITH_ENDPOINT (optional)")
            return False
        
        print("✅ LangSmith voice tracer initialized successfully")
        
        # Test ASR event tracing
        print("\n2. Testing ASR event tracing...")
        
        # Create sample ASR result
        asr_result = ASRResult(
            text="Hello, I need help with my insurance policy",
            confidence=0.85,
            is_final=True,
            timestamp=time.time(),
            confidence_level=ConfidenceLevel.HIGH,
            should_process=True,
            should_clarify=False,
            language="en"
        )
        
        # Trace ASR event
        await trace_asr_event(
            asr_result=asr_result,
            session_id="test-session-001",
            user_id="test-user-001",
            processing_time_ms=45.2,
            metadata={
                "test_case": "high_confidence_insurance_query",
                "component": "test_script"
            }
        )
        
        print("✅ ASR event traced successfully")
        
        # Test performance tracing
        print("\n3. Testing performance metric tracing...")
        
        await trace_performance(
            metric_name="test_latency",
            metric_value=123.45,
            metric_unit="milliseconds",
            session_id="test-session-001",
            user_id="test-user-001",
            component="test_script",
            metadata={
                "test_type": "integration_test",
                "timestamp": time.time()
            }
        )
        
        print("✅ Performance metric traced successfully")
        
        # Test confidence decision tracing
        print("\n4. Testing confidence decision tracing...")
        
        await tracer.trace_confidence_decision(
            confidence=0.85,
            decision="process",
            reasoning="High confidence (0.85) exceeds threshold (0.7)",
            session_id="test-session-001",
            user_id="test-user-001",
            thresholds={
                "confidence_threshold": 0.7,
                "fallback_threshold": 0.5
            },
            metadata={
                "test_case": "confidence_decision_test"
            }
        )
        
        print("✅ Confidence decision traced successfully")
        
        # Test agent handoff tracing
        print("\n5. Testing agent handoff tracing...")
        
        await tracer.trace_agent_handoff(
            from_agent="supervisor",
            to_agent="healthcare",
            context_transferred={
                "user_query": "insurance policy question",
                "confidence": 0.85,
                "language": "en"
            },
            session_id="test-session-001",
            user_id="test-user-001",
            handoff_reason="healthcare domain expertise required",
            metadata={
                "test_case": "agent_handoff_test"
            }
        )
        
        print("✅ Agent handoff traced successfully")
        
        # Test barge-in event tracing
        print("\n6. Testing barge-in event tracing...")
        
        await tracer.trace_barge_in_event(
            interrupted_content="I can help you with your insurance policy. Let me check your...",
            interruption_point=0.65,  # 65% through the response
            session_id="test-session-001",
            user_id="test-user-001",
            recovery_successful=True,
            metadata={
                "test_case": "barge_in_test",
                "interruption_type": "user_speech"
            }
        )
        
        print("✅ Barge-in event traced successfully")
        
        # Wait for traces to be flushed
        print("\n7. Waiting for traces to be flushed to LangSmith...")
        await asyncio.sleep(2)
        
        # Test analytics retrieval
        print("\n8. Testing analytics retrieval...")
        
        analytics = await tracer.get_conversation_analytics(
            session_id="test-session-001",
            time_range_hours=1
        )
        
        if "error" not in analytics:
            print("✅ Analytics retrieved successfully:")
            print(f"   Total events: {analytics.get('total_events', 0)}")
            print(f"   Event types: {analytics.get('event_types', {})}")
            print(f"   Success rate: {analytics.get('success_rate', 0):.2%}")
        else:
            print(f"⚠️  Analytics retrieval had issues: {analytics['error']}")
        
        # Cleanup
        print("\n9. Cleaning up...")
        await tracer.cleanup()
        
        print("\n🎉 All LangSmith integration tests passed!")
        print("\n🔗 View traces in LangSmith dashboard:")
        print("   https://smith.langchain.com/")
        print(f"   Project: voice-context-hardening-test")
        
        return True
        
    except Exception as e:
        print(f"❌ LangSmith integration test failed: {e}")
        logger.exception("Test failed with exception")
        return False


async def main():
    """Main test function"""
    success = await test_langsmith_integration()
    return 0 if success else 1


if __name__ == "__main__":
    exit_code = asyncio.run(main())
    sys.exit(exit_code)