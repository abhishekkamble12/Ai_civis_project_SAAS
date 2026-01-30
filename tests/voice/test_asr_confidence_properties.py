"""
Property-Based Tests for ASR Confidence Processing

Tests Property 8: ASR Confidence-Based Processing
Validates Requirements: 4.1, 4.4, 4.5

Property 8: For any ASR result, the Voice_System should request clarification 
when confidence is below threshold, wait for complete utterances when confidence 
is marginal, and proceed with immediate processing when confidence exceeds threshold.
"""
from __future__ import annotations

import asyncio
import pytest
from hypothesis import given, strategies as st, settings, assume
from typing import AsyncIterator, List
from unittest.mock import AsyncMock, MagicMock

from app.voice.enhanced_asr import (
    EnhancedASREngine, 
    ASRConfig, 
    ASRResult, 
    ConfidenceLevel,
    create_enhanced_asr
)
from app.voice.state import VoiceConversationState, UserProfile


# Test data generators
@st.composite
def asr_confidence_scenario(draw):
    """Generate ASR confidence test scenarios"""
    confidence = draw(st.floats(min_value=0.0, max_value=1.0))
    text = draw(st.text(min_size=1, max_size=100))
    is_final = draw(st.booleans())
    language = draw(st.sampled_from(["en", "hi", "es", "fr"]))
    
    return {
        "confidence": confidence,
        "text": text,
        "is_final": is_final,
        "language": language
    }


@st.composite
def asr_config_scenario(draw):
    """Generate ASR configuration scenarios"""
    fallback_threshold = draw(st.floats(min_value=0.0, max_value=0.8))
    confidence_threshold = draw(st.floats(min_value=fallback_threshold, max_value=1.0))
    
    return ASRConfig(
        confidence_threshold=confidence_threshold,
        fallback_threshold=fallback_threshold,
        language=draw(st.sampled_from(["en", "hi", "es"])),
        partial_results=draw(st.booleans())
    )


class TestASRConfidenceProperties:
    """Property-based tests for ASR confidence processing"""
    
    @given(asr_config_scenario(), asr_confidence_scenario())
    @settings(max_examples=100, deadline=30000)  # 100 iterations, 30s timeout
    def test_confidence_threshold_processing_property(self, config, scenario):
        """
        Feature: voice-context-hardening, Property 8: ASR Confidence-Based Processing
        
        Property: For any ASR result, the system should make correct processing 
        decisions based on confidence thresholds.
        """
        # Create enhanced ASR result
        engine = EnhancedASREngine(config)
        
        result = engine._create_enhanced_result(
            text=scenario["text"],
            confidence=scenario["confidence"],
            is_final=scenario["is_final"],
            language=scenario["language"]
        )
        
        # Property: High confidence should enable immediate processing
        if scenario["confidence"] >= config.confidence_threshold:
            assert result.confidence_level == ConfidenceLevel.HIGH
            assert result.should_process is True
            assert result.should_clarify is False
        
        # Property: Low confidence should trigger clarification for final results
        elif scenario["confidence"] < config.fallback_threshold:
            assert result.confidence_level == ConfidenceLevel.LOW
            assert result.should_process is False
            if scenario["is_final"]:
                assert result.should_clarify is True
            else:
                assert result.should_clarify is False
        
        # Property: Medium confidence should wait for final results
        else:
            assert result.confidence_level == ConfidenceLevel.MEDIUM
            assert result.should_process == scenario["is_final"]
            assert result.should_clarify is False
    
    @given(st.lists(asr_confidence_scenario(), min_size=1, max_size=20))
    @settings(max_examples=100, deadline=30000)
    def test_confidence_consistency_property(self, scenarios):
        """
        Property: Confidence processing decisions should be consistent 
        across multiple ASR results with same parameters.
        """
        config = ASRConfig(confidence_threshold=0.7, fallback_threshold=0.5)
        engine = EnhancedASREngine(config)
        
        # Process all scenarios
        results = []
        for scenario in scenarios:
            result = engine._create_enhanced_result(
                text=scenario["text"],
                confidence=scenario["confidence"],
                is_final=scenario["is_final"],
                language=scenario["language"]
            )
            results.append((scenario, result))
        
        # Property: Same confidence + is_final should yield same decisions
        decision_map = {}
        for scenario, result in results:
            key = (scenario["confidence"], scenario["is_final"])
            expected_decision = (
                result.confidence_level,
                result.should_process,
                result.should_clarify
            )
            
            if key in decision_map:
                assert decision_map[key] == expected_decision, \
                    f"Inconsistent decision for confidence={scenario['confidence']}, " \
                    f"is_final={scenario['is_final']}"
            else:
                decision_map[key] = expected_decision
    
    @given(asr_config_scenario())
    @settings(max_examples=100, deadline=30000)
    def test_threshold_boundary_property(self, config):
        """
        Property: Confidence decisions should be correct at threshold boundaries.
        """
        engine = EnhancedASREngine(config)
        
        # Test at exact thresholds
        test_confidences = [
            config.fallback_threshold - 0.001,  # Just below fallback
            config.fallback_threshold,          # At fallback
            config.fallback_threshold + 0.001,  # Just above fallback
            config.confidence_threshold - 0.001, # Just below confidence
            config.confidence_threshold,         # At confidence
            config.confidence_threshold + 0.001  # Just above confidence
        ]
        
        for confidence in test_confidences:
            if 0.0 <= confidence <= 1.0:  # Valid confidence range
                result = engine._create_enhanced_result(
                    text="test",
                    confidence=confidence,
                    is_final=True,
                    language="en"
                )
                
                # Property: Boundaries should be handled correctly
                if confidence >= config.confidence_threshold:
                    assert result.confidence_level == ConfidenceLevel.HIGH
                    assert result.should_process is True
                elif confidence >= config.fallback_threshold:
                    assert result.confidence_level == ConfidenceLevel.MEDIUM
                    assert result.should_process is True  # Final result
                else:
                    assert result.confidence_level == ConfidenceLevel.LOW
                    assert result.should_clarify is True  # Final low confidence
    
    @given(st.floats(min_value=0.0, max_value=1.0))
    @settings(max_examples=100, deadline=30000)
    def test_conversation_state_update_property(self, confidence):
        """
        Property: Conversation state should be updated correctly with confidence data.
        """
        # Create conversation state
        user_profile = UserProfile(user_id="test-user")
        conversation_state = VoiceConversationState(
            session_id="test-session",
            user_id="test-user",
            user_profile=user_profile
        )
        
        config = ASRConfig()
        engine = EnhancedASREngine(config, conversation_state=conversation_state)
        
        # Update confidence
        test_text = "test utterance"
        is_final = True
        
        conversation_state.update_confidence(confidence, test_text, is_final)
        
        # Property: State should reflect confidence update
        assert conversation_state.current_asr_confidence == confidence
        assert len(conversation_state.partial_utterances) > 0
        
        latest_utterance = conversation_state.partial_utterances[-1]
        assert latest_utterance["text"] == test_text
        assert latest_utterance["confidence"] == confidence
        assert latest_utterance["is_final"] == is_final
        
        # Property: Confidence status should match thresholds
        expected_status = conversation_state.get_confidence_status()
        if confidence >= config.confidence_threshold:
            assert expected_status == "high"
        elif confidence >= config.fallback_threshold:
            assert expected_status == "medium"
        else:
            assert expected_status == "low"
    
    @given(st.lists(st.floats(min_value=0.0, max_value=1.0), min_size=1, max_size=50))
    @settings(max_examples=100, deadline=30000)
    def test_confidence_statistics_property(self, confidence_values):
        """
        Property: Confidence statistics should accurately reflect confidence history.
        """
        config = ASRConfig()
        engine = EnhancedASREngine(config)
        
        # Simulate confidence history
        engine._confidence_history = confidence_values.copy()
        
        stats = engine.get_confidence_stats()
        
        # Property: Statistics should be mathematically correct
        assert stats["current_confidence"] == confidence_values[-1]
        assert abs(stats["average_confidence"] - (sum(confidence_values) / len(confidence_values))) < 0.001
        assert stats["min_confidence"] == min(confidence_values)
        assert stats["max_confidence"] == max(confidence_values)
        assert stats["total_results"] == len(confidence_values)
        
        # Property: Ratios should be between 0 and 1
        assert 0.0 <= stats["high_confidence_ratio"] <= 1.0
        assert 0.0 <= stats["low_confidence_ratio"] <= 1.0
        
        # Property: Ratios should match actual counts
        high_count = len([c for c in confidence_values if c >= config.confidence_threshold])
        low_count = len([c for c in confidence_values if c < config.fallback_threshold])
        
        expected_high_ratio = high_count / len(confidence_values)
        expected_low_ratio = low_count / len(confidence_values)
        
        assert abs(stats["high_confidence_ratio"] - expected_high_ratio) < 0.001
        assert abs(stats["low_confidence_ratio"] - expected_low_ratio) < 0.001
    
    @given(asr_config_scenario())
    @settings(max_examples=100, deadline=30000)
    def test_config_validation_property(self, config):
        """
        Property: ASR configuration should always maintain valid threshold relationships.
        """
        # Property: Fallback threshold should be <= confidence threshold
        assert config.fallback_threshold <= config.confidence_threshold
        
        # Property: Both thresholds should be in valid range
        assert 0.0 <= config.fallback_threshold <= 1.0
        assert 0.0 <= config.confidence_threshold <= 1.0
        
        # Property: Engine should initialize successfully with valid config
        engine = EnhancedASREngine(config)
        assert engine.config.confidence_threshold == config.confidence_threshold
        assert engine.config.fallback_threshold == config.fallback_threshold
    
    def test_invalid_config_property(self):
        """
        Property: Invalid configurations should be rejected.
        """
        # Property: Invalid threshold relationships should raise ValueError
        with pytest.raises(ValueError):
            ASRConfig(confidence_threshold=0.5, fallback_threshold=0.7)  # Inverted
        
        with pytest.raises(ValueError):
            ASRConfig(confidence_threshold=1.5, fallback_threshold=0.5)  # Out of range
        
        with pytest.raises(ValueError):
            ASRConfig(confidence_threshold=0.7, fallback_threshold=-0.1)  # Negative
    
    @given(st.text(min_size=0, max_size=200))
    @settings(max_examples=100, deadline=30000)
    def test_confidence_estimation_property(self, text):
        """
        Property: Confidence estimation should produce reasonable values for any text.
        """
        config = ASRConfig()
        engine = EnhancedASREngine(config)
        
        estimated_confidence = engine._estimate_confidence(text)
        
        # Property: Estimated confidence should be in valid range
        assert 0.0 <= estimated_confidence <= 1.0
        
        # Property: Empty text should have low confidence
        if not text or not text.strip():
            assert estimated_confidence == 0.0
        else:
            # Property: Non-empty text should have some confidence
            assert estimated_confidence > 0.0
    
    @pytest.mark.asyncio
    async def test_callback_invocation_property(self):
        """
        Property: Confidence callbacks should be invoked correctly based on confidence levels.
        """
        config = ASRConfig(confidence_threshold=0.7, fallback_threshold=0.5)
        engine = EnhancedASREngine(config)
        
        # Setup callback mocks
        on_confidence_change = MagicMock()
        on_low_confidence = MagicMock()
        on_high_confidence = MagicMock()
        
        engine.set_confidence_callbacks(
            on_confidence_change=on_confidence_change,
            on_low_confidence=on_low_confidence,
            on_high_confidence=on_high_confidence
        )
        
        # Test high confidence
        high_result = ASRResult(
            text="test",
            confidence=0.8,
            is_final=True,
            timestamp=0.0,
            confidence_level=ConfidenceLevel.HIGH,
            should_process=True,
            should_clarify=False
        )
        
        await engine._trigger_callbacks(high_result)
        
        # Property: High confidence should trigger both general and high callbacks
        on_confidence_change.assert_called_once_with(high_result)
        on_high_confidence.assert_called_once_with(high_result)
        on_low_confidence.assert_not_called()
        
        # Reset mocks
        on_confidence_change.reset_mock()
        on_high_confidence.reset_mock()
        on_low_confidence.reset_mock()
        
        # Test low confidence
        low_result = ASRResult(
            text="test",
            confidence=0.3,
            is_final=True,
            timestamp=0.0,
            confidence_level=ConfidenceLevel.LOW,
            should_process=False,
            should_clarify=True
        )
        
        await engine._trigger_callbacks(low_result)
        
        # Property: Low confidence should trigger both general and low callbacks
        on_confidence_change.assert_called_once_with(low_result)
        on_low_confidence.assert_called_once_with(low_result)
        on_high_confidence.assert_not_called()


# Integration property tests
class TestASRIntegrationProperties:
    """Integration property tests for ASR with voice pipeline"""
    
    def test_factory_function_property(self):
        """
        Property: Factory function should create properly configured ASR engines.
        """
        # Test with defaults
        engine = create_enhanced_asr()
        assert engine.config.confidence_threshold == 0.7
        assert engine.config.fallback_threshold == 0.5
        assert engine.config.language == "en"
        
        # Test with custom parameters
        engine = create_enhanced_asr(
            language="hi",
            confidence_threshold=0.8,
            fallback_threshold=0.6
        )
        assert engine.config.confidence_threshold == 0.8
        assert engine.config.fallback_threshold == 0.6
        assert engine.config.language == "hi"
    
    @given(st.sampled_from(["en", "hi", "es", "fr", "de"]))
    @settings(max_examples=20, deadline=30000)
    def test_multilingual_support_property(self, language):
        """
        Property: ASR should support multiple languages consistently.
        """
        engine = create_enhanced_asr(language=language)
        
        # Property: Language should be set correctly
        assert engine.config.language == language
        
        # Property: Engine should handle language-specific results
        result = engine._create_enhanced_result(
            text="test text",
            confidence=0.8,
            is_final=True,
            language=language
        )
        
        assert result.language == language
        assert result.confidence_level == ConfidenceLevel.HIGH  # 0.8 > 0.7


if __name__ == "__main__":
    # Run property tests
    pytest.main([__file__, "-v", "--tb=short"])