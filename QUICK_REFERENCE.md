# Quick Reference - Techsprint AI Assistant

## 🚀 Start Commands

```bash
# Backend
cd app
python -m uvicorn main:app --reload --port 8000

# Frontend
cd frontend
npm run dev

# Database (if not running)
docker-compose up -d
```

## 🔧 Key Files Changed

| File | Change | Purpose |
|------|--------|---------|
| `frontend/src/hooks/useChat.ts` | Added `LANGUAGE_MAP` | Maps language codes to full names |
| `frontend/src/components/Chat/Sidebar.tsx` | Added 5 languages | Total 9 Indian languages |
| `frontend/src/pages/Chat.tsx` | Removed unused import | Build fix |
| `app/agents/*.py` | Enhanced prompts | Use conversation history |

## 🌍 Supported Languages

```typescript
'en' → 'English'
'hi' → 'Hindi'      (हिंदी)
'mr' → 'Marathi'    (मराठी)
'ta' → 'Tamil'      (தமிழ்)
'gu' → 'Gujarati'   (ગુજરાતી)
'kn' → 'Kannada'    (ಕನ್ನಡ)
'te' → 'Telugu'     (తెలుగు)
'ml' → 'Malayalam'  (മലയാളം)
'pa' → 'Punjabi'    (ਪੰਜਾਬੀ)
```

## 🧪 Quick Test

```bash
# 1. Start services
docker-compose up -d
cd app && uvicorn main:app --reload &
cd frontend && npm run dev

# 2. Open browser
http://localhost:5173

# 3. Test conversation memory
Message 1: "My name is Priya"
Message 2: "What is my name?"
Expected: "Your name is Priya"

# 4. Test multilingual
Select: हिंदी
Enable: Voice (mic icon)
Type: "मुझे PM-JAY के बारे में बताओ"
Expected: Hindi response with Hindi voice
```

## 🐛 Debug Checklist

- [ ] PostgreSQL running? `docker ps`
- [ ] Backend running? `curl http://localhost:8000/docs`
- [ ] Frontend running? `http://localhost:5173`
- [ ] API key set? Check `.env` file
- [ ] Browser console errors? Press F12
- [ ] Voice supported? Use Chrome/Edge

## 📊 Architecture Flow

```
User Input (Hindi)
    ↓
Frontend (hi → Hindi)
    ↓
Backend /v1/chat
    ↓
Memory (fetch 20 msgs)
    ↓
Translator (Hindi → English)
    ↓
Supervisor (route)
    ↓
Agent (process with history)
    ↓
Translator (English → Hindi)
    ↓
Frontend Response
    ↓
TTS (hi-IN voice)
```

## 🎯 Key Features

✅ 9 Indian languages
✅ Voice input/output
✅ Conversation memory (20 msgs)
✅ Multi-agent routing
✅ Natural TTS voices
✅ Session management
✅ Error handling
✅ Graceful degradation

## 📝 Environment Variables

```bash
# Backend (.env)
DATABASE_URL=postgresql://postgres:postgres@localhost:5432/techsprint
GROQ_API_KEY=your_groq_api_key
OPENAI_API_KEY=your_openai_api_key (optional)

# Frontend (frontend/.env)
VITE_API_URL=http://localhost:8000
```

## 🔗 Important URLs

- Frontend: http://localhost:5173
- Backend API: http://localhost:8000
- API Docs: http://localhost:8000/docs
- Database: localhost:5432

## 📚 Documentation

- `MULTILINGUAL_VOICE_FIX.md` - Technical details
- `TESTING_GUIDE.md` - 10 test scenarios
- `PRODUCTION_READY_SUMMARY.md` - Deployment guide
- `QUICK_REFERENCE.md` - This file

## 🎓 What Was Fixed

1. **Multilingual Voice**: Language codes now map to full names
2. **Conversation Memory**: Agents explicitly use history in prompts
3. **All 9 Languages**: Complete Indian language support
4. **Production Quality**: Error handling, retries, graceful degradation

## ✨ Success Criteria

- ✅ Voice responds in selected language
- ✅ Agents remember previous messages
- ✅ All 9 languages available
- ✅ Natural voice pronunciation
- ✅ Session isolation working
- ✅ Error handling robust
- ✅ Build successful
- ✅ No TypeScript errors

---

**Status**: ✅ PRODUCTION READY
**Last Updated**: 2026-01-29
