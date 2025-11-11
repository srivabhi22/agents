"""
Configuration for the LiveKit Interrupt Handler
"""

from dataclasses import dataclass, field
from typing import Dict, List, Optional


@dataclass
class InterruptHandlerConfig:
    """
    Configuration for the interrupt handler.
    
    Attributes:
        ignored_words: List of words/phrases to ignore when agent is speaking.
                      These are treated as fillers and won't interrupt the agent.
        confidence_threshold: Minimum confidence score (0-1) for transcripts to be
                            considered valid interruptions. Lower confidence transcripts
                            are more likely to be background noise/fillers.
        min_transcript_length: Minimum number of characters in transcript to consider
                              as a valid interruption (after removing ignored words).
        language_specific_words: Dictionary mapping language codes to lists of
                                ignored words for that language. Enables multi-language
                                filler detection.
        enable_dynamic_updates: Whether to allow runtime updates to ignored word lists.
        log_filtered_events: Whether to log when filler words are filtered out.
    """
    
    ignored_words: List[str] = field(default_factory=lambda: [
        # English fillers
        "uh", "um", "umm", "hmm", "hmmm", "mm", "mmm",
        "ah", "ahh", "eh", "ehh", "oh", "ohh",
        "er", "err", "erm",
        "huh", "yeah", "yep", "nah", "nope",
        "haan", "haan haan",  # Hindi/Urdu
        # Common variations
        "uh huh", "mm hmm", "uh-huh", "mm-hmm",
    ])
    
    confidence_threshold: float = 0.3
    """Transcripts below this confidence are more likely to be filtered as background noise"""
    
    min_transcript_length: int = 3
    """Minimum length of transcript (after removing fillers) to be considered valid"""
    
    language_specific_words: Dict[str, List[str]] = field(default_factory=lambda: {
        "en": ["uh", "um", "umm", "hmm", "ah", "er", "huh"],
        "hi": ["haan", "hmm", "um", "uh"],  # Hindi
        "es": ["eh", "um", "ah", "este"],  # Spanish
        "fr": ["euh", "heu", "bah", "ben"],  # French
        "de": ["äh", "ähm", "hm", "na"],  # German
        "zh": ["嗯", "啊", "呃"],  # Chinese
        "ja": ["ええと", "あの", "えー"],  # Japanese
    })
    
    enable_dynamic_updates: bool = True
    """Allow runtime updates to ignored word lists"""
    
    log_filtered_events: bool = True
    """Log when interruptions are filtered"""
    
    def add_ignored_word(self, word: str, language: Optional[str] = None) -> None:
        """
        Add a word to the ignored list.
        
        Args:
            word: The word/phrase to ignore
            language: Optional language code. If provided, adds to language-specific list.
        """
        if not self.enable_dynamic_updates:
            raise RuntimeError("Dynamic updates are disabled in configuration")
        
        word = word.lower().strip()
        if not word:
            return
            
        if language:
            if language not in self.language_specific_words:
                self.language_specific_words[language] = []
            if word not in self.language_specific_words[language]:
                self.language_specific_words[language].append(word)
        else:
            if word not in self.ignored_words:
                self.ignored_words.append(word)
    
    def remove_ignored_word(self, word: str, language: Optional[str] = None) -> None:
        """
        Remove a word from the ignored list.
        
        Args:
            word: The word/phrase to remove
            language: Optional language code. If provided, removes from language-specific list.
        """
        if not self.enable_dynamic_updates:
            raise RuntimeError("Dynamic updates are disabled in configuration")
        
        word = word.lower().strip()
        
        if language:
            if language in self.language_specific_words and word in self.language_specific_words[language]:
                self.language_specific_words[language].remove(word)
        else:
            if word in self.ignored_words:
                self.ignored_words.remove(word)
    
    def get_ignored_words_for_language(self, language: Optional[str] = None) -> List[str]:
        """
        Get the complete list of ignored words for a specific language.
        
        Args:
            language: Language code (e.g., 'en', 'hi', 'es')
            
        Returns:
            Combined list of general ignored words and language-specific words
        """
        words = self.ignored_words.copy()
        
        if language and language in self.language_specific_words:
            # Add language-specific words, avoiding duplicates
            for word in self.language_specific_words[language]:
                if word not in words:
                    words.append(word)
        
        return words

