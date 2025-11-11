# Quick Start Guide

Get up and running with the LiveKit Interrupt Handler in 5 minutes!

## Installation

```bash
# Clone or download the repository
cd agents

# Install dependencies
pip install -r requirements.txt

# Or install as a package
pip install -e .
```

## Quick Test (No LiveKit Server Required)

Test the filtering logic without connecting to a LiveKit server:

```bash
python example_agent.py test
```

You should see output like:

```
==============================================================
Testing Interrupt Handler Logic
==============================================================

Test Results:
--------------------------------------------------------------
✓ Single filler word
  Input: 'umm' (confidence: 0.9)
  Result: FILTERED (only_filler_words)
  Expected: FILTERED

✓ Real command with 'wait'
  Input: 'wait one second' (confidence: 0.9)
  Result: ALLOWED (valid_interruption)
  Expected: ALLOWED
...
```

## Run Unit Tests

```bash
# Run the test suite
python test_interrupt_handler.py

# Or with pytest
pytest test_interrupt_handler.py -v
```

## Integration with Your Agent

### Step 1: Import the Handler

```python
from livekit_interrupt_handler import InterruptHandler, InterruptHandlerConfig
```

### Step 2: Configure It

```python
config = InterruptHandlerConfig(
    ignored_words=["uh", "um", "umm", "hmm", "ah"],
    confidence_threshold=0.3,
    min_transcript_length=3,
    enable_dynamic_updates=True,
)
```

### Step 3: Attach to Your Session

```python
# Create your AgentSession as usual
session = AgentSession(
    stt=your_stt,
    llm=your_llm,
    tts=your_tts,
    vad=your_vad,
    allow_interruptions=True,
)

# Create and attach the interrupt handler
handler = InterruptHandler(session, config)
handler.attach()

# Start your session
session.start(room, participant)
```

### Step 4: Monitor (Optional)

```python
# Log filtered events
def on_filtered(event):
    print(f"Filtered filler: {event.transcript}")

handler.on_filtered(on_filtered)

# Get statistics
stats = handler.get_statistics()
print(f"Filter rate: {stats['filter_rate']:.1%}")
```

## Testing with a Real LiveKit Server

### Prerequisites

1. A running LiveKit server (or use LiveKit Cloud)
2. API credentials (URL, API Key, API Secret)
3. OpenAI API key (for LLM and TTS)

### Setup Environment

```bash
export LIVEKIT_URL=wss://your-livekit-server.com
export LIVEKIT_API_KEY=your-api-key
export LIVEKIT_API_SECRET=your-api-secret
export OPENAI_API_KEY=your-openai-key
```

### Run the Example Agent

```bash
python example_agent.py
```

### Connect and Test

1. Join the room using a LiveKit client
2. Start speaking to the agent
3. Try these test scenarios:
   - Say "umm" while agent is speaking → Should be ignored
   - Say "wait" while agent is speaking → Should interrupt
   - Say "hello" while agent is quiet → Should work normally

## Common Configuration Options

### Minimal Configuration

```python
config = InterruptHandlerConfig()  # Uses sensible defaults
```

### Custom Filler Words

```python
config = InterruptHandlerConfig(
    ignored_words=["uh", "um", "like", "you know"],
)
```

### Multi-language Support

```python
config = InterruptHandlerConfig(
    language_specific_words={
        "en": ["uh", "um", "like"],
        "es": ["este", "eh", "um"],
        "hi": ["haan", "hmm", "um"],
    }
)
```

### Strict Filtering

```python
config = InterruptHandlerConfig(
    confidence_threshold=0.5,  # Higher threshold
    min_transcript_length=5,   # Longer minimum
)
```

### Permissive Filtering

```python
config = InterruptHandlerConfig(
    confidence_threshold=0.1,  # Lower threshold
    min_transcript_length=1,   # Shorter minimum
)
```

## Troubleshooting

### Issue: All interruptions are being filtered

**Solution**: Lower the `confidence_threshold` or reduce `min_transcript_length`

```python
config = InterruptHandlerConfig(
    confidence_threshold=0.2,
    min_transcript_length=2,
)
```

### Issue: Fillers are not being filtered

**Solution**: Check that the handler is attached and agent state is being tracked

```python
# Make sure you called attach()
handler.attach()

# Enable logging to see what's happening
config = InterruptHandlerConfig(log_filtered_events=True)
```

### Issue: Specific words not being filtered

**Solution**: Add them to the ignored words list

```python
handler.add_ignored_word("like")
handler.add_ignored_word("you know")
```

## Next Steps

- Read the full [README.md](README.md) for detailed documentation
- Check out [example_agent.py](example_agent.py) for a complete example
- Run [test_interrupt_handler.py](test_interrupt_handler.py) to see all test cases
- Customize the configuration for your use case

## Support

For issues or questions:
1. Check the [README.md](README.md) for detailed documentation
2. Review the test cases in [test_interrupt_handler.py](test_interrupt_handler.py)
3. Enable debug logging: `config = InterruptHandlerConfig(log_filtered_events=True)`

---

Happy coding! 🚀

