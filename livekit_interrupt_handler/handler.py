"""
Core interrupt handler implementation
"""

import asyncio
import re
import time
from typing import Optional, Callable, Any
from dataclasses import dataclass

from livekit.agents import stt, vad
from livekit.agents.voice import AgentSession
from livekit.agents.voice.events import (
    UserInputTranscribedEvent,
    AgentStateChangedEvent,
    AgentState,
)
from livekit.agents.log import logger

from .config import InterruptHandlerConfig


@dataclass
class FilteredInterruptionEvent:
    """Event emitted when an interruption is filtered as a filler"""
    transcript: str
    confidence: float
    language: Optional[str]
    agent_state: AgentState
    filtered_reason: str
    timestamp: float


@dataclass
class AllowedInterruptionEvent:
    """Event emitted when an interruption is allowed to interrupt the agent"""
    transcript: str
    confidence: float
    language: Optional[str]
    agent_state: AgentState
    timestamp: float


class InterruptHandler:
    """
    Intelligent interrupt handler that filters filler words when agent is speaking.
    
    This handler wraps around a LiveKit AgentSession and intercepts transcription
    events to determine if they represent genuine user interruptions or just
    filler sounds that should be ignored.
    
    Key behaviors:
    - When agent is quiet: All user speech is registered normally
    - When agent is speaking: Filler words (uh, umm, hmm, etc.) are ignored
    - Mixed scenarios: Commands like "wait" or "stop" interrupt immediately
    """
    
    def __init__(
        self,
        session: AgentSession,
        config: Optional[InterruptHandlerConfig] = None,
    ):
        """
        Initialize the interrupt handler.
        
        Args:
            session: The LiveKit AgentSession to wrap
            config: Configuration for the handler. Uses defaults if not provided.
        """
        self.session = session
        self.config = config or InterruptHandlerConfig()
        
        # Track agent state
        self._agent_state: AgentState = "initializing"
        self._is_agent_speaking = False
        
        # Statistics
        self._total_interruptions = 0
        self._filtered_interruptions = 0
        # Callbacks for allowed events
        self._on_allowed_callbacks: list[Callable[[AllowedInterruptionEvent], None]] = []
        
        # Callbacks for filtered events
        self._on_filtered_callbacks: list[Callable[[FilteredInterruptionEvent], None]] = []
        
        # Original session event handlers (to restore if needed)
        self._original_handlers = {}
        
        # Flag to track if we're attached
        self._attached = False
    
    def attach(self) -> None:
        """
        Attach the interrupt handler to the session.
        This sets up event listeners to intercept and filter interruptions.
        """
        if self._attached:
            logger.warning("InterruptHandler is already attached")
            return
        
        # Listen to agent state changes to track when agent is speaking
        self.session.on("agent_state_changed", self._on_agent_state_changed)
        
        # Listen to user transcription events to filter fillers
        self.session.on("user_input_transcribed", self._on_user_input_transcribed)
        
        self._attached = True
        logger.info("InterruptHandler attached to session")
    
    def detach(self) -> None:
        """
        Detach the interrupt handler from the session.
        """
        if not self._attached:
            return
        
        self.session.off("agent_state_changed", self._on_agent_state_changed)
        self.session.off("user_input_transcribed", self._on_user_input_transcribed)
        
        self._attached = False
        logger.info("InterruptHandler detached from session")
    
    def on_filtered(self, callback: Callable[[FilteredInterruptionEvent], None]) -> None:
        """
        Register a callback to be called when an interruption is filtered.
        
        Args:
            callback: Function to call with FilteredInterruptionEvent
        """
        self._on_filtered_callbacks.append(callback)

    def on_allowed(self, callback: Callable[[AllowedInterruptionEvent], None]) -> None:
        """
        Register a callback to be called when an interruption is allowed (i.e., not filtered).

        Args:
            callback: Function to call with AllowedInterruptionEvent
        """
        self._on_allowed_callbacks.append(callback)
    
    def _on_agent_state_changed(self, event: AgentStateChangedEvent) -> None:
        """
        Track agent state changes to know when the agent is speaking.
        """
        self._agent_state = event.new_state
        self._is_agent_speaking = event.new_state == "speaking"
        
        if self.config.log_filtered_events:
            logger.debug(
                f"Agent state changed: {event.old_state} -> {event.new_state}",
                extra={"is_speaking": self._is_agent_speaking}
            )
    
    def _on_user_input_transcribed(self, event: UserInputTranscribedEvent) -> None:
        """
        Intercept user transcription events and filter fillers when agent is speaking.
        
        This is the core filtering logic:
        1. If agent is NOT speaking -> allow all interruptions
        2. If agent IS speaking -> check if transcript is just filler words
        3. If it's a filler -> suppress the interruption (don't let it stop agent)
        4. If it's real speech -> allow the interruption
        """
        self._total_interruptions += 1
        
        # Only filter when agent is speaking
        if not self._is_agent_speaking:
            # Agent is quiet, allow all user speech -- emit allowed callbacks
            try:
                allowed_event = AllowedInterruptionEvent(
                    transcript=event.transcript,
                    confidence=getattr(event, "confidence", 1.0),
                    language=event.language,
                    agent_state=self._agent_state,
                    timestamp=time.time(),
                )
                for cb in self._on_allowed_callbacks:
                    try:
                        cb(allowed_event)
                    except Exception as e:
                        logger.error(f"Error in allowed event callback: {e}")
            except Exception as e:
                logger.debug(f"Error while emitting allowed event: {e}")
            # Agent is quiet -- nothing else to filter
            return
        
        # Check if this is a filler interruption
        is_filler, reason = self._is_filler_interruption(
            transcript=event.transcript,
            confidence=1.0,  # UserInputTranscribedEvent doesn't have confidence
            language=event.language,
            is_final=event.is_final,
        )
        
        if is_filler:
            # This is a filler - we should filter it
            self._filtered_interruptions += 1
            
            if self.config.log_filtered_events:
                logger.info(
                    f"Filtered filler interruption: '{event.transcript}'",
                    extra={
                        "reason": reason,
                        "language": event.language,
                        "is_final": event.is_final,
                        "agent_state": self._agent_state,
                    }
                )
            
            # Emit filtered event
            filtered_event = FilteredInterruptionEvent(
                transcript=event.transcript,
                confidence=1.0,
                language=event.language,
                agent_state=self._agent_state,
                filtered_reason=reason,
                timestamp=time.time(),
            )
            
            for callback in self._on_filtered_callbacks:
                try:
                    callback(filtered_event)
                except Exception as e:
                    logger.error(f"Error in filtered event callback: {e}")
            
            # CRITICAL: Prevent this from triggering an interruption
            # We do this by NOT propagating the event further
            # The event has already been emitted by the session, but we can
            # prevent the agent from being interrupted by clearing the user turn
            # if this is an interim transcript
            if not event.is_final:
                # For interim transcripts, we can clear the user turn buffer
                # This prevents the filler from accumulating
                try:
                    self.session.clear_user_turn()
                except Exception as e:
                    logger.debug(f"Could not clear user turn: {e}")
        else:
            # Not a filler -> allowed interruption. Emit allowed callbacks.
            try:
                allowed_event = AllowedInterruptionEvent(
                    transcript=event.transcript,
                    confidence=getattr(event, "confidence", 1.0),
                    language=event.language,
                    agent_state=self._agent_state,
                    timestamp=time.time(),
                )
                for cb in self._on_allowed_callbacks:
                    try:
                        cb(allowed_event)
                    except Exception as e:
                        logger.error(f"Error in allowed event callback: {e}")
            except Exception as e:
                logger.debug(f"Error while emitting allowed event: {e}")
    
    def _is_filler_interruption(
        self,
        transcript: str,
        confidence: float,
        language: Optional[str],
        is_final: bool,
    ) -> tuple[bool, str]:
        """
        Determine if a transcript represents a filler interruption.
        
        Args:
            transcript: The transcribed text
            confidence: Confidence score (0-1)
            language: Detected language code
            is_final: Whether this is a final transcript
            
        Returns:
            Tuple of (is_filler, reason)
        """
        if not transcript:
            return True, "empty_transcript"
        
        # Normalize transcript
        normalized = transcript.lower().strip()
        
        # Get ignored words for this language
        ignored_words = self.config.get_ignored_words_for_language(language)
        
        # Check if transcript is ONLY filler words
        # Remove all ignored words and see what's left
        remaining_text = normalized
        for filler in ignored_words:
            # Use word boundaries to avoid partial matches
            pattern = r'\b' + re.escape(filler.lower()) + r'\b'
            remaining_text = re.sub(pattern, '', remaining_text, flags=re.IGNORECASE)
        
        # Remove extra whitespace
        remaining_text = ' '.join(remaining_text.split())
        
        # If nothing remains, it's all filler
        if not remaining_text or len(remaining_text) < self.config.min_transcript_length:
            return True, "only_filler_words"
        
        # Check confidence threshold (low confidence might be background noise)
        if confidence < self.config.confidence_threshold:
            return True, f"low_confidence_{confidence:.2f}"
        
        # If we get here, it's a valid interruption
        return False, "valid_interruption"
    
    def get_statistics(self) -> dict[str, Any]:
        """
        Get statistics about filtered interruptions.
        
        Returns:
            Dictionary with statistics
        """
        return {
            "total_interruptions": self._total_interruptions,
            "filtered_interruptions": self._filtered_interruptions,
            "allowed_interruptions": self._total_interruptions - self._filtered_interruptions,
            "filter_rate": (
                self._filtered_interruptions / self._total_interruptions
                if self._total_interruptions > 0
                else 0.0
            ),
        }
    
    def reset_statistics(self) -> None:
        """Reset interruption statistics."""
        self._total_interruptions = 0
        self._filtered_interruptions = 0
    
    # Configuration update methods (for bonus feature)
    
    def add_ignored_word(self, word: str, language: Optional[str] = None) -> None:
        """
        Dynamically add a word to the ignored list.
        
        Args:
            word: Word/phrase to ignore
            language: Optional language code
        """
        self.config.add_ignored_word(word, language)
        if self.config.log_filtered_events:
            logger.info(f"Added ignored word: '{word}' (language: {language or 'all'})")
    
    def remove_ignored_word(self, word: str, language: Optional[str] = None) -> None:
        """
        Dynamically remove a word from the ignored list.
        
        Args:
            word: Word/phrase to remove
            language: Optional language code
        """
        self.config.remove_ignored_word(word, language)
        if self.config.log_filtered_events:
            logger.info(f"Removed ignored word: '{word}' (language: {language or 'all'})")

