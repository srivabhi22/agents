"""
Example LiveKit agent with interrupt handler integration

This demonstrates how to use the InterruptHandler with a LiveKit voice agent
to filter filler words and provide seamless conversation flow.
"""

import asyncio
import logging
from typing import Optional

from livekit import rtc
from livekit.agents import (
    AutoSubscribe,
    JobContext,
    WorkerOptions,
    cli,
    llm,
)
from livekit.agents.voice import AgentSession
from livekit.plugins import openai, deepgram, silero

# Import our interrupt handler
from livekit_interrupt_handler import InterruptHandler, InterruptHandlerConfig
from livekit_interrupt_handler.handler import FilteredInterruptionEvent


# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


async def entrypoint(ctx: JobContext):
    """
    Main entry point for the LiveKit agent.
    
    This sets up a voice agent with intelligent interrupt handling.
    """
    logger.info(f"Starting agent for room: {ctx.room.name}")
    
    # Connect to the room
    await ctx.connect(auto_subscribe=AutoSubscribe.AUDIO_ONLY)
    
    # Wait for the first participant to join
    participant = await ctx.wait_for_participant()
    logger.info(f"Participant joined: {participant.identity}")
    
    # Configure the interrupt handler
    interrupt_config = InterruptHandlerConfig(
        # Define filler words to ignore when agent is speaking
        ignored_words=[
            "uh", "um", "umm", "hmm", "hmmm", "mm", "mmm",
            "ah", "ahh", "eh", "ehh", "oh", "ohh",
            "er", "err", "erm",
            "huh", "yeah", "yep",
            "haan",  # Hindi
        ],
        confidence_threshold=0.3,
        min_transcript_length=3,
        enable_dynamic_updates=True,
        log_filtered_events=True,
    )
    
    # Create the agent session
    session = AgentSession(
        stt=deepgram.STT(),
        llm=openai.LLM(model="gpt-4"),
        tts=openai.TTS(voice="alloy"),
        vad=silero.VAD.load(),
        allow_interruptions=True,
        min_interruption_duration=0.5,
        min_endpointing_delay=0.5,
        max_endpointing_delay=3.0,
    )
    
    # Create and attach the interrupt handler
    interrupt_handler = InterruptHandler(session, interrupt_config)
    interrupt_handler.attach()
    
    # Register callback for filtered interruptions (for debugging/logging)
    def on_filtered_interruption(event: FilteredInterruptionEvent):
        logger.info(
            f"🚫 Filtered filler: '{event.transcript}' "
            f"(reason: {event.filtered_reason}, language: {event.language})"
        )
    
    interrupt_handler.on_filtered(on_filtered_interruption)
    
    # Define the agent's instructions
    instructions = """
    You are a helpful voice assistant. You should:
    - Speak naturally and conversationally
    - Keep responses concise and clear
    - Be patient with user interruptions
    - Continue speaking smoothly even if you hear background fillers like "uh" or "hmm"
    
    The system will automatically filter out filler words when you're speaking,
    so you can maintain natural flow without being interrupted by "umm" or "ahh" sounds.
    """
    
    # Start the session
    session.start(ctx.room, participant)
    
    # Greet the user
    await session.say(
        "Hello! I'm your voice assistant with intelligent interrupt handling. "
        "I can distinguish between real interruptions and filler words like 'umm' or 'hmm'. "
        "Try interrupting me with a real command, or just say 'umm' while I'm speaking!"
    )
    
    # Keep the agent running
    try:
        await session.wait_for_close()
    finally:
        # Print statistics before closing
        stats = interrupt_handler.get_statistics()
        logger.info(f"Session statistics: {stats}")
        
        # Detach the handler
        interrupt_handler.detach()


async def test_interrupt_handler():
    """
    Standalone test function to demonstrate the interrupt handler logic
    without requiring a full LiveKit connection.
    """
    from livekit_interrupt_handler import InterruptHandler, InterruptHandlerConfig
    
    print("=" * 60)
    print("Testing Interrupt Handler Logic")
    print("=" * 60)
    
    config = InterruptHandlerConfig(
        ignored_words=["uh", "um", "umm", "hmm", "wait", "stop"],
        confidence_threshold=0.3,
        min_transcript_length=3,
    )
    
    # Test cases
    test_cases = [
        # (transcript, confidence, language, expected_is_filler, description)
        ("umm", 0.9, "en", True, "Single filler word"),
        ("uh hmm", 0.9, "en", True, "Multiple filler words"),
        ("wait one second", 0.9, "en", False, "Real command with 'wait'"),
        ("okay stop", 0.9, "en", False, "Real command with 'stop'"),
        ("", 0.9, "en", True, "Empty transcript"),
        ("hello there", 0.9, "en", False, "Normal speech"),
        ("umm okay", 0.9, "en", False, "Filler + real word"),
        ("background noise", 0.2, "en", True, "Low confidence"),
    ]
    
    # Create a mock handler (without session)
    class MockHandler:
        def __init__(self, config):
            self.config = config
        
        def _is_filler_interruption(self, transcript, confidence, language, is_final):
            import re
            
            if not transcript:
                return True, "empty_transcript"
            
            normalized = transcript.lower().strip()
            ignored_words = self.config.get_ignored_words_for_language(language)
            
            remaining_text = normalized
            for filler in ignored_words:
                pattern = r'\b' + re.escape(filler.lower()) + r'\b'
                remaining_text = re.sub(pattern, '', remaining_text, flags=re.IGNORECASE)
            
            remaining_text = ' '.join(remaining_text.split())
            
            if not remaining_text or len(remaining_text) < self.config.min_transcript_length:
                return True, "only_filler_words"
            
            if confidence < self.config.confidence_threshold:
                return True, f"low_confidence_{confidence:.2f}"
            
            return False, "valid_interruption"
    
    handler = MockHandler(config)
    
    print("\nTest Results:")
    print("-" * 60)
    
    for transcript, confidence, language, expected_is_filler, description in test_cases:
        is_filler, reason = handler._is_filler_interruption(
            transcript, confidence, language, is_final=True
        )
        
        status = "✓" if is_filler == expected_is_filler else "✗"
        print(f"{status} {description}")
        print(f"  Input: '{transcript}' (confidence: {confidence})")
        print(f"  Result: {'FILTERED' if is_filler else 'ALLOWED'} ({reason})")
        print(f"  Expected: {'FILTERED' if expected_is_filler else 'ALLOWED'}")
        print()
    
    print("=" * 60)


if __name__ == "__main__":
    # Run the test function if executed directly
    import sys
    
    if len(sys.argv) > 1 and sys.argv[1] == "test":
        asyncio.run(test_interrupt_handler())
    else:
        # Run as LiveKit worker
        cli.run_app(WorkerOptions(entrypoint_fnc=entrypoint))

