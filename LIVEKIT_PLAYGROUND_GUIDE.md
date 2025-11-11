# Testing with LiveKit Playground

Complete guide to test your LiveKit Voice Interruption Handler with LiveKit Playground.

## Prerequisites

✅ **Virtual Environment Created**: Python 3.9.13 venv  
✅ **Dependencies Installed**: All LiveKit packages installed  
✅ **API Keys Ready**: Stored in `.env` file  

## Step 1: Verify Your .env File

Make sure your `.env` file contains all necessary API keys:

```bash
# LiveKit Server Credentials
LIVEKIT_URL=wss://your-livekit-server.livekit.cloud
LIVEKIT_API_KEY=your-api-key
LIVEKIT_API_SECRET=your-api-secret

# OpenAI API Key (for LLM and TTS)
OPENAI_API_KEY=sk-your-openai-key

# Deepgram API Key (for STT)
DEEPGRAM_API_KEY=your-deepgram-key
```

## Step 2: Activate Virtual Environment

```bash
# On Windows (Git Bash)
source venv/Scripts/activate

# On Windows (CMD)
venv\Scripts\activate

# On Windows (PowerShell)
.\venv\Scripts\Activate.ps1

# On Linux/Mac
source venv/bin/activate
```

You should see `(venv)` in your terminal prompt.

## Step 3: Create a Test Agent Script

Create a file named `test_agent_playground.py`:

```python
"""
Test agent for LiveKit Playground with Interrupt Handler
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
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


async def entrypoint(ctx: JobContext):
    """Main entry point for the agent"""
    
    logger.info(f"Connecting to room: {ctx.room.name}")
    await ctx.connect(auto_subscribe=AutoSubscribe.AUDIO_ONLY)
    
    # Wait for the first participant to join
    participant = await ctx.wait_for_participant()
    logger.info(f"Participant joined: {participant.identity}")
    
    # Configure the interrupt handler
    interrupt_config = InterruptHandlerConfig(
        ignored_words=["uh", "um", "umm", "hmm", "ah", "haan"],
        confidence_threshold=0.3,
        min_transcript_length=3,
        enable_dynamic_updates=True,
        log_filtered_events=True,
    )
    
    # Create the agent session
    session = AgentSession(
        stt=deepgram.STT(),
        llm=openai.LLM(model="gpt-4o-mini"),
        tts=openai.TTS(voice="alloy"),
        vad=silero.VAD.load(),
        allow_interruptions=True,
    )
    
    # Create and attach the interrupt handler
    interrupt_handler = InterruptHandler(session, interrupt_config)
    interrupt_handler.attach()
    
    # Log filtered interruptions
    def on_filtered(event):
        logger.info(
            f"🚫 Filtered filler: '{event.transcript}' "
            f"(reason: {event.filtered_reason}, confidence: {event.confidence:.2f})"
        )
    
    interrupt_handler.on_filtered(on_filtered)
    
    # Set initial context for the LLM
    session.chat_ctx.append(
        text=(
            "You are a helpful voice assistant. "
            "Keep your responses concise and natural. "
            "You can be interrupted at any time."
        ),
        role="system",
    )
    
    # Start the session
    session.start(ctx.room, participant)
    
    # Initial greeting
    await session.say("Hello! I'm your voice assistant. How can I help you today?")
    
    # Log statistics periodically
    async def log_stats():
        while True:
            await asyncio.sleep(30)  # Every 30 seconds
            stats = interrupt_handler.get_statistics()
            logger.info(
                f"📊 Stats - Total: {stats['total_interruptions']}, "
                f"Filtered: {stats['filtered_interruptions']}, "
                f"Allowed: {stats['allowed_interruptions']}, "
                f"Filter Rate: {stats['filter_rate']:.1%}"
            )
    
    asyncio.create_task(log_stats())


if __name__ == "__main__":
    cli.run_app(
        WorkerOptions(
            entrypoint_fnc=entrypoint,
        )
    )
```

## Step 4: Run the Agent

```bash
# Make sure venv is activated
python test_agent_playground.py dev
```

You should see output like:
```
INFO:livekit:Connecting to LiveKit server...
INFO:__main__:Connecting to room: test-room
INFO:__main__:Participant joined: user-123
INFO:livekit.agents:Agent session started
```

## Step 5: Access LiveKit Playground

### Option A: LiveKit Cloud Playground

1. Go to https://cloud.livekit.io/
2. Sign in to your account
3. Navigate to **Playground** or **Agents**
4. Click **"Test Agent"** or **"Join Room"**
5. Enter the room name (shown in your terminal)
6. Click **"Join"**

### Option B: Local LiveKit Server Playground

1. If running LiveKit server locally, go to: `http://localhost:7880/`
2. Enter your room name
3. Click **"Join Room"**

## Step 6: Test the Interrupt Handler

Once connected to the playground, test these scenarios:

### Test 1: Filler While Agent is Quiet
1. Wait for the agent to finish speaking
2. Say "umm" or "hmm"
3. **Expected**: Your speech is registered normally
4. **Check logs**: No "Filtered filler" message

### Test 2: Filler While Agent is Speaking
1. While the agent is speaking, say "uh" or "umm"
2. **Expected**: Agent continues speaking without interruption
3. **Check logs**: You should see `🚫 Filtered filler: 'umm'`

### Test 3: Real Interruption
1. While the agent is speaking, say "wait" or "stop"
2. **Expected**: Agent stops immediately
3. **Check logs**: No "Filtered filler" message

### Test 4: Mixed Filler and Command
1. While the agent is speaking, say "umm okay stop"
2. **Expected**: Agent stops (contains valid command)
3. **Check logs**: No "Filtered filler" message

### Test 5: Multiple Fillers
1. While the agent is speaking, say "uh hmm um"
2. **Expected**: Agent continues speaking
3. **Check logs**: `🚫 Filtered filler: 'uh hmm um'`

## Step 7: Monitor Statistics

Every 30 seconds, you'll see statistics in the logs:

```
📊 Stats - Total: 15, Filtered: 8, Allowed: 7, Filter Rate: 53.3%
```

This shows:
- **Total**: Total number of interruption attempts
- **Filtered**: How many were filtered as fillers
- **Allowed**: How many were allowed through
- **Filter Rate**: Percentage of interruptions that were filtered

## Troubleshooting

### Issue: Agent doesn't connect

**Solution**: Check your `.env` file:
```bash
# Verify environment variables are loaded
python -c "from dotenv import load_dotenv; import os; load_dotenv(); print('LIVEKIT_URL:', os.getenv('LIVEKIT_URL'))"
```

### Issue: "No module named 'livekit_interrupt_handler'"

**Solution**: Make sure you're in the correct directory:
```bash
cd c:/Users/HP/OneDrive\ -\ IIT\ Kanpur/Documents/Desktop/agents
python test_agent_playground.py dev
```

### Issue: STT not working

**Solution**: Check Deepgram API key:
```bash
# Test Deepgram connection
python -c "from livekit.plugins import deepgram; print('Deepgram plugin loaded')"
```

### Issue: Can't hear the agent

**Solution**: 
1. Check your browser's microphone/speaker permissions
2. Make sure OpenAI TTS is working:
```bash
python -c "from livekit.plugins import openai; print('OpenAI plugin loaded')"
```

## Advanced Testing

### Test with Different Languages

Modify the config to test Hindi fillers:

```python
interrupt_config = InterruptHandlerConfig(
    ignored_words=["uh", "um", "haan", "hmm"],
    language_specific_words={
        "hi": ["haan", "hmm", "um"],
        "en": ["uh", "um", "like"],
    },
)
```

### Test Dynamic Updates

Add runtime word list updates:

```python
# After creating interrupt_handler
interrupt_handler.add_ignored_word("like")
interrupt_handler.add_ignored_word("you know")
logger.info("Added 'like' and 'you know' to ignored words")
```

### Test with Custom Prompts

Change the agent's behavior:

```python
session.chat_ctx.append(
    text=(
        "You are a customer service agent. "
        "Provide detailed explanations. "
        "Speak for at least 30 seconds per response."
    ),
    role="system",
)
```

This makes the agent speak longer, giving you more time to test interruptions.

## Expected Behavior Summary

| User Input | Agent State | Expected Result | Log Message |
|------------|-------------|-----------------|-------------|
| "umm" | Quiet | Registered normally | None |
| "umm" | Speaking | Ignored, continues | 🚫 Filtered filler |
| "wait" | Speaking | Stops immediately | None |
| "umm stop" | Speaking | Stops (has command) | None |
| "uh hmm" | Speaking | Ignored, continues | 🚫 Filtered filler |

## Next Steps

1. **Test all scenarios** listed above
2. **Monitor the logs** for filtered events
3. **Check statistics** every 30 seconds
4. **Try edge cases** like rapid speech or background noise
5. **Test multi-language** if needed

## Clean Up

When done testing:

```bash
# Stop the agent (Ctrl+C)
# Deactivate virtual environment
deactivate
```

---

**Happy Testing!** 🎉

If you encounter any issues, check the logs for detailed error messages and refer to the main [README.md](README.md) for more information.

