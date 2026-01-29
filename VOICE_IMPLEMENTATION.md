# 🎤 Voice Implementation Details

## Architecture Overview

```
┌─────────────────────────────────────────────────────────────┐
│                    React Components                          │
│  ┌──────────────────┐  ┌──────────────────┐                │
│  │   InputBar       │  │   ChatBubble     │                │
│  │  (Recording UI)  │  │  (Playback UI)   │                │
│  └────────┬─────────┘  └────────┬─────────┘                │
│           │                     │                           │
│           └─────────┬───────────┘                           │
│                     │                                       │
│           ┌─────────▼──────────┐                           │
│           │   useVoice Hook    │                           │
│           │  (Voice Logic)     │                           │
│           └─────────┬──────────┘                           │
│                     │                                       │
│     ┌───────────────┼───────────────┐                      │
│     │               │               │                      │
│  ┌──▼──┐      ┌─────▼────┐    ┌────▼──┐                   │
│  │ STT │      │ Language │    │ TTS  │                   │
│  │     │      │ Config   │    │      │                   │
│  └─────┘      └──────────┘    └──────┘                   │
│                                                            │
│           Web Speech API (Browser Native)                 │
└─────────────────────────────────────────────────────────────┘
```

## Component Hierarchy

### InputBar Component
```
InputBar
├── Voice Toggle Button
│   └── Triggers useVoice.startRecording()
├── Recording Indicator
│   └── Shows when isRecording = true
├── Speaking Indicator
│   └── Shows when isSpeaking = true
├── Voice Status Badge
│   └── Shows "Voice ON" when enabled
└── Textarea
    └── Populated with transcript
```

### ChatBubble Component
```
ChatBubble
├── Message Content
├── Volume Button
│   ├── Triggers useVoice.speak() on click
│   └── Shows VolumeX when isSpeaking
└── Copy Button
    └── Copies message to clipboard
```

### useVoice Hook
```
useVoice()
├── State Management
│   ├── isSupported: boolean
│   ├── isRecording: boolean
│   ├── isSpeaking: boolean
│   └── transcript: string
├── STT Functions
│   ├── startRecording()
│   ├── stopRecording()
│   └── clearTranscript()
├── TTS Functions
│   ├── speak(text)
│   └── stopSpeaking()
└── Helper Functions
    ├── getLangConfig()
    ├── findBestVoice()
    ├── cleanTextForSpeech()
    └── splitTextIntoChunks()
```

## Data Flow

### Speech-to-Text Flow
```
User speaks
    ↓
SpeechRecognition.start()
    ↓
Browser captures audio
    ↓
Interim results → setTranscript() → InputBar updates
    ↓
Final result → setTranscript() → Message sent
    ↓
SpeechRecognition.onend() → setRecording(false)
```

### Text-to-Speech Flow
```
Assistant response received
    ↓
ChatBubble renders
    ↓
useEffect detects isVoiceEnabled
    ↓
speak(message.content) called
    ↓
cleanTextForSpeech() removes markdown
    ↓
splitTextIntoChunks() creates chunks
    ↓
For each chunk:
  ├── Create SpeechSynthesisUtterance
  ├── Set voice, rate, pitch, volume
  ├── Set language code
  ├── Speak chunk
  └── Wait for onend event
    ↓
setIsSpeaking(false) when complete
```

## Language Configuration System

### Structure
```typescript
LANGUAGE_CONFIG: Record<string, {
    sttCode: string;           // Speech Recognition language
    ttsCode: string;           // Text-to-Speech language
    voicePreference: string[]; // Preferred voice names
    rate: number;              // Speech rate (0.5-2.0)
    pitch: number;             // Voice pitch (0.5-2.0)
    volume: number;            // Volume (0.0-1.0)
}>
```

### Example: Hindi
```typescript
'hi': {
    sttCode: 'hi-IN',
    ttsCode: 'hi-IN',
    voicePreference: ['Google हिन्दी', 'Hindi', 'Lekha'],
    rate: 0.88,      // Slightly slower for clarity
    pitch: 1.05,     // Slightly higher for warmth
    volume: 0.9,     // Comfortable listening level
}
```

### Rationale
- **Rate**: Slower (0.85-0.95) for non-native speakers
- **Pitch**: Language-specific for authenticity
- **Volume**: Consistent (0.9) for comfort
- **Voice Preference**: Multiple options for fallback

## Voice Selection Algorithm

```
findBestVoice(language)
    ↓
Get all available voices from browser
    ↓
Try 1: Exact match (e.g., hi-IN)
    ├─ Found? Return voice
    └─ Not found? Continue
    ↓
Try 2: Language prefix (e.g., hi-*)
    ├─ Found? Return voice
    └─ Not found? Continue
    ↓
Try 3: Preferred voice names
    ├─ For each preference:
    │   ├─ Check voice.name.toLowerCase()
    │   ├─ Check voice.name exact match
    │   └─ Found? Return voice
    └─ Not found? Continue
    ↓
Try 4: Any voice with language
    ├─ Found? Return voice
    └─ Not found? Continue
    ↓
Try 5: First available voice
    ├─ Found? Return voice
    └─ Not found? Return null
```

## Text Processing Pipeline

### Input
```
"# Healthcare Benefits\n\nPM-JAY covers **hospitalization**. 
It includes *emergency* care. [Learn more](link)"
```

### Step 1: Remove Markdown
```
"Healthcare Benefits\n\nPM-JAY covers hospitalization. 
It includes emergency care. Learn more"
```

### Step 2: Remove Headers
```
"PM-JAY covers hospitalization. 
It includes emergency care. Learn more"
```

### Step 3: Normalize Newlines
```
"PM-JAY covers hospitalization. It includes emergency care. Learn more"
```

### Step 4: Normalize Spaces
```
"PM-JAY covers hospitalization. It includes emergency care. Learn more"
```

### Output
```
"PM-JAY covers hospitalization. It includes emergency care. Learn more"
```

## Chunking Strategy

### Input
```
"PM-JAY covers hospitalization. It includes emergency care. 
It also covers diagnostic tests. Benefits include free treatment. 
Coverage extends to family members."
```

### Chunking (max 500 chars)
```
Chunk 1: "PM-JAY covers hospitalization."
Chunk 2: "It includes emergency care."
Chunk 3: "It also covers diagnostic tests."
Chunk 4: "Benefits include free treatment."
Chunk 5: "Coverage extends to family members."
```

### Playback
```
Speak Chunk 1
    ↓ (wait for onend)
Wait 300ms
    ↓
Speak Chunk 2
    ↓ (wait for onend)
Wait 300ms
    ↓
... continue until all chunks played
    ↓
setIsSpeaking(false)
```

## Error Handling

### STT Errors
```
Recognition.onerror
    ├─ 'no-speech': User didn't speak
    ├─ 'audio-capture': Microphone not available
    ├─ 'network': Network error
    ├─ 'not-allowed': Permission denied
    └─ Other: Log and continue
    ↓
setRecording(false)
```

### TTS Errors
```
Utterance.onerror
    ├─ 'network': Network error
    ├─ 'synthesis-unavailable': TTS not available
    └─ Other: Log and continue
    ↓
setIsSpeaking(false)
```

### Graceful Degradation
```
Voice not supported?
    ├─ Show "Voice Not Supported" message
    ├─ Disable voice buttons
    ├─ Keep text-only mode functional
    └─ App continues normally
```

## Performance Optimization

### Voice Caching
```
First load:
    ├─ Browser loads available voices
    ├─ Voices cached in browser memory
    └─ Subsequent calls use cache

Subsequent loads:
    ├─ Voices already available
    ├─ No reload needed
    └─ Instant voice selection
```

### Chunk Processing
```
Sequential playback:
    ├─ One chunk at a time
    ├─ No concurrent speech
    ├─ Prevents audio conflicts
    └─ Better resource usage

Queue management:
    ├─ speakQueueRef tracks chunks
    ├─ Prevents duplicate playback
    ├─ Allows stopping mid-speech
    └─ Clean state management
```

### Memory Management
```
After speech ends:
    ├─ Clear utteranceRef
    ├─ Clear speakQueueRef
    ├─ Reset isSpeaking state
    └─ Release audio resources
```

## Browser API Integration

### Web Speech API
```
SpeechRecognition
├── Properties
│   ├── continuous: false (single utterance)
│   ├── interimResults: true (show partial)
│   └── lang: 'language-REGION'
├── Methods
│   ├── start()
│   ├── stop()
│   └── abort()
└── Events
    ├── onstart
    ├── onresult
    ├── onend
    └── onerror

SpeechSynthesis
├── Methods
│   ├── speak(utterance)
│   ├── cancel()
│   └── pause()
└── Properties
    └── getVoices()

SpeechSynthesisUtterance
├── Properties
│   ├── text
│   ├── voice
│   ├── rate
│   ├── pitch
│   ├── volume
│   └── lang
└── Events
    ├── onstart
    ├── onend
    ├── onerror
    └── onpause
```

## State Management

### useVoice Hook State
```typescript
// From useChatStore
const { language, isVoiceEnabled, isRecording, setRecording } = useChatStore();

// Local state
const [transcript, setTranscript] = useState('');
const [isSupported, setIsSupported] = useState(false);
const [isSpeaking, setIsSpeaking] = useState(false);

// Refs (don't trigger re-renders)
const recognitionRef = useRef<SpeechRecognition | null>(null);
const synthRef = useRef<SpeechSynthesis | null>(null);
const utteranceRef = useRef<SpeechSynthesisUtterance | null>(null);
const speakQueueRef = useRef<string[]>([]);
```

### State Transitions
```
Recording:
    false → true (onstart)
    true → false (onend, onerror)

Speaking:
    false → true (speak called)
    true → false (onend, onerror, stopSpeaking)

Transcript:
    '' → partial (interim results)
    partial → final (final results)
    final → '' (clearTranscript)
```

## Testing Checklist

- [ ] STT works in all 9 languages
- [ ] TTS works in all 9 languages
- [ ] Voice selection fallback works
- [ ] Text cleaning removes all markdown
- [ ] Chunking preserves meaning
- [ ] Pauses between chunks feel natural
- [ ] Recording indicator shows correctly
- [ ] Speaking indicator shows correctly
- [ ] Stop buttons work
- [ ] Error handling graceful
- [ ] Works on Chrome, Edge, Firefox, Safari
- [ ] Works on mobile devices
- [ ] Works with screen readers
- [ ] Performance acceptable
- [ ] No memory leaks
- [ ] No console errors

## Deployment Checklist

- [ ] All tests passing
- [ ] No TypeScript errors
- [ ] No console warnings
- [ ] Documentation complete
- [ ] Code reviewed
- [ ] Performance tested
- [ ] Accessibility tested
- [ ] Cross-browser tested
- [ ] Mobile tested
- [ ] Ready for production

---

This implementation provides a solid, production-ready foundation for multilingual voice features! 🚀