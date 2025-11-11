"""
Test agent for LiveKit Playground with Interrupt Handler
Run with: python test_agent_playground.py dev
"""

import asyncio
import logging
import os
from dotenv import load_dotenv

from livekit import rtc
from livekit.agents import (
    AutoSubscribe,
    JobContext,
    WorkerOptions,
    cli,
)
from livekit.agents.voice import AgentSession
from livekit.plugins import deepgram, openai, silero

# Import our interrupt handler
from livekit_interrupt_handler import InterruptHandler, InterruptHandlerConfig

# Load environment variables
load_dotenv()

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


async def entrypoint(ctx: JobContext):
    """Main entry point for the agent"""
    
    logger.info(f"🚀 Connecting to room: {ctx.room.name}")
    await ctx.connect(auto_subscribe=AutoSubscribe.AUDIO_ONLY)
    
    # Wait for the first participant to join
    participant = await ctx.wait_for_participant()
    logger.info(f"👤 Participant joined: {participant.identity}")
    
    # Configure the interrupt handler
    interrupt_config = InterruptHandlerConfig(
        # English and Hindi fillers
        ignored_words=["uh", "um", "umm", "hmm", "ah", "haan", "like", "you know"],
        confidence_threshold=0.3,
        min_transcript_length=3,
        enable_dynamic_updates=True,
        log_filtered_events=True,
    )
    
    logger.info("🔧 Creating agent session...")
    
    # Create the agent session
    session = AgentSession(
        stt=deepgram.STT(),
        llm=openai.LLM(model="gpt-4o-mini"),
        tts=openai.TTS(voice="alloy"),
        vad=silero.VAD.load(),
        allow_interruptions=True,
    )
    
    logger.info("🛡️ Attaching interrupt handler...")
    
    # Create and attach the interrupt handler
    interrupt_handler = InterruptHandler(session, interrupt_config)
    interrupt_handler.attach()
    
    # Log filtered interruptions
    def on_filtered(event):
        logger.info(
            f"🚫 FILTERED FILLER: '{event.transcript}' "
            f"(reason: {event.filtered_reason}, confidence: {event.confidence:.2f})"
        )
    
    interrupt_handler.on_filtered(on_filtered)
    
    # Log allowed interruptions coming from the session's transcription events.
    # Note: UserInputTranscribedEvent does not include a confidence field, so
    # we log the transcript and language instead.
    def on_allowed(event):
        logger.info(
            f"✅ ALLOWED INTERRUPTION: '{event.transcript}' "
            f"(language: {event.language or 'unknown'}, final: {event.is_final})"
        )

    # InterruptHandler does not expose an `on_allowed` API. Subscribe to the
    # AgentSession transcription events directly to observe allowed interruptions.
    session.on("user_input_transcribed", on_allowed)
    
    # Set initial context for the LLM
    session.chat_ctx.append(
        text=(
            "You are a helpful and friendly voice assistant. "
            "Keep your responses natural and conversational. "
            "You can be interrupted at any time by the user. "
            "When answering questions, provide detailed but concise responses. "
            "If the user asks you to tell a story or explain something, "
            "speak for at least 20-30 seconds to give them time to test interruptions."
        ),
        role="system",
    )
    
    logger.info("▶️ Starting agent session...")
    
    # Start the session
    session.start(ctx.room, participant)
    
    # Initial greeting
    await session.say(
        "Hello! I'm your voice assistant with smart interruption handling. "
        "I can tell when you're just saying 'umm' or 'hmm' versus when you actually want to interrupt me. "
        "Try asking me to tell you a story, and then test interrupting me with fillers like 'umm' or real commands like 'stop'!"
    )
    
    logger.info("✅ Agent is ready! Listening for user input...")
    
    # Log statistics periodically
    async def log_stats():
        while True:
            await asyncio.sleep(30)  # Every 30 seconds
            stats = interrupt_handler.get_statistics()
            logger.info(
                f"\n📊 STATISTICS (last 30s):\n"
                f"   Total Interruptions: {stats['total_interruptions']}\n"
                f"   Filtered (fillers): {stats['filtered_interruptions']}\n"
                f"   Allowed (real): {stats['allowed_interruptions']}\n"
                f"   Filter Rate: {stats['filter_rate']:.1%}\n"
            )
    
    asyncio.create_task(log_stats())
    
    # Keep the agent running
    await asyncio.sleep(float('inf'))


if __name__ == "__main__":
    # Verify environment variables
    required_vars = ["LIVEKIT_URL", "LIVEKIT_API_KEY", "LIVEKIT_API_SECRET", "OPENAI_API_KEY"]
    missing_vars = [var for var in required_vars if not os.getenv(var)]
    
    if missing_vars:
        logger.error(f"❌ Missing required environment variables: {', '.join(missing_vars)}")
        logger.error("Please check your .env file!")
        exit(1)
    
    logger.info("✅ All required environment variables found")
    logger.info(f"🌐 LiveKit URL: {os.getenv('LIVEKIT_URL')}")
    
    # Run the agent
    cli.run_app(
        WorkerOptions(
            entrypoint_fnc=entrypoint,
        )
    )

