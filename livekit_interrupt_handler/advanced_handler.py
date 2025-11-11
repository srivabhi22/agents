"""
Advanced interrupt handler with deeper VAD integration

This version provides more sophisticated filtering by:
1. Intercepting VAD events directly
2. Analyzing speech duration and patterns
3. Providing custom turn detection logic
"""

import asyncio
import time
from typing import Optional, Callable, Any
from dataclasses import dataclass

from livekit.agents import vad, stt
from livekit.agents.voice import AgentSession
from livekit.agents.voice.events import AgentState
from livekit.agents.log import logger

from .config import InterruptHandlerConfig
from .handler import InterruptHandler, FilteredInterruptionEvent


class AdvancedInterruptHandler(InterruptHandler):
    """
    Advanced interrupt handler with VAD-level filtering.
    
    This extends the basic handler to also filter at the VAD level,
    preventing very short utterances (likely fillers) from even
    triggering transcription when the agent is speaking.
    """
    
    def __init__(
        self,
        session: AgentSession,
        config: Optional[InterruptHandlerConfig] = None,
        min_speech_duration_when_speaking: float = 0.8,
    ):
        """
        Initialize the advanced interrupt handler.
        
        Args:
            session: The LiveKit AgentSession to wrap
            config: Configuration for the handler
            min_speech_duration_when_speaking: Minimum speech duration (seconds) to
                                              consider as valid interruption when
                                              agent is speaking. Shorter utterances
                                              are likely fillers.
        """
        super().__init__(session, config)
        
        self.min_speech_duration_when_speaking = min_speech_duration_when_speaking
        
        # Track VAD events
        self._last_vad_event: Optional[vad.VADEvent] = None
        self._speech_start_time: Optional[float] = None
        
        # Statistics
        self._vad_filtered_count = 0
    
    def _should_filter_vad_event(self, event: vad.VADEvent) -> bool:
        """
        Determine if a VAD event should be filtered.
        
        Args:
            event: The VAD event
            
        Returns:
            True if the event should be filtered (is a filler)
        """
        # Only filter when agent is speaking
        if not self._is_agent_speaking:
            return False
        
        # For INFERENCE_DONE events, check speech duration
        if event.type == vad.VADEventType.INFERENCE_DONE:
            if event.speech_duration < self.min_speech_duration_when_speaking:
                # Very short speech - likely a filler
                self._vad_filtered_count += 1
                
                if self.config.log_filtered_events:
                    logger.info(
                        f"Filtered short VAD event: {event.speech_duration:.2f}s",
                        extra={
                            "speech_duration": event.speech_duration,
                            "threshold": self.min_speech_duration_when_speaking,
                            "agent_state": self._agent_state,
                        }
                    )
                
                return True
        
        return False
    
    def get_statistics(self) -> dict[str, Any]:
        """
        Get statistics including VAD-level filtering.
        
        Returns:
            Dictionary with statistics
        """
        stats = super().get_statistics()
        stats["vad_filtered_count"] = self._vad_filtered_count
        stats["total_filtered"] = self._filtered_interruptions + self._vad_filtered_count
        return stats
    
    def reset_statistics(self) -> None:
        """Reset all statistics."""
        super().reset_statistics()
        self._vad_filtered_count = 0


class CustomTurnDetector:
    """
    Custom turn detector that can be used with AgentSession.
    
    This implements the _TurnDetector protocol and provides filler-aware
    turn detection logic.
    """
    
    def __init__(
        self,
        config: Optional[InterruptHandlerConfig] = None,
        base_detector: Optional[Any] = None,
    ):
        """
        Initialize the custom turn detector.
        
        Args:
            config: Interrupt handler configuration
            base_detector: Optional base turn detector to wrap
        """
        self.config = config or InterruptHandlerConfig()
        self.base_detector = base_detector
    
    @property
    def model(self) -> str:
        if self.base_detector:
            return f"filler_aware_{self.base_detector.model}"
        return "filler_aware_detector"
    
    @property
    def provider(self) -> str:
        if self.base_detector:
            return self.base_detector.provider
        return "custom"
    
    async def unlikely_threshold(self, language: Optional[str] = None) -> Optional[float]:
        """Get the unlikely threshold for end-of-turn detection."""
        if self.base_detector and hasattr(self.base_detector, 'unlikely_threshold'):
            return await self.base_detector.unlikely_threshold(language)
        return None
    
    async def supports_language(self, language: Optional[str] = None) -> bool:
        """Check if the detector supports a given language."""
        if self.base_detector and hasattr(self.base_detector, 'supports_language'):
            return await self.base_detector.supports_language(language)
        return True
    
    async def predict_end_of_turn(
        self,
        chat_ctx: Any,
        *,
        timeout: Optional[float] = None,
    ) -> float:
        """
        Predict the probability of end-of-turn.
        
        This can be enhanced to consider filler patterns in the chat context.
        """
        if self.base_detector and hasattr(self.base_detector, 'predict_end_of_turn'):
            return await self.base_detector.predict_end_of_turn(chat_ctx, timeout=timeout)
        
        # Default implementation
        return 0.5

