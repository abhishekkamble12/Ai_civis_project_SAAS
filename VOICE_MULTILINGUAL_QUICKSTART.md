# Multilingual Voice - Quick Start Guide

## 🚀 Get Started in 5 Minutes

### Step 1: Start the Worker

```bash
# Terminal 1: Start LiveKit worker
python -m app.voice.worker
```

### Step 2: Connect Client with Language

```javascript
// Frontend: Join room with language preference
const room = new Room();

await room.connect(liveKitUrl, token, {
  metadata: JSON.stringify({
    user_id: "user123",
    language: "hi"  // Change to: en, hi, mr, ta, gu, kn, te, ml, pa
  })
});
```

### Step 3: Test Different Languages

```javascript
// English
{ language: "en" }
// Greeting: "Namaste. I am your Techsprint assistant. How can I help you today?"

// Hindi
{ language: "hi" }
// Greeting: "नमस्ते। मैं आपका टेकस्प्रिंट सहायक हूं। मैं आपकी कैसे मदद कर सकता हूं?"

// Marathi
{ language: "mr" }
// Greeting: "नमस्कार। मी तुमचा टेकस्प्रिंट सहाय्यक आहे। मी तुम्हाला कशी मदत करू शकतो?"

// Tamil
{ language: "ta" }
// Greeting: "வணக்கம். நான் உங்கள் டெக்ஸ்பிரிண்ட் உதவியாளர். நான் உங்களுக்கு எப்படி உதவ முடியும்?"
```

---

## 🎯 What You'll Experience

### 1. Localized Greeting
When you join, you'll hear a greeting in your language.

### 2. Agent Collaboration (Spoken)
When agents collaborate, you'll hear:
- **English**: "Let me consult our healthcare expert..."
- **Hindi**: "मुझे हमारे स्वास्थ्य विशेषज्ञ से परामर्श करने दें..."

### 3. Native Language Responses
The system will:
1. Understand your speech in your language (STT)
2. Process with English agents
3. Translate response back to your language
4. Speak the response (text in your language)

---

## 🌍 Supported Languages

| Code | Language | Example Query |
|------|----------|---------------|
| `en` | English | "I was fired for my back pain. Can I sue?" |
| `hi` | Hindi | "मुझे मेरी पीठ दर्द के लिए निकाल दिया गया। क्या मैं मुकदमा कर सकता हूं?" |
| `mr` | Marathi | "मला माझ्या पाठदुखीसाठी काढून टाकण्यात आले. मी खटला भरू शकतो का?" |
| `ta` | Tamil | "என் முதுகு வலிக்காக என்னை வேலையிலிருந்து நீக்கினார்கள். நான் வழக்குத் தொடரலாமா?" |
| `gu` | Gujarati | "મને મારી પીઠના દુખાવા માટે કાઢી મૂકવામાં આવ્યો. શું હું દાવો કરી શકું?" |
| `kn` | Kannada | "ನನ್ನ ಬೆನ್ನು ನೋವಿಗಾಗಿ ನನ್ನನ್ನು ವಜಾಗೊಳಿಸಲಾಯಿತು. ನಾನು ಮೊಕದ್ದಮೆ ಹೂಡಬಹುದೇ?" |
| `te` | Telugu | "నా వెన్నునొప్పి కారణంగా నన్ను తొలగించారు. నేను దావా వేయవచ్చా?" |
| `ml` | Malayalam | "എന്റെ നടുവേദനയ്ക്ക് എന്നെ പുറത്താക്കി. എനിക്ക് കേസ് കൊടുക്കാമോ?" |
| `pa` | Punjabi | "ਮੈਨੂੰ ਮੇਰੀ ਪਿੱਠ ਦੇ ਦਰਦ ਲਈ ਕੱਢ ਦਿੱਤਾ ਗਿਆ। ਕੀ ਮੈਂ ਮੁਕੱਦਮਾ ਕਰ ਸਕਦਾ ਹਾਂ?" |

---

## 🔧 Environment Variables

```bash
# Required
export LIVEKIT_URL="wss://your-livekit-server.com"
export LIVEKIT_API_KEY="your-api-key"
export LIVEKIT_API_SECRET="your-api-secret"
export DEEPGRAM_API_KEY="your-deepgram-key"

# Optional (for memory persistence)
export DATABASE_URL="postgresql://user:pass@localhost/techsprint"
```

---

## 📱 Frontend Integration

### React Example

```typescript
import { Room, RoomEvent } from 'livekit-client';

const VoiceChat = () => {
  const [room] = useState(() => new Room());
  const [language, setLanguage] = useState('en');

  const connect = async () => {
    // Get token from your backend
    const token = await fetchToken();
    
    // Connect with language metadata
    await room.connect(LIVEKIT_URL, token, {
      metadata: JSON.stringify({
        user_id: userId,
        session_id: sessionId,
        language: language  // User's selected language
      })
    });
  };

  return (
    <div>
      <select value={language} onChange={(e) => setLanguage(e.target.value)}>
        <option value="en">English</option>
        <option value="hi">हिंदी (Hindi)</option>
        <option value="mr">मराठी (Marathi)</option>
        <option value="ta">தமிழ் (Tamil)</option>
        <option value="gu">ગુજરાતી (Gujarati)</option>
        <option value="kn">ಕನ್ನಡ (Kannada)</option>
        <option value="te">తెలుగు (Telugu)</option>
        <option value="ml">മലയാളം (Malayalam)</option>
        <option value="pa">ਪੰਜਾਬੀ (Punjabi)</option>
      </select>
      
      <button onClick={connect}>Start Voice Chat</button>
    </div>
  );
};
```

---

## 🎬 Example Conversation

### User (in Hindi):
"मुझे मेरी पीठ दर्द के लिए निकाल दिया गया। क्या मैं मुकदमा कर सकता हूं?"

### System Response:

1. **Thought Trace** (spoken):
   "मुझे हमारे स्वास्थ्य विशेषज्ञ से परामर्श करने दें..."
   *(Let me consult our healthcare expert...)*

2. **Final Answer** (spoken in Hindi):
   "हाँ, पीठ दर्द एक संरक्षित विकलांगता हो सकती है। यदि आपको इसके लिए निकाल दिया गया, तो यह गलत समाप्ति हो सकती है..."
   *(Yes, back pain can be a protected disability. If you were fired for it, this could be wrongful termination...)*

### Profile Updated:
```json
{
  "medical_conditions": {
    "back_pain": {
      "name": "Back Pain",
      "is_disability": true
    }
  },
  "employment": {
    "status": "fired",
    "reason": "back pain"
  },
  "legal_issues": {
    "wrongful_termination": {
      "issue_type": "wrongful termination",
      "status": "investigating"
    }
  }
}
```

---

## 🐛 Troubleshooting

### Issue: Greeting not in my language
**Solution**: Check that `language` is in participant metadata:
```javascript
metadata: JSON.stringify({ language: "hi" })
```

### Issue: Voice is in English but text is in Hindi
**Explanation**: Deepgram has limited multilingual TTS. Text will be in your language, but voice may be English. For production, integrate Google Cloud TTS or Azure TTS.

### Issue: Agent collaboration not spoken
**Solution**: Ensure you're using the new `collaborative_graph`:
```python
# In worker.py
from app.orchestration.collaborative_graph import collaborative_graph
self._graph = collaborative_graph  # Not build_supervisor_graph()
```

### Issue: Session not persisting
**Solution**: Enable memory persistence:
```python
# Set DATABASE_URL environment variable
export DATABASE_URL="postgresql://user:pass@localhost/techsprint"
```

---

## 📊 Performance Tips

1. **Use WebSocket for low latency**: Ensure LiveKit URL uses `wss://`
2. **Enable interim results**: Already configured in STT
3. **Optimize barge-in**: Adjust `interrupt_speech_duration` if needed
4. **Cache user profiles**: Already implemented in-memory
5. **Monitor Deepgram usage**: Track API calls for cost optimization

---

## 🎉 You're Ready!

Your multilingual voice assistant is now live with:
- ✅ 9 Indian languages
- ✅ Agent collaboration (visible)
- ✅ Session memory
- ✅ Semantic profiles
- ✅ True barge-in

Start testing and gather user feedback!

---

**Questions?** Check `MULTILINGUAL_VOICE_FIX.md` for detailed implementation docs.
