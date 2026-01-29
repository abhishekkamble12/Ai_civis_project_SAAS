# Testing Guide - Multilingual Voice & Context Memory

## Quick Start

### 1. Start Backend
```bash
cd app
python -m uvicorn main:app --reload --port 8000
```

### 2. Start Frontend
```bash
cd frontend
npm run dev
```

### 3. Open Browser
Navigate to: `http://localhost:5173`

---

## Test Scenarios

### ✅ Test 1: English Conversation with Memory
**Goal**: Verify conversation context is working

1. Select "English" in sidebar
2. Enable voice (mic icon turns teal)
3. Send: "My name is Priya and I work as a teacher in Mumbai"
4. Wait for response
5. Send: "What is my name?"
6. **Expected**: "Your name is Priya"
7. Send: "What do I do for work?"
8. **Expected**: "You work as a teacher"
9. Send: "Where do I work?"
10. **Expected**: "You work in Mumbai"

**Status**: ✅ PASS / ❌ FAIL

---

### ✅ Test 2: Hindi Voice Response
**Goal**: Verify Hindi TTS is working

1. Select "हिंदी" (Hindi) in sidebar
2. Enable voice
3. Type: "मुझे PM-JAY के बारे में बताओ"
4. **Expected**: 
   - Response in Hindi text
   - Voice speaks in Hindi (hi-IN)
   - Natural Hindi pronunciation

**Status**: ✅ PASS / ❌ FAIL

---

### ✅ Test 3: Marathi Voice Response
**Goal**: Verify Marathi TTS is working

1. Select "मराठी" (Marathi) in sidebar
2. Enable voice
3. Type: "मला आरोग्य योजनांबद्दल माहिती हवी आहे"
4. **Expected**: 
   - Response in Marathi text
   - Voice speaks in Marathi (mr-IN)

**Status**: ✅ PASS / ❌ FAIL

---

### ✅ Test 4: Tamil Voice Response
**Goal**: Verify Tamil TTS is working

1. Select "தமிழ்" (Tamil) in sidebar
2. Enable voice
3. Type: "எனக்கு சட்ட உதவி தேவை"
4. **Expected**: 
   - Response in Tamil text
   - Voice speaks in Tamil (ta-IN)

**Status**: ✅ PASS / ❌ FAIL

---

### ✅ Test 5: Cross-Language Context
**Goal**: Verify memory works across language switches

1. Select "English"
2. Send: "I need information about PM-JAY healthcare scheme"
3. Wait for response
4. Switch to "हिंदी" (Hindi)
5. Send: "मुझे और जानकारी चाहिए" (I need more information)
6. **Expected**: 
   - Bot remembers PM-JAY context
   - Responds in Hindi about PM-JAY

**Status**: ✅ PASS / ❌ FAIL

---

### ✅ Test 6: Speech-to-Text (STT)
**Goal**: Verify voice input is working

1. Select "हिंदी" (Hindi)
2. Enable voice
3. Click microphone button in input bar
4. Speak: "मुझे स्वास्थ्य योजना चाहिए"
5. **Expected**: 
   - Text appears in input box
   - Message sent automatically
   - Response in Hindi

**Status**: ✅ PASS / ❌ FAIL

---

### ✅ Test 7: Agent Routing with Memory
**Goal**: Verify agents use conversation history

1. Select "English"
2. Send: "I am a farmer from Karnataka"
3. Send: "What healthcare schemes are available for me?"
4. **Expected**: 
   - Healthcare agent responds
   - Mentions farmer-specific schemes
   - References Karnataka location

**Status**: ✅ PASS / ❌ FAIL

---

### ✅ Test 8: Multiple Sessions
**Goal**: Verify session isolation

1. Create new session (+ button)
2. Send: "My name is Raj"
3. Create another new session
4. Send: "What is my name?"
5. **Expected**: 
   - Bot says it doesn't know
   - Each session has separate memory

**Status**: ✅ PASS / ❌ FAIL

---

### ✅ Test 9: All 9 Languages
**Goal**: Verify all languages are available

1. Click language selector
2. **Expected languages**:
   - ✅ English
   - ✅ हिंदी (Hindi)
   - ✅ मराठी (Marathi)
   - ✅ தமிழ் (Tamil)
   - ✅ ગુજરાતી (Gujarati)
   - ✅ ಕನ್ನಡ (Kannada)
   - ✅ తెలుగు (Telugu)
   - ✅ മലയാളം (Malayalam)
   - ✅ ਪੰਜਾਬੀ (Punjabi)

**Status**: ✅ PASS / ❌ FAIL

---

### ✅ Test 10: Voice Toggle Persistence
**Goal**: Verify voice state persists

1. Enable voice
2. Refresh page
3. **Expected**: Voice still enabled
4. Disable voice
5. Refresh page
6. **Expected**: Voice still disabled

**Status**: ✅ PASS / ❌ FAIL

---

## Debugging Tips

### Issue: Voice not speaking
**Check**:
1. Browser supports Web Speech API (Chrome/Edge recommended)
2. Voice is enabled (teal mic icon)
3. System volume is not muted
4. Check browser console for errors

### Issue: Wrong language voice
**Check**:
1. Language selected in sidebar matches expected
2. Check browser console: `LANGUAGE_MAP[language]`
3. Verify backend receives correct `user_language`
4. Check translator agent logs

### Issue: No conversation memory
**Check**:
1. PostgreSQL is running (`docker-compose up -d`)
2. Check backend logs for memory fetch errors
3. Verify session_id is consistent
4. Check database: `SELECT * FROM chat_history LIMIT 10;`

### Issue: Translation not working
**Check**:
1. Backend logs show translator agent execution
2. Verify Groq API key is set in `.env`
3. Check `user_language` in request payload
4. Verify translator prompt receives full language name

---

## Performance Benchmarks

| Operation | Expected Time | Acceptable Range |
|-----------|---------------|------------------|
| Message send | < 3s | 1-5s |
| Memory fetch | < 100ms | 50-200ms |
| Translation | < 1s | 500ms-2s |
| TTS start | < 500ms | 200ms-1s |
| STT recognition | Real-time | - |

---

## Browser Compatibility

| Browser | STT | TTS | Status |
|---------|-----|-----|--------|
| Chrome | ✅ | ✅ | Recommended |
| Edge | ✅ | ✅ | Recommended |
| Firefox | ❌ | ✅ | TTS only |
| Safari | ⚠️ | ✅ | Limited STT |

---

## Success Criteria

All tests must pass for production deployment:

- [ ] Test 1: English Conversation with Memory
- [ ] Test 2: Hindi Voice Response
- [ ] Test 3: Marathi Voice Response
- [ ] Test 4: Tamil Voice Response
- [ ] Test 5: Cross-Language Context
- [ ] Test 6: Speech-to-Text (STT)
- [ ] Test 7: Agent Routing with Memory
- [ ] Test 8: Multiple Sessions
- [ ] Test 9: All 9 Languages
- [ ] Test 10: Voice Toggle Persistence

**Overall Status**: ⏳ PENDING TESTING

---

## Reporting Issues

If any test fails, provide:
1. Test number and name
2. Steps to reproduce
3. Expected vs actual behavior
4. Browser console errors
5. Backend logs (if applicable)
6. Screenshots/recordings

---

**Last Updated**: 2026-01-29
**Version**: 1.0
