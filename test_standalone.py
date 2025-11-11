"""
Standalone test for interrupt handler logic
This test does NOT require LiveKit to be installed
"""

import re
from typing import List, Optional, Dict


class InterruptHandlerConfig:
    """Simplified config for testing"""
    
    def __init__(
        self,
        ignored_words: Optional[List[str]] = None,
        confidence_threshold: float = 0.3,
        min_transcript_length: int = 3,
        language_specific_words: Optional[Dict[str, List[str]]] = None,
    ):
        self.ignored_words = ignored_words or [
            "uh", "um", "umm", "hmm", "hmmm", "mm", "mmm",
            "ah", "ahh", "eh", "ehh", "oh", "ohh",
            "er", "err", "erm",
            "huh", "yeah", "yep",
            "haan",
        ]
        self.confidence_threshold = confidence_threshold
        self.min_transcript_length = min_transcript_length
        self.language_specific_words = language_specific_words or {
            "en": ["uh", "um", "umm", "hmm", "ah"],
            "hi": ["haan", "hmm", "um"],
            "es": ["eh", "um", "ah"],
        }
    
    def get_ignored_words_for_language(self, language: Optional[str] = None) -> List[str]:
        words = self.ignored_words.copy()
        if language and language in self.language_specific_words:
            for word in self.language_specific_words[language]:
                if word not in words:
                    words.append(word)
        return words


class InterruptHandlerTester:
    """Simplified handler for testing"""
    
    def __init__(self, config: InterruptHandlerConfig):
        self.config = config
    
    def _is_filler_interruption(
        self,
        transcript: str,
        confidence: float,
        language: Optional[str],
        is_final: bool,
    ) -> tuple[bool, str]:
        """Core filler detection logic"""
        
        if not transcript:
            return True, "empty_transcript"
        
        normalized = transcript.lower().strip()
        ignored_words = self.config.get_ignored_words_for_language(language)
        
        # Remove all ignored words
        remaining_text = normalized
        for filler in ignored_words:
            pattern = r'\b' + re.escape(filler.lower()) + r'\b'
            remaining_text = re.sub(pattern, '', remaining_text, flags=re.IGNORECASE)
        
        # Remove extra whitespace
        remaining_text = ' '.join(remaining_text.split())
        
        # Check if anything remains
        if not remaining_text or len(remaining_text) < self.config.min_transcript_length:
            return True, "only_filler_words"
        
        # Check confidence
        if confidence < self.config.confidence_threshold:
            return True, f"low_confidence_{confidence:.2f}"
        
        return False, "valid_interruption"


def run_tests():
    """Run comprehensive tests"""
    
    print("=" * 70)
    print("LIVEKIT INTERRUPT HANDLER - STANDALONE TESTS")
    print("=" * 70)
    print()
    
    config = InterruptHandlerConfig()
    handler = InterruptHandlerTester(config)
    
    # Test cases: (transcript, confidence, language, expected_is_filler, description)
    test_cases = [
        # Basic filler detection
        ("uh", 0.9, "en", True, "Single filler word 'uh'"),
        ("umm", 0.9, "en", True, "Single filler word 'umm'"),
        ("hmm", 0.9, "en", True, "Single filler word 'hmm'"),
        ("uh hmm um", 0.9, "en", True, "Multiple filler words"),
        
        # Real speech
        ("hello there", 0.9, "en", False, "Normal greeting"),
        ("what time is it", 0.9, "en", False, "Normal question"),
        ("can you help me", 0.9, "en", False, "Normal request"),
        
        # Mixed filler and real words
        ("umm okay", 0.9, "en", False, "Filler + real word"),
        ("uh hello", 0.9, "en", False, "Filler + greeting"),
        ("wait one second", 0.9, "en", False, "Command with 'wait'"),
        ("hmm let me think", 0.9, "en", False, "Filler + real phrase"),
        
        # Commands that should interrupt
        ("stop", 0.9, "en", False, "Stop command"),
        ("wait", 0.9, "en", False, "Wait command"),
        ("no not that one", 0.9, "en", False, "Correction"),
        
        # Low confidence (background noise)
        ("background noise", 0.2, "en", True, "Low confidence transcript"),
        ("hmm yeah", 0.1, "en", True, "Low confidence filler"),
        
        # Edge cases
        ("", 0.9, "en", True, "Empty transcript"),
        ("   ", 0.9, "en", True, "Whitespace only"),
        ("UH", 0.9, "en", True, "Uppercase filler"),
        ("Um", 0.9, "en", True, "Mixed case filler"),
        
        # Word boundary tests
        ("human", 0.9, "en", False, "Contains 'um' but not a filler"),
        ("summer", 0.9, "en", False, "Contains 'um' but not a filler"),
        
        # Multi-language
        ("haan", 0.9, "hi", True, "Hindi filler"),
        ("eh", 0.9, "es", True, "Spanish filler"),
    ]
    
    passed = 0
    failed = 0
    
    print("Test Results:")
    print("-" * 70)
    print()
    
    for transcript, confidence, language, expected_is_filler, description in test_cases:
        is_filler, reason = handler._is_filler_interruption(
            transcript, confidence, language, is_final=True
        )
        
        if is_filler == expected_is_filler:
            status = "✓ PASS"
            passed += 1
        else:
            status = "✗ FAIL"
            failed += 1
        
        result = "FILTERED" if is_filler else "ALLOWED"
        expected = "FILTERED" if expected_is_filler else "ALLOWED"
        
        print(f"{status}: {description}")
        print(f"  Input: '{transcript}' (confidence: {confidence}, lang: {language})")
        print(f"  Result: {result} ({reason})")
        print(f"  Expected: {expected}")
        print()
    
    print("=" * 70)
    print(f"SUMMARY: {passed} passed, {failed} failed out of {len(test_cases)} tests")
    print("=" * 70)
    print()
    
    # Test scenarios
    print("SCENARIO TESTS")
    print("=" * 70)
    print()
    
    scenarios = [
        {
            "name": "User filler while agent quiet",
            "transcript": "umm",
            "agent_speaking": False,
            "expected": "System registers speech event (no filtering when agent quiet)",
        },
        {
            "name": "User filler while agent speaking",
            "transcript": "umm",
            "agent_speaking": True,
            "expected": "Agent ignores input and continues speaking",
        },
        {
            "name": "Mixed filler and command",
            "transcript": "umm okay stop",
            "agent_speaking": True,
            "expected": "Agent stops (contains valid command)",
        },
        {
            "name": "Real user interruption",
            "transcript": "wait one second",
            "agent_speaking": True,
            "expected": "Agent stops immediately",
        },
        {
            "name": "Background murmur (low confidence)",
            "transcript": "hmm yeah",
            "agent_speaking": True,
            "expected": "Ignored if under confidence threshold",
        },
    ]
    
    for scenario in scenarios:
        print(f"Scenario: {scenario['name']}")
        print(f"  Transcript: '{scenario['transcript']}'")
        print(f"  Agent Speaking: {scenario['agent_speaking']}")
        
        # When agent is NOT speaking, we don't filter (allow all)
        # When agent IS speaking, we apply filler detection
        if scenario['agent_speaking']:
            confidence = 0.9 if "low confidence" not in scenario['name'] else 0.2
            is_filler, reason = handler._is_filler_interruption(
                scenario['transcript'], confidence, "en", True
            )
            result = "FILTERED (agent continues)" if is_filler else "ALLOWED (agent stops)"
        else:
            result = "ALLOWED (no filtering when agent quiet)"
        
        print(f"  Result: {result}")
        print(f"  Expected: {scenario['expected']}")
        print()
    
    print("=" * 70)
    
    return passed == len(test_cases)


if __name__ == "__main__":
    success = run_tests()
    
    if success:
        print("\n✅ All tests passed!")
        exit(0)
    else:
        print("\n❌ Some tests failed!")
        exit(1)

