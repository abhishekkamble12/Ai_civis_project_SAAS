# Test Native Voice - Quick Verification

## 🎯 Quick Test: Verify Voice Speaks in Native Languages

### Prerequisites
```bash
# Start backend
cd app && python -m uvicorn main:app --reload --port 8000

# Start frontend (in another terminal)
cd frontend && npm run dev

# Open browser
http://localhost:5173
```

---

## ✅ Test 1: Hindi Voice (30 seconds)

1. **Select Language**: Click sidebar → Select "हिंदी"
2. **Enable Voice**: Click mic icon (turns teal)
3. **Send Message**: Type "नमस्ते"
4. **Expected Result**:
   - ✅ Bot responds with Hindi text
   - ✅ Bot SPEAKS in Hindi voice (you hear Hindi pronunciation)
   - ✅ NOT English voice reading Hindi words

**Status**: ⬜ PASS / ⬜ FAIL

---

## ✅ Test 2: Marathi Voice (30 seconds)

1. **Select Language**: "मराठी"
2. **Voice Enabled**: (should still be on)
3. **Send Message**: Type "नमस्कार"
4. **Expected Result**:
   - ✅ Bot responds with Marathi text
   - ✅ Bot SPEAKS in Marathi voice
   - ✅ Different pronunciation than Hindi

**Status**: ⬜ PASS / ⬜ FAIL

---

## ✅ Test 3: Tamil Voice (30 seconds)

1. **Select Language**: "தமிழ்"
2. **Send Message**: Type "வணக்கம்"
3. **Expected Result**:
   - ✅ Bot responds with Tamil text
   - ✅ Bot SPEAKS in Tamil voice
   - ✅ Distinct Tamil pronunciation

**Status**: ⬜ PASS / ⬜ FAIL

---

## ✅ Test 4: Context + Voice (1 minute)

1. **Select Language**: "हिंदी"
2. **Message 1**: "मेरा नाम प्रिया है"
   - ✅ Bot responds in Hindi
   - ✅ Bot speaks in Hindi voice
3. **Message 2**: "मेरा नाम क्या है?"
   - ✅ Bot says "आपका नाम प्रिया है"
   - ✅ Bot speaks in Hindi voice
   - ✅ Bot REMEMBERS your name!

**Status**: ⬜ PASS / ⬜ FAIL

---

## 🔍 What You Should Hear

### Hindi Voice Example:
- **Text**: "नमस्ते, मैं आपकी मदद कर सकता हूं"
- **Voice**: Should sound like natural Hindi speaker
- **NOT**: English voice saying "namaste, main aapki madad kar sakta hoon"

### Marathi Voice Example:
- **Text**: "नमस्कार, मी तुम्हाला मदत करू शकतो"
- **Voice**: Should sound like natural Marathi speaker
- **Different** from Hindi pronunciation

### Tamil Voice Example:
- **Text**: "வணக்கம், நான் உங்களுக்கு உதவ முடியும்"
- **Voice**: Should sound like natural Tamil speaker
- **Completely different** from Hindi/Marathi

---

## 🐛 If Voice is NOT in Native Language

### Symptom: English voice reading Hindi text
**Example**: Robotic English voice saying "namaste" instead of natural Hindi

### Debug Steps:

1. **Check Browser Console** (Press F12)
   ```javascript
   // Look for errors in console
   // Check what language is being used
   ```

2. **Check Language Setting**
   ```javascript
   // In browser console, run:
   localStorage.getItem('techsprint-chat-storage')
   
   // Should show: "language":"hi" (for Hindi)
   // NOT: "language":"en"
   ```

3. **Check TTS Voice**
   ```javascript
   // In browser console, run:
   speechSynthesis.getVoices().filter(v => v.lang.includes('hi'))
   
   // Should show Hindi voices available
   // Example: "Google हिन्दी", "Hindi", "Lekha"
   ```

4. **Verify Backend Response**
   - Open Network tab in browser (F12)
   - Send a Hindi message
   - Check `/v1/chat` response
   - `reply` field should contain Hindi text (not English)

5. **Check Language Mapping**
   - File: `frontend/src/hooks/useChat.ts`
   - Should have: `'hi': 'Hindi'` in LANGUAGE_MAP
   - Backend should receive `user_language: "Hindi"` (not "hi")

---

## ✅ Expected Behavior Summary

| Action | Text Response | Voice Response |
|--------|---------------|----------------|
| Select Hindi + Type Hindi | Hindi text | 🔊 Hindi voice |
| Select Marathi + Type Marathi | Marathi text | 🔊 Marathi voice |
| Select Tamil + Type Tamil | Tamil text | 🔊 Tamil voice |
| Select English + Type English | English text | 🔊 English voice |

---

## 🎯 Quick Verification Commands

### Check if backend is translating correctly:
```bash
# Send test request
curl -X POST http://localhost:8000/v1/chat \
  -H "Content-Type: application/json" \
  -d '{
    "user_id": "test-user",
    "session_id": "test-session",
    "message": "नमस्ते",
    "user_language": "Hindi"
  }'

# Response should contain Hindi text in "reply" field
```

### Check available voices in browser:
```javascript
// Open browser console (F12) and run:
speechSynthesis.getVoices().forEach(voice => {
  console.log(voice.name, voice.lang);
});

// Look for:
// - Hindi voices (hi-IN)
// - Marathi voices (mr-IN)
// - Tamil voices (ta-IN)
```

---

## 📊 Test Results

| Test | Expected | Actual | Status |
|------|----------|--------|--------|
| Hindi Voice | Hindi pronunciation | _____ | ⬜ |
| Marathi Voice | Marathi pronunciation | _____ | ⬜ |
| Tamil Voice | Tamil pronunciation | _____ | ⬜ |
| Context Memory | Remembers name | _____ | ⬜ |
| Language Switch | Changes voice | _____ | ⬜ |

---

## ✅ Success Criteria

All tests must show:
- ✅ Text response in selected language
- ✅ Voice speaks in native language (not English)
- ✅ Natural pronunciation (not robotic)
- ✅ Context memory works across messages
- ✅ Language switching changes voice

---

## 🎉 If All Tests Pass

**Congratulations!** Your voice assistant is:
- ✅ Speaking in 9 native Indian languages
- ✅ Using natural pronunciation
- ✅ Remembering conversation context
- ✅ Production-ready quality

---

## 📞 If Tests Fail

1. Check `VOICE_DEMO_GUIDE.md` for detailed troubleshooting
2. Verify all files from `PRODUCTION_READY_SUMMARY.md` are updated
3. Check browser console for JavaScript errors
4. Verify backend logs for translation errors
5. Ensure PostgreSQL is running for memory

---

**Run these tests now to verify your voice assistant is working!** 🚀

**Estimated Time**: 5 minutes
**Difficulty**: Easy
**Required**: Chrome/Edge browser, speakers/headphones
