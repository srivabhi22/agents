"""
Comprehensive tests for the interrupt handler

This file contains unit tests and integration tests for the interrupt handler.
"""

import asyncio
import pytest
from unittest.mock import Mock, MagicMock, patch
from typing import Optional

from livekit_interrupt_handler import InterruptHandler, InterruptHandlerConfig
from livekit_interrupt_handler.handler import FilteredInterruptionEvent


class TestInterruptHandlerConfig:
    """Test the configuration class"""
    
    def test_default_config(self):
        """Test default configuration values"""
        config = InterruptHandlerConfig()
        
        assert len(config.ignored_words) > 0
        assert "uh" in config.ignored_words
        assert "umm" in config.ignored_words
        assert config.confidence_threshold == 0.3
        assert config.min_transcript_length == 3
        assert config.enable_dynamic_updates is True
    
    def test_add_ignored_word(self):
        """Test adding words to ignored list"""
        config = InterruptHandlerConfig()
        initial_count = len(config.ignored_words)
        
        config.add_ignored_word("test_word")
        assert len(config.ignored_words) == initial_count + 1
        assert "test_word" in config.ignored_words
    
    def test_add_language_specific_word(self):
        """Test adding language-specific ignored words"""
        config = InterruptHandlerConfig()
        
        config.add_ignored_word("oui", language="fr")
        assert "oui" in config.language_specific_words["fr"]
    
    def test_remove_ignored_word(self):
        """Test removing words from ignored list"""
        config = InterruptHandlerConfig()
        config.add_ignored_word("temporary")
        
        assert "temporary" in config.ignored_words
        config.remove_ignored_word("temporary")
        assert "temporary" not in config.ignored_words
    
    def test_get_ignored_words_for_language(self):
        """Test getting combined word list for a language"""
        config = InterruptHandlerConfig()
        
        # Get English words
        en_words = config.get_ignored_words_for_language("en")
        
        # Should include both general and English-specific words
        assert "uh" in en_words  # general
        assert len(en_words) > 0
    
    def test_dynamic_updates_disabled(self):
        """Test that dynamic updates can be disabled"""
        config = InterruptHandlerConfig(enable_dynamic_updates=False)
        
        with pytest.raises(RuntimeError):
            config.add_ignored_word("test")


class TestFillerDetection:
    """Test the core filler detection logic"""
    
    def setup_method(self):
        """Set up test fixtures"""
        self.config = InterruptHandlerConfig(
            ignored_words=["uh", "um", "umm", "hmm", "wait", "stop"],
            confidence_threshold=0.3,
            min_transcript_length=3,
        )
    
    def create_mock_handler(self):
        """Create a mock handler for testing"""
        mock_session = Mock()
        handler = InterruptHandler(mock_session, self.config)
        return handler
    
    def test_empty_transcript_is_filler(self):
        """Empty transcripts should be filtered"""
        handler = self.create_mock_handler()
        is_filler, reason = handler._is_filler_interruption("", 0.9, "en", True)
        
        assert is_filler is True
        assert reason == "empty_transcript"
    
    def test_single_filler_word(self):
        """Single filler words should be filtered"""
        handler = self.create_mock_handler()
        
        test_cases = ["uh", "um", "umm", "hmm"]
        for word in test_cases:
            is_filler, reason = handler._is_filler_interruption(word, 0.9, "en", True)
            assert is_filler is True, f"'{word}' should be filtered"
            assert reason == "only_filler_words"
    
    def test_multiple_filler_words(self):
        """Multiple filler words should be filtered"""
        handler = self.create_mock_handler()
        is_filler, reason = handler._is_filler_interruption("uh hmm um", 0.9, "en", True)
        
        assert is_filler is True
        assert reason == "only_filler_words"
    
    def test_real_speech_not_filtered(self):
        """Real speech should not be filtered"""
        handler = self.create_mock_handler()
        
        test_cases = [
            "hello there",
            "what time is it",
            "can you help me",
            "I have a question",
        ]
        
        for transcript in test_cases:
            is_filler, reason = handler._is_filler_interruption(transcript, 0.9, "en", True)
            assert is_filler is False, f"'{transcript}' should not be filtered"
            assert reason == "valid_interruption"
    
    def test_mixed_filler_and_real_words(self):
        """Transcripts with both fillers and real words should not be filtered"""
        handler = self.create_mock_handler()
        
        test_cases = [
            "umm okay",
            "uh hello",
            "wait one second",
            "hmm let me think about that",
        ]
        
        for transcript in test_cases:
            is_filler, reason = handler._is_filler_interruption(transcript, 0.9, "en", True)
            assert is_filler is False, f"'{transcript}' should not be filtered"
    
    def test_low_confidence_filtered(self):
        """Low confidence transcripts should be filtered"""
        handler = self.create_mock_handler()
        is_filler, reason = handler._is_filler_interruption(
            "some text", 0.1, "en", True
        )
        
        assert is_filler is True
        assert "low_confidence" in reason
    
    def test_case_insensitive_matching(self):
        """Filler detection should be case-insensitive"""
        handler = self.create_mock_handler()
        
        test_cases = ["UH", "Um", "HMM", "uMm"]
        for word in test_cases:
            is_filler, reason = handler._is_filler_interruption(word, 0.9, "en", True)
            assert is_filler is True, f"'{word}' should be filtered (case-insensitive)"
    
    def test_word_boundary_matching(self):
        """Filler words should only match on word boundaries"""
        handler = self.create_mock_handler()
        
        # "hum" contains "um" but shouldn't be filtered as a filler
        is_filler, reason = handler._is_filler_interruption("human", 0.9, "en", True)
        assert is_filler is False, "'human' should not be filtered"


class TestStatistics:
    """Test statistics tracking"""
    
    def test_statistics_initialization(self):
        """Test that statistics start at zero"""
        mock_session = Mock()
        handler = InterruptHandler(mock_session, InterruptHandlerConfig())
        
        stats = handler.get_statistics()
        assert stats["total_interruptions"] == 0
        assert stats["filtered_interruptions"] == 0
        assert stats["allowed_interruptions"] == 0
        assert stats["filter_rate"] == 0.0
    
    def test_statistics_reset(self):
        """Test resetting statistics"""
        mock_session = Mock()
        handler = InterruptHandler(mock_session, InterruptHandlerConfig())
        
        # Manually set some values
        handler._total_interruptions = 10
        handler._filtered_interruptions = 5
        
        handler.reset_statistics()
        
        stats = handler.get_statistics()
        assert stats["total_interruptions"] == 0
        assert stats["filtered_interruptions"] == 0


class TestScenarios:
    """Test real-world scenarios"""
    
    def test_scenario_user_filler_while_agent_quiet(self):
        """
        Scenario: User says 'umm' while agent is quiet
        Expected: System registers speech event (no filtering)
        """
        # This would be tested in integration tests with actual session
        pass
    
    def test_scenario_user_filler_while_agent_speaking(self):
        """
        Scenario: User says 'umm' while agent is speaking
        Expected: Agent ignores input and continues speaking
        """
        # This would be tested in integration tests with actual session
        pass
    
    def test_scenario_mixed_filler_and_command(self):
        """
        Scenario: User says 'umm okay stop' while agent is speaking
        Expected: Agent stops (contains valid command)
        """
        config = InterruptHandlerConfig()
        mock_session = Mock()
        handler = InterruptHandler(mock_session, config)
        
        is_filler, reason = handler._is_filler_interruption(
            "umm okay stop", 0.9, "en", True
        )
        
        assert is_filler is False, "Should not filter - contains real words"
    
    def test_scenario_background_murmur(self):
        """
        Scenario: Background murmur 'hmm yeah' (low confidence ASR)
        Expected: Ignored if under confidence threshold
        """
        config = InterruptHandlerConfig(confidence_threshold=0.5)
        mock_session = Mock()
        handler = InterruptHandler(mock_session, config)
        
        is_filler, reason = handler._is_filler_interruption(
            "hmm yeah", 0.3, "en", True
        )
        
        assert is_filler is True, "Should filter - low confidence"


def run_manual_tests():
    """
    Run manual tests that demonstrate the functionality
    """
    print("\n" + "=" * 70)
    print("MANUAL INTERRUPT HANDLER TESTS")
    print("=" * 70)
    
    config = InterruptHandlerConfig()
    
    test_cases = [
        ("uh", 0.9, "en", "Agent Speaking: Yes", True),
        ("umm", 0.9, "en", "Agent Speaking: Yes", True),
        ("wait one second", 0.9, "en", "Agent Speaking: Yes", False),
        ("no not that one", 0.9, "en", "Agent Speaking: Yes", False),
        ("hmm yeah", 0.2, "en", "Agent Speaking: Yes (low confidence)", True),
        ("hello there", 0.9, "en", "Agent Speaking: No", False),
        ("uh", 0.9, "en", "Agent Speaking: No", False),
    ]
    
    mock_session = Mock()
    handler = InterruptHandler(mock_session, config)
    
    print("\nTest Cases:")
    print("-" * 70)
    
    for transcript, confidence, language, scenario, expected_filter in test_cases:
        is_filler, reason = handler._is_filler_interruption(
            transcript, confidence, language, True
        )
        
        result = "FILTERED" if is_filler else "ALLOWED"
        expected = "FILTERED" if expected_filter else "ALLOWED"
        status = "✓" if is_filler == expected_filter else "✗"
        
        print(f"\n{status} Scenario: {scenario}")
        print(f"  Transcript: '{transcript}' (confidence: {confidence})")
        print(f"  Result: {result} ({reason})")
        print(f"  Expected: {expected}")
    
    print("\n" + "=" * 70)


if __name__ == "__main__":
    # Run manual tests
    run_manual_tests()
    
    # Run pytest if available
    try:
        pytest.main([__file__, "-v"])
    except:
        print("\nNote: Install pytest to run automated tests: pip install pytest")

