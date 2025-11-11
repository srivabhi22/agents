# Architecture Overview

## System Architecture

```
┌─────────────────────────────────────────────────────────────────────┐
│                         LiveKit Voice Agent                         │
│                                                                     │
│  ┌───────────────────────────────────────────────────────────────┐ │
│  │                      AgentSession                             │ │
│  │                                                               │ │
│  │  ┌──────────┐  ┌──────────┐  ┌──────────┐  ┌──────────┐     │ │
│  │  │   VAD    │  │   STT    │  │   LLM    │  │   TTS    │     │ │
│  │  │ (Silero) │  │(Deepgram)│  │ (GPT-4)  │  │ (OpenAI) │     │ │
│  │  └──────────┘  └──────────┘  └──────────┘  └──────────┘     │ │
│  │       │             │              │             │           │ │
│  │       └─────────────┴──────────────┴─────────────┘           │ │
│  │                          │                                   │ │
│  │                    Event System                              │ │
│  │                          │                                   │ │
│  │       ┌──────────────────┼──────────────────┐                │ │
│  │       │                  │                  │                │ │
│  │  agent_state_changed  user_input_transcribed  ...           │ │
│  │                                                               │ │
│  └───────────────────────────────────────────────────────────────┘ │
│                          │                                         │
│                          │ Event Listeners                         │
│                          ▼                                         │
│  ┌───────────────────────────────────────────────────────────────┐ │
│  │              InterruptHandler (Extension Layer)               │ │
│  │                                                               │ │
│  │  ┌─────────────────────────────────────────────────────────┐ │ │
│  │  │  State Tracking                                         │ │ │
│  │  │  • Monitors agent_state_changed events                  │ │ │
│  │  │  • Tracks when agent is speaking vs. listening         │ │ │
│  │  │  • Maintains _is_agent_speaking flag                   │ │ │
│  │  └─────────────────────────────────────────────────────────┘ │ │
│  │                                                               │ │
│  │  ┌─────────────────────────────────────────────────────────┐ │ │
│  │  │  Filler Detection                                       │ │ │
│  │  │  • Intercepts user_input_transcribed events             │ │ │
│  │  │  • Applies filtering logic if agent is speaking         │ │ │
│  │  │  • Removes filler words using regex                     │ │ │
│  │  │  • Checks confidence threshold                          │ │ │
│  │  │  • Decides: filter or allow                             │ │ │
│  │  └─────────────────────────────────────────────────────────┘ │ │
│  │                                                               │ │
│  │  ┌─────────────────────────────────────────────────────────┐ │ │
│  │  │  Configuration                                          │ │ │
│  │  │  • ignored_words list                                   │ │ │
│  │  │  • language_specific_words dict                         │ │ │
│  │  │  • confidence_threshold                                 │ │ │
│  │  │  • min_transcript_length                                │ │ │
│  │  └─────────────────────────────────────────────────────────┘ │ │
│  │                                                               │ │
│  └───────────────────────────────────────────────────────────────┘ │
│                                                                     │
└─────────────────────────────────────────────────────────────────────┘
```

## Data Flow

### 1. Normal Speech Flow (Agent NOT Speaking)

```
User speaks → VAD detects → STT transcribes → Event emitted
                                                    │
                                                    ▼
                                          InterruptHandler
                                                    │
                                          Agent speaking? NO
                                                    │
                                                    ▼
                                          Allow all speech
                                                    │
                                                    ▼
                                          LLM processes → TTS responds
```

### 2. Filler Detection Flow (Agent IS Speaking)

```
User says "umm" → VAD detects → STT transcribes → Event emitted
                                                        │
                                                        ▼
                                              InterruptHandler
                                                        │
                                              Agent speaking? YES
                                                        │
                                                        ▼
                                              Apply filler detection
                                                        │
                                    ┌───────────────────┴───────────────────┐
                                    │                                       │
                              Is filler only?                         Contains real words?
                                    │                                       │
                                   YES                                     NO
                                    │                                       │
                                    ▼                                       ▼
                            Filter it out                           Allow interruption
                                    │                                       │
                                    ▼                                       ▼
                          Agent continues speaking              Agent stops, processes input
```

## Filtering Algorithm

```
┌─────────────────────────────────────────────────────────────┐
│  _is_filler_interruption(transcript, confidence, language)  │
└─────────────────────────────────────────────────────────────┘
                            │
                            ▼
                ┌───────────────────────┐
                │  Empty transcript?    │
                └───────────────────────┘
                    │              │
                   YES            NO
                    │              │
                    ▼              ▼
            Return FILTERED   Normalize text
                              (lowercase, strip)
                                   │
                                   ▼
                    ┌──────────────────────────────┐
                    │  Get ignored words for lang  │
                    └──────────────────────────────┘
                                   │
                                   ▼
                    ┌──────────────────────────────┐
                    │  Remove all filler words     │
                    │  using regex word boundaries │
                    └──────────────────────────────┘
                                   │
                                   ▼
                    ┌──────────────────────────────┐
                    │  Anything meaningful left?   │
                    └──────────────────────────────┘
                        │                    │
                       NO                   YES
                        │                    │
                        ▼                    ▼
                Return FILTERED    Check confidence threshold
                                            │
                                ┌───────────┴───────────┐
                                │                       │
                          Below threshold         Above threshold
                                │                       │
                                ▼                       ▼
                        Return FILTERED         Return ALLOWED
```

## Component Interaction

### InterruptHandler Lifecycle

```
1. Initialization
   ┌─────────────────────────────────────┐
   │  handler = InterruptHandler(        │
   │      session,                       │
   │      config                         │
   │  )                                  │
   └─────────────────────────────────────┘
                    │
                    ▼
2. Attachment
   ┌─────────────────────────────────────┐
   │  handler.attach()                   │
   │  • Register event listeners         │
   │  • Initialize state tracking        │
   └─────────────────────────────────────┘
                    │
                    ▼
3. Runtime
   ┌─────────────────────────────────────┐
   │  Event Loop                         │
   │  • Listen for agent state changes   │
   │  • Listen for transcriptions        │
   │  • Apply filtering logic            │
   │  • Emit filtered events             │
   └─────────────────────────────────────┘
                    │
                    ▼
4. Monitoring (Optional)
   ┌─────────────────────────────────────┐
   │  handler.on_filtered(callback)      │
   │  stats = handler.get_statistics()   │
   └─────────────────────────────────────┘
```

## Event Flow Diagram

```
Time ──────────────────────────────────────────────────────────────▶

Agent:  [Speaking..................] [Listening] [Speaking........]
                                                                    
User:        "umm"      "wait"           "hello"      "uh"
             │          │                │            │
             ▼          ▼                ▼            ▼
VAD:      Detected   Detected         Detected     Detected
             │          │                │            │
             ▼          ▼                ▼            ▼
STT:      "umm"      "wait"           "hello"      "uh"
             │          │                │            │
             ▼          ▼                ▼            ▼
Handler:  FILTER     ALLOW            ALLOW        FILTER
             │          │                │            │
             ▼          ▼                ▼            ▼
Result:   Continue   Stop &           Process      Continue
          speaking   process          normally     speaking
```

## Configuration Structure

```
InterruptHandlerConfig
├── ignored_words: List[str]
│   ├── "uh"
│   ├── "um"
│   ├── "umm"
│   ├── "hmm"
│   └── ...
│
├── language_specific_words: Dict[str, List[str]]
│   ├── "en": ["uh", "um", "like"]
│   ├── "hi": ["haan", "hmm"]
│   ├── "es": ["eh", "este"]
│   └── ...
│
├── confidence_threshold: float (0.3)
├── min_transcript_length: int (3)
├── enable_dynamic_updates: bool (True)
└── log_filtered_events: bool (True)
```

## Multi-language Support

```
Transcript arrives with language code
            │
            ▼
┌───────────────────────────┐
│  Get base ignored_words   │
└───────────────────────────┘
            │
            ▼
┌───────────────────────────────────────┐
│  Language code provided?              │
└───────────────────────────────────────┘
        │                    │
       YES                  NO
        │                    │
        ▼                    ▼
┌──────────────────┐   Use base words only
│  Get lang-       │
│  specific words  │
└──────────────────┘
        │
        ▼
┌──────────────────┐
│  Merge with      │
│  base words      │
└──────────────────┘
        │
        ▼
┌──────────────────┐
│  Return combined │
│  word list       │
└──────────────────┘
```

## Performance Characteristics

### Time Complexity
- **Filler Detection**: O(n × m) where n = transcript length, m = ignored words count
- **Regex Matching**: O(n) per word with compiled patterns
- **Event Processing**: O(1) for state tracking

### Space Complexity
- **Handler State**: O(1) - minimal state (boolean flag)
- **Configuration**: O(m) where m = total ignored words
- **Statistics**: O(1) - fixed counters

### Latency
```
Event arrives → Handler processes → Decision made
     0ms              <1ms              <1ms
                                        
Total overhead: <1ms per event
```

## Integration Points

### 1. AgentSession Events
```python
session.on("agent_state_changed", handler._on_agent_state_changed)
session.on("user_input_transcribed", handler._on_user_input_transcribed)
```

### 2. User Callbacks
```python
handler.on_filtered(user_callback)
```

### 3. Statistics API
```python
stats = handler.get_statistics()
# Returns: {
#   'total_interruptions': int,
#   'filtered_interruptions': int,
#   'allowed_interruptions': int,
#   'filter_rate': float
# }
```

## Error Handling

```
Event arrives
     │
     ▼
Try to process
     │
     ├─ Success → Apply filtering logic
     │
     └─ Exception
          │
          ▼
     Log error
          │
          ▼
     Allow interruption (fail-safe)
          │
          ▼
     Continue operation
```

## Thread Safety

- **Event-driven**: All operations triggered by events
- **No shared mutable state**: Each handler instance independent
- **Async-safe**: Compatible with asyncio event loop
- **No locks needed**: Single-threaded event processing

---

This architecture ensures:
- ✅ Non-invasive integration
- ✅ Real-time performance
- ✅ Robust error handling
- ✅ Easy to extend and maintain
- ✅ Production-ready reliability

