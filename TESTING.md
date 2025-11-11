# Testing Guide

Comprehensive guide for testing the LiveKit Voice Interruption Handler.

## Test Levels

### 1. Unit Tests (No Dependencies)

Test the core logic without requiring LiveKit or external services.

```bash
python test_interrupt_handler.py
```

**What's tested:**
- Configuration management
- Filler word detection logic
- Word boundary matching
- Confidence threshold filtering
- Language-specific word lists
- Statistics tracking

**Expected output:**
```
==============================================================
MANUAL INTERRUPT HANDLER TESTS
==============================================================

Test Cases:
--------------------------------------------------------------

✓ Scenario: Agent Speaking: Yes
  Transcript: 'uh' (confidence: 0.9)
  Result: FILTERED (only_filler_words)
  Expected: FILTERED

✓ Scenario: Agent Speaking: Yes
  Transcript: 'wait one second' (confidence: 0.9)
  Result: ALLOWED (valid_interruption)
  Expected: ALLOWED
...
```

### 2. Integration Tests (Requires pytest)

```bash
pytest test_interrupt_handler.py -v
```

**What's tested:**
- Configuration initialization
- Dynamic word list updates
- Multi-language support
- Edge cases and error handling

### 3. Logic Tests (Standalone)

```bash
python example_agent.py test
```

**What's tested:**
- Real-world scenarios
- Mixed filler and command inputs
- Low confidence filtering
- Case-insensitive matching

### 4. Full Agent Tests (Requires LiveKit)

```bash
# Set up environment
export LIVEKIT_URL=wss://your-server.com
export LIVEKIT_API_KEY=your-key
export LIVEKIT_API_SECRET=your-secret
export OPENAI_API_KEY=your-openai-key

# Run the agent
python example_agent.py
```

## Test Scenarios

### Scenario 1: User Filler While Agent Quiet

**Setup:**
- Agent has finished speaking
- Agent state: "listening" or "idle"

**Action:**
- User says "umm" or "hmm"

**Expected Result:**
- ✅ System registers speech event normally
- ✅ No filtering occurs
- ✅ Agent may respond if it's a valid turn

**How to verify:**
```python
# Check logs for:
# "Agent state: listening"
# No "Filtered filler" messages
```

### Scenario 2: User Filler While Agent Speaking

**Setup:**
- Agent is actively speaking
- Agent state: "speaking"

**Action:**
- User says "uh", "umm", or "hmm"

**Expected Result:**
- ✅ Filler is detected and filtered
- ✅ Agent continues speaking without interruption
- ✅ Log shows "Filtered filler interruption"

**How to verify:**
```python
# Check logs for:
# "Agent state: speaking"
# "Filtered filler interruption: 'umm'"
# Agent continues TTS output
```

### Scenario 3: Mixed Filler and Command

**Setup:**
- Agent is speaking
- Agent state: "speaking"

**Action:**
- User says "umm okay stop"

**Expected Result:**
- ✅ NOT filtered (contains valid command)
- ✅ Agent stops speaking
- ✅ Agent processes the command

**How to verify:**
```python
# Check logs for:
# "Agent state: speaking" → "listening"
# No "Filtered filler" message
# Agent stops TTS
```

### Scenario 4: Real User Interruption

**Setup:**
- Agent is speaking
- Agent state: "speaking"

**Action:**
- User says "wait one second" or "no not that one"

**Expected Result:**
- ✅ NOT filtered (valid interruption)
- ✅ Agent stops immediately
- ✅ Agent acknowledges interruption

**How to verify:**
```python
# Check logs for:
# "valid_interruption" in filter reason
# Agent state changes to "listening"
```

### Scenario 5: Background Murmur (Low Confidence)

**Setup:**
- Agent is speaking
- Background noise causes low-confidence ASR

**Action:**
- STT picks up "hmm yeah" with confidence < 0.3

**Expected Result:**
- ✅ Filtered due to low confidence
- ✅ Agent continues speaking
- ✅ Log shows "low_confidence" reason

**How to verify:**
```python
# Check logs for:
# "Filtered filler interruption"
# "reason: low_confidence_0.2"
```

## Verification Checklist

### ✅ Correctness

- [ ] Filler words are filtered when agent is speaking
- [ ] Filler words are NOT filtered when agent is quiet
- [ ] Real commands interrupt the agent
- [ ] Mixed input (filler + command) interrupts the agent
- [ ] Low confidence transcripts are filtered
- [ ] High confidence real speech is not filtered

### ✅ Robustness

- [ ] Works with rapid speech
- [ ] Handles background noise
- [ ] Manages fast turn-taking
- [ ] No crashes or exceptions
- [ ] Graceful degradation if STT fails

### ✅ Real-time Performance

- [ ] No noticeable lag added
- [ ] VAD performance unchanged
- [ ] Agent response time normal
- [ ] Memory usage stable

### ✅ Multi-language

- [ ] English fillers detected
- [ ] Hindi fillers detected
- [ ] Spanish fillers detected
- [ ] Language-specific words work
- [ ] Falls back gracefully for unknown languages

### ✅ Dynamic Updates

- [ ] Can add words at runtime
- [ ] Can remove words at runtime
- [ ] Changes take effect immediately
- [ ] No errors when updating

## Debugging

### Enable Detailed Logging

```python
import logging
logging.basicConfig(level=logging.DEBUG)

config = InterruptHandlerConfig(log_filtered_events=True)
```

### Check Statistics

```python
stats = handler.get_statistics()
print(f"Total interruptions: {stats['total_interruptions']}")
print(f"Filtered: {stats['filtered_interruptions']}")
print(f"Allowed: {stats['allowed_interruptions']}")
print(f"Filter rate: {stats['filter_rate']:.1%}")
```

### Monitor Events

```python
def on_filtered(event):
    print(f"Filtered: '{event.transcript}'")
    print(f"  Reason: {event.filtered_reason}")
    print(f"  Language: {event.language}")
    print(f"  Agent state: {event.agent_state}")

handler.on_filtered(on_filtered)
```

## Performance Testing

### Measure Latency

```python
import time

class LatencyMonitor:
    def __init__(self):
        self.latencies = []
    
    def on_filtered(self, event):
        latency = time.time() - event.timestamp
        self.latencies.append(latency)
        print(f"Filter latency: {latency*1000:.2f}ms")

monitor = LatencyMonitor()
handler.on_filtered(monitor.on_filtered)
```

### Stress Test

```python
# Simulate rapid interruptions
for i in range(100):
    # Simulate user saying "umm"
    # Check that all are filtered correctly
    pass
```

## Common Issues and Solutions

### Issue: Tests fail with "No module named 'livekit'"

**Solution:**
```bash
pip install -r requirements.txt
```

### Issue: "RuntimeError: AgentSession isn't running"

**Solution:** Make sure to call `session.start()` before using the handler

### Issue: Fillers not being filtered

**Possible causes:**
1. Handler not attached: Call `handler.attach()`
2. Agent state not tracked: Check event listeners
3. Word not in list: Add with `handler.add_ignored_word()`

### Issue: Real speech being filtered

**Possible causes:**
1. Confidence threshold too high: Lower it
2. Min length too high: Reduce it
3. Word accidentally in ignored list: Remove it

## Automated Test Suite

Run the full automated test suite:

```bash
# Run all tests
pytest test_interrupt_handler.py -v

# Run specific test class
pytest test_interrupt_handler.py::TestFillerDetection -v

# Run with coverage
pytest test_interrupt_handler.py --cov=livekit_interrupt_handler
```

## Manual Test Protocol

1. **Setup** (5 min)
   - Install dependencies
   - Configure environment
   - Start LiveKit server

2. **Basic Tests** (10 min)
   - Run unit tests
   - Run logic tests
   - Verify all pass

3. **Integration Tests** (15 min)
   - Start example agent
   - Connect with client
   - Test each scenario

4. **Edge Cases** (10 min)
   - Test rapid speech
   - Test background noise
   - Test language switching

5. **Performance** (5 min)
   - Monitor latency
   - Check memory usage
   - Verify no degradation

**Total time: ~45 minutes**

## Success Criteria

All tests should pass with:
- ✅ 100% of unit tests passing
- ✅ All scenarios behaving as expected
- ✅ No added latency > 10ms
- ✅ No memory leaks
- ✅ No crashes or exceptions

---

For questions or issues, refer to the main [README.md](README.md) or check the example code in [example_agent.py](example_agent.py).

