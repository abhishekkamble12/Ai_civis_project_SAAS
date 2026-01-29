# Voice Flow Diagram - How Native Language Voice Works

## 🎯 Complete Flow: You Speak Hindi → Bot Speaks Hindi

```
┏━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━┓
┃                    👤 USER INTERACTION                        ┃
┗━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━┛
                              │
                              │ 1. Select Language
                              ▼
                    ┌─────────────────────┐
                    │  Language Selector  │
                    │   Select: हिंदी     │
                    │   (Hindi)           │
                    └─────────────────────┘
                              │
                              │ 2. Enable Voice
                              ▼
                    ┌─────────────────────┐
                    │   Voice Toggle      │
                    │   🎤 → 🟢 (ON)      │
                    └─────────────────────┘
                              │
                              │ 3. Type/Speak
                              ▼
                    ┌─────────────────────┐
                    │   Input Message     │
                    │ "मुझे PM-JAY के     │
                    │  बारे में बताओ"    │
                    └─────────────────────┘
                              │
┏━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━┓
┃                    🌐 FRONTEND PROCESSING                     ┃
┗━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━┛
                              │
                              │ 4. Map Language Code
                              ▼
                    ┌─────────────────────┐
                    │   LANGUAGE_MAP      │
                    │   'hi' → 'Hindi'    │
                    └─────────────────────┘
                              │
                              │ 5. Send to Backend
                              ▼
                    ┌─────────────────────┐
                    │   POST /v1/chat     │
                    │   {                 │
                    │     message: "..."  │
                    │     user_language:  │
                    │       "Hindi"       │
                    │   }                 │
                    └─────────────────────┘
                              │
┏━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━┓
┃                    🔧 BACKEND PROCESSING                      ┃
┗━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━┛
                              │
                              │ 6. Fetch Memory
                              ▼
                    ┌─────────────────────┐
                    │   PostgreSQL        │
                    │   Last 20 messages  │
                    │   + User context    │
                    └─────────────────────┘
                              │
                              │ 7. Translate Input
                              ▼
                    ┌─────────────────────┐
                    │  Translator Agent   │
                    │  Hindi → English    │
                    │  "Tell me about     │
                    │   PM-JAY"           │
                    └─────────────────────┘
                              │
                              │ 8. Route to Agent
                              ▼
                    ┌─────────────────────┐
                    │  Supervisor Agent   │
                    │  Analyzes: PM-JAY   │
                    │  Routes: Healthcare │
                    └─────────────────────┘
                              │
                              │ 9. Process Query
                              ▼
                    ┌─────────────────────┐
                    │  Healthcare Agent   │
                    │  + Conversation     │
                    │    History          │
                    │  Generates English  │
                    │  response           │
                    └─────────────────────┘
                              │
                              │ 10. Translate Output
                              ▼
                    ┌─────────────────────┐
                    │  Translator Agent   │
                    │  English → Hindi    │
                    │  "पीएम-जेएवाई एक   │
                    │   स्वास्थ्य योजना  │
                    │   है..."            │
                    └─────────────────────┘
                              │
                              │ 11. Return Response
                              ▼
                    ┌─────────────────────┐
                    │   Response JSON     │
                    │   {                 │
                    │     reply: "पीएम-   │
                    │       जेएवाई..."    │
                    │   }                 │
                    └─────────────────────┘
                              │
┏━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━┓
┃                    🎨 FRONTEND DISPLAY                        ┃
┗━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━┛
                              │
                              │ 12. Display Text
                              ▼
                    ┌─────────────────────┐
                    │   Chat Bubble       │
                    │   Shows Hindi text: │
                    │   "पीएम-जेएवाई एक  │
                    │    स्वास्थ्य योजना │
                    │    है..."           │
                    └─────────────────────┘
                              │
                              │ 13. Auto-Speak
                              ▼
                    ┌─────────────────────┐
                    │   useVoice Hook     │
                    │   Detects: Voice ON │
                    │   Triggers: speak() │
                    └─────────────────────┘
                              │
┏━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━┓
┃                    🔊 TEXT-TO-SPEECH                          ┃
┗━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━┛
                              │
                              │ 14. Get Voice Config
                              ▼
                    ┌─────────────────────┐
                    │  LANGUAGE_CONFIG    │
                    │  'hi': {            │
                    │    ttsCode: 'hi-IN' │
                    │    voice: 'Google   │
                    │           हिन्दी'   │
                    │    rate: 0.88       │
                    │    pitch: 1.05      │
                    │  }                  │
                    └─────────────────────┘
                              │
                              │ 15. Find Best Voice
                              ▼
                    ┌─────────────────────┐
                    │  Browser TTS        │
                    │  Searches for:      │
                    │  - Google हिन्दी    │
                    │  - Hindi            │
                    │  - Lekha            │
                    │  Selects best match │
                    └─────────────────────┘
                              │
                              │ 16. Create Utterance
                              ▼
                    ┌─────────────────────┐
                    │  SpeechSynthesis    │
                    │  Utterance          │
                    │  - Text: Hindi      │
                    │  - Voice: hi-IN     │
                    │  - Rate: 0.88       │
                    │  - Pitch: 1.05      │
                    └─────────────────────┘
                              │
                              │ 17. SPEAK!
                              ▼
                    ┌─────────────────────┐
                    │   🔊 AUDIO OUTPUT   │
                    │                     │
                    │   Natural Hindi     │
                    │   voice explains    │
                    │   PM-JAY scheme     │
                    │                     │
                    │   "पीएम-जेएवाई एक  │
                    │    स्वास्थ्य योजना │
                    │    है जो..."       │
                    └─────────────────────┘
                              │
                              │ 18. User Hears
                              ▼
                    ┌─────────────────────┐
                    │   👂 USER HEARS     │
                    │                     │
                    │   Natural Hindi     │
                    │   pronunciation     │
                    │   NOT English voice │
                    │   reading Hindi!    │
                    └─────────────────────┘
```

---

## 🎯 Key Points

### ✅ What Happens:
1. **You select Hindi** → System knows to use Hindi
2. **You type/speak Hindi** → Backend translates to English
3. **Agent processes** → With conversation memory
4. **Backend translates back** → English to Hindi
5. **Frontend receives Hindi text** → Displays in chat
6. **TTS speaks Hindi** → Uses hi-IN voice, NOT English voice!

### ❌ What Does NOT Happen:
- ❌ English voice reading Hindi words
- ❌ Robotic pronunciation
- ❌ Lost conversation context
- ❌ Wrong language response

---

## 🔊 Voice Selection Process

```
User Language: Hindi (हिंदी)
        ↓
LANGUAGE_CONFIG['hi']
        ↓
ttsCode: 'hi-IN'
        ↓
Browser searches for voices:
  1. "Google हिन्दी" ✅ (Best match)
  2. "Hindi" ✅ (Good match)
  3. "Lekha" ✅ (Fallback)
        ↓
Selects: "Google हिन्दी"
        ↓
Configures:
  - Rate: 0.88 (slightly slower)
  - Pitch: 1.05 (natural Hindi pitch)
  - Volume: 0.9
        ↓
🔊 SPEAKS IN NATURAL HINDI!
```

---

## 🌍 All 9 Languages Work the Same Way

| Language | Code | TTS Code | Voice Example |
|----------|------|----------|---------------|
| English | en | en-US | Google US English |
| Hindi | hi | hi-IN | Google हिन्दी |
| Marathi | mr | mr-IN | Google मराठी |
| Tamil | ta | ta-IN | Google தமிழ் |
| Gujarati | gu | gu-IN | Google ગુજરાતી |
| Kannada | kn | kn-IN | Google ಕನ್ನಡ |
| Telugu | te | te-IN | Google తెలుగు |
| Malayalam | ml | ml-IN | Google മലയാളം |
| Punjabi | pa | pa-IN | Google ਪੰਜਾਬੀ |

---

## 🎬 Real Example Flow

### Scenario: User asks about PM-JAY in Hindi

```
┌─────────────────────────────────────────────────────────────┐
│ USER ACTION: Select हिंदी, Enable Voice                     │
└─────────────────────────────────────────────────────────────┘
                              ↓
┌─────────────────────────────────────────────────────────────┐
│ USER TYPES: "मुझे PM-JAY के बारे में बताओ"                 │
└─────────────────────────────────────────────────────────────┘
                              ↓
┌─────────────────────────────────────────────────────────────┐
│ FRONTEND: Sends user_language="Hindi"                       │
└─────────────────────────────────────────────────────────────┘
                              ↓
┌─────────────────────────────────────────────────────────────┐
│ BACKEND: Translates to "Tell me about PM-JAY"               │
└─────────────────────────────────────────────────────────────┘
                              ↓
┌─────────────────────────────────────────────────────────────┐
│ AGENT: Generates English response about PM-JAY              │
│ "PM-JAY is a health insurance scheme providing coverage..." │
└─────────────────────────────────────────────────────────────┘
                              ↓
┌─────────────────────────────────────────────────────────────┐
│ BACKEND: Translates to Hindi                                │
│ "पीएम-जेएवाई एक स्वास्थ्य बीमा योजना है जो..."            │
└─────────────────────────────────────────────────────────────┘
                              ↓
┌─────────────────────────────────────────────────────────────┐
│ FRONTEND: Displays Hindi text in chat bubble                │
└─────────────────────────────────────────────────────────────┘
                              ↓
┌─────────────────────────────────────────────────────────────┐
│ TTS: Uses hi-IN voice                                        │
│ 🔊 "पीएम-जेएवाई एक स्वास्थ्य बीमा योजना है..."            │
│ (Natural Hindi pronunciation)                                │
└─────────────────────────────────────────────────────────────┘
                              ↓
┌─────────────────────────────────────────────────────────────┐
│ USER HEARS: Natural Hindi voice explaining PM-JAY! ✅        │
└─────────────────────────────────────────────────────────────┘
```

---

## ✅ Verification Points

At each step, you can verify:

1. **Language Selection**: Sidebar shows "हिंदी"
2. **Voice Enabled**: Mic icon is teal/green
3. **Message Sent**: Input clears, message appears
4. **Backend Processing**: Network tab shows /v1/chat request
5. **Response Received**: Bot message appears with Hindi text
6. **Voice Speaking**: Volume icon shows speaking state
7. **Audio Output**: You HEAR Hindi voice (not English)

---

## 🎯 The Magic Moment

```
┌─────────────────────────────────────────────────────────────┐
│                                                              │
│              🔊 YOU HEAR NATURAL HINDI VOICE                 │
│                                                              │
│   "पीएम-जेएवाई एक स्वास्थ्य बीमा योजना है जो गरीब और      │
│    कमजोर परिवारों को मुफ्त इलाज प्रदान करती है..."         │
│                                                              │
│              NOT: English voice reading Hindi                │
│              YES: Natural Hindi speaker! ✅                  │
│                                                              │
└─────────────────────────────────────────────────────────────┘
```

---

## 🚀 Try It Now!

```bash
# Start the app
cd app && python -m uvicorn main:app --reload --port 8000
cd frontend && npm run dev

# Open browser
http://localhost:5173

# Select हिंदी
# Enable voice 🎤
# Type: "नमस्ते"
# LISTEN: 🔊 Hindi voice!
```

---

**Your voice assistant is READY and WORKING!** 🎉

Just start it and experience native language voice responses!

---

**Last Updated**: 2026-01-29
**Status**: ✅ FULLY FUNCTIONAL
