## Techsprint Multi-Agent AI System

This project is a production-ready **supervisor‑orchestrated, multi‑agent AI system** with:
- A **Supervisor Agent** that routes user queries with full conversation memory
- Domain agents: **Legal Reasoner**, **Healthcare Benefit Agent**, **Procedure Guide**, **RAG Expert**
- **LangGraph‑based orchestration** with multilingual input/output shell
- **PostgreSQL** for persistent conversation memory and user profiles
- **React frontend** with voice input/output capabilities
- **LiveKit + Deepgram** real‑time voice agent (optional)

---

## 🚀 Recent Updates (Production-Ready)

### ✅ Memory Integration
- **Persistent conversation memory**: Last 20 messages loaded into agent context
- **Episodic memory updates**: User profiles enriched after each conversation
- **Session history API**: Frontend loads conversation history on mount
- **Graceful degradation**: System works without database

### ✅ Voice Features
- **Web Speech API integration**: Browser-based STT with language detection
- **Text-to-Speech**: Auto-speak assistant responses with voice toggle
- **Multi-language support**: STT supports en-US, hi-IN, mr-IN, ta-IN
- **Recording indicators**: Visual feedback for voice recording state

### ✅ Frontend Improvements
- **Session persistence**: History synced between frontend and backend
- **Error handling**: Retry logic with exponential backoff
- **Loading states**: History loading and message sending indicators
- **Auto-scroll**: Smooth scrolling to new messages
- **Voice controls**: Mic button with recording state management

---

## 1. Project Layout

- `app/`
  - `main.py` – FastAPI application with `/v1/chat` and `/v1/history` endpoints
  - `config.py` – settings/env configuration
  - `llm/provider.py` – centralized LLM client (Groq by default)
  - `agents/`
    - `base.py` – shared agent interfaces (`AgentInput`, `AgentOutput`, `Agent` protocol)
    - `legal.py` – legal reasoning agent
    - `healthcare.py` – healthcare benefits agent
    - `procedure.py` – procedural guidance agent
    - `rag_agent.py` – RAG‑style government schemes expert
    - `supervisor.py` – supervisor with memory-aware routing
    - `translator.py` – multilingual shell (translate input → English, localize output → user language)
  - `orchestration/`
    - `state.py` – `SupervisorState` definition with user context and memory
    - `graph.py` – LangGraph wiring of translator + supervisor + agents
  - `memory/`
    - `postgres.py` – production-ready PostgreSQL memory with conversation history
    - `qdrant_client.py` – stub for vector memory via Qdrant
  - `voice/`
    - `adapter.py` – `GraphLLM` adapter for LiveKit integration
    - `main.py` – LiveKit worker with Deepgram STT/TTS
- `frontend/` – **React TypeScript frontend**
  - `src/components/Chat/` – Chat UI components with voice integration
  - `src/hooks/` – `useChat`, `useVoice` hooks for API and voice features
  - `src/stores/` – Zustand state management with persistence
  - `src/lib/api.ts` – API client with retry logic and error handling
- `infra/`
  - `docker-compose.yml` – services for `api`, `postgres`, and `qdrant`
  - `Dockerfile.api` – API container image
  - `init.sql` – PostgreSQL schema with indexes

---

## 2. Prerequisites

- **Python**: 3.12+
- **Node.js**: 18+ (for React frontend)
- **uv**: for Python dependency management (`pip install uv`)
- **Groq API key**: Set `GROQ_API_KEY` in your environment

Optional:
- **Docker + Docker Compose** (for Postgres and Qdrant)
- **LiveKit** account (for voice agent)
- **Deepgram** API key (for STT/TTS)

---

## 3. Configuration

### Backend (.env in project root)
```env
GROQ_API_KEY=your_groq_api_key_here
DATABASE_URL=postgresql://ai:ai_password@localhost:5432/ai_core

# Optional: Voice features
LIVEKIT_URL=wss://your-livekit-instance.livekit.cloud
LIVEKIT_API_KEY=your_livekit_api_key
LIVEKIT_API_SECRET=your_livekit_api_secret
DEEPGRAM_API_KEY=your_deepgram_api_key
```

### Frontend (frontend/.env)
```env
VITE_API_URL=http://localhost:8000
```

---

## 4. Quick Start

### Option A: Full Stack with Docker
```bash
# Start backend services
cd infra
docker compose up --build -d

# Start frontend
cd ../frontend
npm install
npm run dev
```

### Option B: Local Development
```bash
# Backend
uv sync
uv run uvicorn app.main:app --host 0.0.0.0 --port 8000 --reload

# Frontend (new terminal)
cd frontend
npm install
npm run dev
```

Visit `http://localhost:5173` for the React frontend.

---

## 5. API Endpoints

### POST /v1/chat
Send a message and get AI response with memory context.

```bash
curl -X POST http://localhost:8000/v1/chat \
  -H "Content-Type: application/json" \
  -d '{
    "user_id": "user-1",
    "session_id": "session-1", 
    "message": "I want to know my eligibility for PM-JAY.",
    "user_language": "English"
  }'
```

### GET /v1/history/{session_id}
Retrieve conversation history for a session.

```bash
curl http://localhost:8000/v1/history/session-1
```

---

## 6. Voice Features

### Browser Voice (Frontend)
- **Speech-to-Text**: Click mic button to start recording
- **Text-to-Speech**: Assistant responses auto-speak when voice is enabled
- **Language Support**: Automatically detects and uses appropriate STT language
- **Visual Feedback**: Recording indicators and voice status

### LiveKit Voice Agent (Optional)
```bash
uv run python -m app.voice.main
```

Real-time voice conversations with multilingual support.

---

## 7. Memory System

### Conversation Memory
- **Short-term**: Last 20 messages injected into agent context
- **Episodic**: User conversation topics stored and updated
- **Persistent**: All messages saved to PostgreSQL with timestamps
- **Session-aware**: History loaded on frontend mount

### Database Schema
```sql
user_profiles:
  - user_id, static_context (JSONB), episodic_memory (JSONB)
  
chat_history:
  - session_id, user_id, role, content, agent_name, created_at
  - Indexed on session_id for fast retrieval
```

---

## 8. Frontend Architecture

### State Management
- **Zustand**: Persistent chat state with localStorage
- **React Query**: API calls with caching and retry logic
- **Session sync**: Frontend sessions persisted to backend

### Voice Integration
- **Web Speech API**: Browser-native STT/TTS
- **Language mapping**: UI language → STT language codes
- **Error handling**: Graceful fallback when voice not supported

### UI/UX Features
- **Auto-scroll**: Smooth scrolling to new messages
- **Loading states**: Visual feedback for all async operations
- **Error handling**: User-friendly error messages with retry
- **Responsive**: Mobile-optimized chat interface

---

## 9. Production Deployment

### Environment Variables
Ensure all required environment variables are set:
- `GROQ_API_KEY` (required)
- `DATABASE_URL` (for persistence)
- `VITE_API_URL` (frontend API endpoint)

### Docker Deployment
```bash
cd infra
docker compose -f docker-compose.yml -f docker-compose.prod.yml up -d
```

### Health Checks
- API: `GET /docs` (FastAPI docs)
- Database: Connection tested on startup
- Frontend: Build with `npm run build`

---

## 10. Extending the System

### Adding New Agents
1. Create agent in `app/agents/`
2. Register in `supervisor.py`
3. Update routing logic

### Memory Enhancements
- Implement Qdrant vector memory for semantic search
- Add conversation summarization
- Implement user preference learning

### Frontend Features
- Add file upload for document analysis
- Implement conversation export
- Add user authentication

This system is now production-ready with full memory integration, voice capabilities, and a polished React frontend.