"""
Property-Based Tests for ASR Confidence Processing

This module implements property-based tests for the Enhanced ASR Engine
to validate universal properties that should hold across all voice interactions.

Feature: voice-context-hardening, Property 8: ASR Confidence-Based Processing
**Validates: Requirements 4.1, 4.4, 4.5**
"""
import pytest
from hypothesis import given, strategies as st, settings, assume
from hypothesis.stateful import RuleBasedStateMachine, rule, invariant
import asyncio
import os
from typing import List, Tuple
from unittest.mock import Mock, AsyncMock, patch

from app.voice.enhanced_asr import (
    EnhancedDeepgramSTT,
    ConfidenceThresholds,
    ConfidenceLevel,
    EnhancedSTTResult,
    PartialRecognitionTracker,
    ASRConfidenceMonitor
)


# ============================================================================
# Property Test Generators
# ============================================================================

@st.composite
def confidence_score(draw):
    """Generate realistic confidence scores (0.0 to 1.0)"""
    return draw(st.floats(min_value=0.0, max_value=1.0, allow_nan=False, allow_infinity=False))


@st.composite
def confidence_thresholds(draw):
    """Generate valid confidence threshold configurations"""
    clarification = draw(st.floats(min_value=0.0, max_value=0.4))
    medium = draw(st.floats(min_value=clarification + 0.1, max_value=0.8))
    high = draw(st.floats(min_value=medium + 0.1, max_value=1.0))
    
    return ConfidenceThresholds(
        high_threshold=high,
        medium_threshold=medium,
        clarification_threshold=clarification
    )


@st.composite
def asr_result_sequence(draw):
    """Generate sequence of ASR results (partial + final)"""
    num_partials = draw(st.integers(min_value=0, max_value=10))
    partials = []
    
    for _ in range(num_partials):
        text = draw(st.text(min_size=1, max_size=50))
        confidence = draw(confidence_score())
        partials.append((text, confidence, False))  # is_final=False
    
    # Final result
    final_text = draw(st.text(min_size=1, max_size=100))
    final_confidence = draw(confidence_score())
    partials.append((final_text, final_confidence, True))  # is_final=True
    
    return partials


@st.composite
def multilingual_text(draw):
    """Generate text in various languages for multilingual testing"""
    languages = ["en", "hi", "es", "fr", "de", "ja", "zh"]
    lang = draw(st.sampled_from(languages))
    
    # Simple text patterns for different languages
    if lang == "hi":
        text = draw(st.sampled_from([
            "नमस्ते मैं आपकी मदद कैसे कर सकता हूं",
            "मुझे स्वास्थ्य बीमा के बारे में जानकारी चाहिए",
            "कानूनी सलाह चाहिए"
        ]))
    elif lang == "es":
        text = draw(st.sampled_from([
            "Hola necesito ayuda",
            "Información sobre seguros",
            "Consulta legal"
        ]))
    else:
        text = draw(st.text(min_size=5, max_size=100, alphabet=st.characters(whitelist_categories=('Lu', 'Ll', 'Nd', 'Zs'))))
    
    return text, lang


# ============================================================================
# Property 8: ASR Confidence-Based Processing
# **Validates: Requirements 4.1, 4.4, 4.5**
# ============================================================================

class TestASRConfidenceProcessing:
    """Property tests for ASR confidence-based processing decisions"""
    
    @given(
        confidence=confidence_score(),
        thresholds=confidence_thresholds(),
        is_final=st.booleans()
    )
    @settings(max_examples=100, deadline=5000)
    def test_confidence_processing_decisions_are_consistent(
        self, 
        confidence: float, 
        thresholds: ConfidenceThresholds,
        is_final: bool
    ):
        """
        Property: For any confidence score and threshold configuration,
        processing decisions should be consistent and mutually exclusive.
        
        **Validates: Requirements 4.1, 4.4, 4.5**
        """
        # Mock the Deepgram API key for testing
        with patch.dict(os.environ, {'DEEPGRAM_API_KEY': 'test-key'}):
            # Create enhanced STT with custom thresholds
            enhanced_stt = EnhancedDeepgramSTT(thresholds=thresholds)
            
            # Make processing decision
            result = enhanced_stt._make_processing_decision("test text", confidence, is_final)
            
            # Property 1: Exactly one processing decision should be true
            decision_count = sum([
                result.should_process_immediately,
                result.should_wait_for_completion,
                result.should_request_clarification
            ])
            assert decision_count == 1, f"Exactly one processing decision should be true, got {decision_count}"
            
            # Property 2: High confidence should always process immediately
            if confidence >= thresholds.high_threshold:
                assert result.should_process_immediately, f"High confidence ({confidence}) should process immediately"
                assert result.confidence_level == ConfidenceLevel.HIGH
            
            # Property 3: Low confidence should request clarification (unless special cases)
            if confidence < thresholds.medium_threshold and is_final:
                # For final results with low confidence, may still process if not too low
                if confidence < thresholds.clarification_threshold:
                    assert result.should_request_clarification, f"Very low confidence ({confidence}) should request clarification"
            
            # Property 4: Medium confidence partials should wait for completion
            if (thresholds.medium_threshold <= confidence < thresholds.high_threshold and 
                not is_final):
                assert result.should_wait_for_completion, f"Medium confidence partial ({confidence}) should wait"
    
    @given(
        result_sequence=asr_result_sequence(),
        thresholds=confidence_thresholds()
    )
    @settings(max_examples=50, deadline=10000)
    def test_partial_recognition_tracking_maintains_consistency(
        self,
        result_sequence: List[Tuple[str, float, bool]],
        thresholds: ConfidenceThresholds
    ):
        """
        Property: Partial recognition tracking should maintain consistency
        across a sequence of recognition results.
        
        **Validates: Requirements 4.2, 4.3**
        """
        with patch.dict(os.environ, {'DEEPGRAM_API_KEY': 'test-key'}):
            tracker = PartialRecognitionTracker()
            enhanced_stt = EnhancedDeepgramSTT(thresholds=thresholds)
            
            decisions = []
            
            for text, confidence, is_final in result_sequence:
                if not is_final:
                    tracker.add_partial(text, confidence)
                
                decision = enhanced_stt._make_processing_decision(text, confidence, is_final)
                decisions.append(decision)
            
            # Property 1: Average confidence should be within bounds
            if tracker.confidence_history:
                avg_confidence = tracker.get_average_confidence()
                assert 0.0 <= avg_confidence <= 1.0, f"Average confidence {avg_confidence} out of bounds"
            
            # Property 2: Final decision should consider partial history
            if len(decisions) > 1:
                final_decision = decisions[-1]
                assert final_decision.is_final, "Last decision should be final"
                
                # If we had low confidence partials but final is acceptable, should process
                partial_confidences = [d.confidence for d in decisions[:-1] if not d.is_final]
                if partial_confidences:
                    avg_partial = sum(partial_confidences) / len(partial_confidences)
                    final_confidence = final_decision.confidence
                    
                    # If final confidence is much higher than partials, should process
                    if final_confidence > avg_partial + 0.2 and final_confidence >= thresholds.medium_threshold:
                        assert final_decision.should_process_immediately or final_decision.should_wait_for_completion
    
    @given(
        confidences=st.lists(confidence_score(), min_size=1, max_size=20),
        thresholds=confidence_thresholds()
    )
    @settings(max_examples=50, deadline=5000)
    def test_session_confidence_statistics_are_accurate(
        self,
        confidences: List[float],
        thresholds: ConfidenceThresholds
    ):
        """
        Property: Session confidence statistics should accurately reflect
        the confidence scores processed during the session.
        
        **Validates: Requirements 4.1, 4.5**
        """
        with patch.dict(os.environ, {'DEEPGRAM_API_KEY': 'test-key'}):
            enhanced_stt = EnhancedDeepgramSTT(thresholds=thresholds)
            
            # Simulate processing confidence scores
            enhanced_stt._current_session_confidence = confidences.copy()
            
            stats = enhanced_stt.get_session_confidence_stats()
            
            # Property 1: Statistics should match actual data
            expected_avg = sum(confidences) / len(confidences)
            assert abs(stats["average"] - expected_avg) < 0.001, f"Average mismatch: {stats['average']} vs {expected_avg}"
            
            assert stats["min"] == min(confidences), f"Min mismatch: {stats['min']} vs {min(confidences)}"
            assert stats["max"] == max(confidences), f"Max mismatch: {stats['max']} vs {max(confidences)}"
            assert stats["count"] == len(confidences), f"Count mismatch: {stats['count']} vs {len(confidences)}"
            
            # Property 2: Distribution should sum to total count
            distribution = enhanced_stt.get_confidence_level_distribution()
            total_distributed = sum(distribution.values())
            assert total_distributed == len(confidences), f"Distribution sum {total_distributed} != count {len(confidences)}"
    
    @given(
        text_and_lang=multilingual_text(),
        confidence=confidence_score(),
        thresholds=confidence_thresholds()
    )
    @settings(max_examples=30, deadline=5000)
    def test_multilingual_confidence_processing_consistency(
        self,
        text_and_lang: Tuple[str, str],
        confidence: float,
        thresholds: ConfidenceThresholds
    ):
        """
        Property: Confidence processing should be consistent across languages.
        Language should not affect confidence-based processing decisions.
        
        **Validates: Requirements 8.2 (multilingual context integrity)**
        """
        text, language = text_and_lang
        
        with patch.dict(os.environ, {'DEEPGRAM_API_KEY': 'test-key'}):
            # Create enhanced STT for different languages
            enhanced_stt_en = EnhancedDeepgramSTT(language="en", thresholds=thresholds)
            enhanced_stt_lang = EnhancedDeepgramSTT(language=language, thresholds=thresholds)
            
            # Make processing decisions for same confidence in different languages
            decision_en = enhanced_stt_en._make_processing_decision(text, confidence, True)
            decision_lang = enhanced_stt_lang._make_processing_decision(text, confidence, True)
            
            # Property: Processing decisions should be identical regardless of language
            assert decision_en.should_process_immediately == decision_lang.should_process_immediately
            assert decision_en.should_wait_for_completion == decision_lang.should_wait_for_completion
            assert decision_en.should_request_clarification == decision_lang.should_request_clarification
            assert decision_en.confidence_level == decision_lang.confidence_level


# ============================================================================
# Stateful Property Testing for ASR Session Management
# ============================================================================

class ASRSessionStateMachine(RuleBasedStateMachine):
    """
    Stateful property testing for ASR session management.
    
    This tests that ASR session state remains consistent across
    various operations like processing, resetting, and threshold updates.
    """
    
    def __init__(self):
        super().__init__()
        with patch.dict(os.environ, {'DEEPGRAM_API_KEY': 'test-key'}):
            self.enhanced_stt = EnhancedDeepgramSTT()
        self.monitor = ASRConfidenceMonitor()
        self.processed_results = []
    
    @rule(
        text=st.text(min_size=1, max_size=100),
        confidence=confidence_score(),
        is_final=st.booleans()
    )
    def process_recognition_result(self, text: str, confidence: float, is_final: bool):
        """Process a recognition result and track it"""
        result = self.enhanced_stt._make_processing_decision(text, confidence, is_final)
        self.processed_results.append(result)
        self.monitor.record_decision(result)
        
        # Track in session
        self.enhanced_stt._current_session_confidence.append(confidence)
    
    @rule()
    def reset_session(self):
        """Reset the ASR session"""
        self.enhanced_stt.reset_session()
        # After reset, session should be clean
        assert len(self.enhanced_stt._current_session_confidence) == 0
        assert len(self.enhanced_stt.partial_tracker.confidence_history) == 0
    
    @rule(new_thresholds=confidence_thresholds())
    def update_thresholds(self, new_thresholds: ConfidenceThresholds):
        """Update confidence thresholds"""
        old_thresholds = self.enhanced_stt.thresholds
        self.enhanced_stt.update_thresholds(new_thresholds)
        
        # Thresholds should be updated
        assert self.enhanced_stt.thresholds == new_thresholds
        assert self.enhanced_stt.thresholds != old_thresholds
    
    @invariant()
    def session_statistics_are_consistent(self):
        """Session statistics should always be consistent with processed data"""
        if self.enhanced_stt._current_session_confidence:
            stats = self.enhanced_stt.get_session_confidence_stats()
            
            # Count should match
            assert stats["count"] == len(self.enhanced_stt._current_session_confidence)
            
            # Average should be within reasonable bounds
            assert 0.0 <= stats["average"] <= 1.0
            assert 0.0 <= stats["min"] <= 1.0
            assert 0.0 <= stats["max"] <= 1.0
            
            # Min should be <= average <= max
            assert stats["min"] <= stats["average"] <= stats["max"]
    
    @invariant()
    def monitor_statistics_are_consistent(self):
        """Monitor statistics should be consistent with recorded decisions"""
        stats = self.monitor.get_stats()
        
        if stats["total_decisions"] > 0:
            # Rates should be between 0 and 1
            assert 0.0 <= stats.get("clarification_rate", 0.0) <= 1.0
            assert 0.0 <= stats.get("immediate_processing_rate", 0.0) <= 1.0
            
            # Sum of decision counts should equal total
            total_counted = (
                stats.get("clarification_requests", 0) +
                stats.get("immediate_processing", 0) +
                stats.get("wait_for_completion", 0)
            )
            assert total_counted == stats["total_decisions"]


# Test the state machine
TestASRSession = ASRSessionStateMachine.TestCase


# ============================================================================
# Integration Property Tests
# ============================================================================

class TestASRIntegrationProperties:
    """Integration property tests for ASR with other voice components"""
    
    @given(
        confidence_sequence=st.lists(confidence_score(), min_size=5, max_size=20),
        threshold_changes=st.lists(confidence_thresholds(), min_size=1, max_size=3)
    )
    @settings(max_examples=20, deadline=10000)
    def test_dynamic_threshold_updates_maintain_consistency(
        self,
        confidence_sequence: List[float],
        threshold_changes: List[ConfidenceThresholds]
    ):
        """
        Property: Dynamic threshold updates should maintain processing consistency.
        
        **Validates: Requirements 4.1, 4.4, 4.5**
        """
        with patch.dict(os.environ, {'DEEPGRAM_API_KEY': 'test-key'}):
            enhanced_stt = EnhancedDeepgramSTT()
            decisions_before = []
            decisions_after = []
            
            # Process with initial thresholds
            for confidence in confidence_sequence[:len(confidence_sequence)//2]:
                decision = enhanced_stt._make_processing_decision("test", confidence, True)
                decisions_before.append(decision)
            
            # Update thresholds
            for new_thresholds in threshold_changes:
                enhanced_stt.update_thresholds(new_thresholds)
                
                # Process remaining with new thresholds
                for confidence in confidence_sequence[len(confidence_sequence)//2:]:
                    decision = enhanced_stt._make_processing_decision("test", confidence, True)
                    decisions_after.append(decision)
            
            # Property: All decisions should be valid regardless of threshold changes
            all_decisions = decisions_before + decisions_after
            for decision in all_decisions:
                # Each decision should have exactly one action
                action_count = sum([
                    decision.should_process_immediately,
                    decision.should_wait_for_completion,
                    decision.should_request_clarification
                ])
                assert action_count == 1, f"Decision should have exactly one action, got {action_count}"
                
                # Confidence level should match confidence score
                current_thresholds = enhanced_stt.thresholds
                expected_level = current_thresholds.get_level(decision.confidence)
                assert decision.confidence_level == expected_level


# ============================================================================
# Test Runner and Fixtures
# ============================================================================

@pytest.fixture
def enhanced_asr():
    """Fixture providing enhanced ASR instance"""
    with patch.dict(os.environ, {'DEEPGRAM_API_KEY': 'test-key'}):
        return EnhancedDeepgramSTT()


@pytest.fixture
def confidence_monitor():
    """Fixture providing fresh confidence monitor"""
    monitor = ASRConfidenceMonitor()
    monitor.reset()
    return monitor


def test_property_test_setup():
    """Verify property test setup is working"""
    # Mock the Deepgram API key for testing
    with patch.dict(os.environ, {'DEEPGRAM_API_KEY': 'test-key'}):
        # This test ensures our property test framework is properly configured
        enhanced_stt = EnhancedDeepgramSTT()
        result = enhanced_stt._make_processing_decision("test", 0.8, True)
        
        assert result.confidence == 0.8
        assert result.should_process_immediately  # High confidence should process immediately
        assert not result.should_wait_for_completion
        assert not result.should_request_clarification


if __name__ == "__main__":
    # Run property tests
    pytest.main([__file__, "-v", "--tb=short"])