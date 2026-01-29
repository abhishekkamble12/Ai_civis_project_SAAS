## Techsprint Multi-Agent AI System

This project is a production-ready skeleton for a **supervisor‑orchestrated, multi‑agent AI system** with:
- A **Supervisor Agent** that routes user queries.
- Domain agents:
  - **Legal Reasoner**
  - **Healthcare Benefit Agent**
  - **Procedure Guide**
  - **RAG Expert** (government schemes / policy expert)
- A LangGraph‑based orchestration layer (with multilingual input/output shell).
- **PostgreSQL** for user profiles, chat history, and graph state.
- **Qdrant** (stubbed) for vector memory to support long, multi‑session conversations.
- A **Streamlit** chat frontend and an optional **LiveKit + Deepgram** real‑time voice agent.

---

## 1. Project Layout

- `app/`
  - `main.py` – FastAPI application exposing `/v1/chat`.
  - `config.py` – settings/env configuration.
  - `llm/provider.py` – centralized LLM client (Groq by default).
  - `agents/`
    - `base.py` – shared agent interfaces (`AgentInput`, `AgentOutput`, `Agent` protocol).
    - `legal.py` – legal reasoning agent.
    - `healthcare.py` – healthcare benefits agent.
    - `procedure.py` – procedural guidance agent.
    - `rag_agent.py` – RAG‑style government schemes expert (LLM‑only for now, ready for Qdrant).
    - `supervisor.py` – supervisor that routes to the above agents.
    - `translator.py` – multilingual shell (translate input → English, localize output → user language).
  - `orchestration/`
    - `state.py` – `SupervisorState` definition, including `user_context` and `user_language`.
    - `graph.py` – LangGraph wiring of translator + supervisor + agents.
  - `memory/`
    - `postgres.py` – stub for structured memory via Postgres.
    - `qdrant_client.py` – stub for vector memory via Qdrant.
  - `voice/`
    - `adapter.py` – `GraphLLM` adapter that calls the LangGraph app from LiveKit.
    - `main.py` – LiveKit worker entrypoint using Deepgram STT/TTS.
- `infra/`
  - `docker-compose.yml` – services for `api`, `postgres`, and `qdrant`.
  - `Dockerfile.api` – API container image.
  - `init.sql` – Postgres schema for `user_profiles` and `chat_history`.
- `streamlit_app.py` – Streamlit chat UI for testing the API.

---

## 2. Prerequisites

- **Python**: 3.12+
- **uv**: for dependency management and running the app (`pip install uv` if not installed).
- **Groq API key** (or adjust LLM provider):
  - Set `GROQ_API_KEY` in your environment or `.env` file at the project root.

Optional (for full stack with external services):
- **Docker + Docker Compose** (for Postgres and Qdrant).
- **LiveKit** account & room setup (for the voice agent).
- **Deepgram** API key (for STT/TTS in the voice agent).

---

## 3. Configuration

Create a `.env` file in the project root (next to `pyproject.toml`) with at least:

```env
GROQ_API_KEY=your_groq_api_key_here
```

You can also override defaults from `app/config.py`, for example:

```env
ENVIRONMENT=local
API_HOST=0.0.0.0
API_PORT=8000
```

For database and voice/LiveKit integration you can add:

```env
DATABASE_URL=postgresql://ai:ai_password@localhost:5432/ai_core

LIVEKIT_URL=wss://your-livekit-instance.livekit.cloud
LIVEKIT_API_KEY=your_livekit_api_key
LIVEKIT_API_SECRET=your_livekit_api_secret

# Deepgram API key (either spelling is accepted by config)
DEEPGRAM_API_KEY=your_deepgram_api_key
# or legacy:
DEEPGRA_API_KEY=your_deepgram_api_key
```

---

## 4. Install Dependencies (Local)

From the project root:

```bash
uv sync
```

This installs all dependencies defined in `pyproject.toml` and `uv.lock`.

---

## 5. Run the API Locally (Without Docker)

From the project root:

```bash
uv run uvicorn app.main:app --host 0.0.0.0 --port 8000 --reload
```

Then, send a request to the chat endpoint, for example with `curl`:

```bash
curl -X POST http://localhost:8000/v1/chat ^
  -H "Content-Type: application/json" ^
  -d "{\"user_id\": \"user-1\", \"session_id\": \"session-1\", \"message\": \"I want to know my eligibility for PM-JAY.\"}"
```

Expected response shape:

```json
{
  "session_id": "session-1",
  "reply": "...model-generated answer...",
  "routed_agent": "healthcare"
}
```

> Note: At this stage, the Postgres and Qdrant “memory” modules are stubs. The system still runs end‑to‑end, but without persisted memory.

---

## 6. Run via Docker Compose (API + Postgres + Qdrant)

1. Ensure Docker and Docker Compose are installed.
2. From the project root, build and start the stack:

```bash
cd infra
docker compose up --build
```

This will:
- Build the `api` service using `infra/Dockerfile.api`.
- Start:
  - `api` on port `8000`.
  - `postgres` on port `5432`.
  - `qdrant` on ports `6333`/`6334`.

3. In another terminal, call the API:

```bash
curl -X POST http://localhost:8000/v1/chat ^
  -H "Content-Type: application/json" ^
  -d "{\"user_id\": \"user-1\", \"session_id\": \"session-1\", \"message\": \"Explain my rights under a rental agreement.\"}"
```

---

## 7. Streamlit Frontend (Multilingual Chat)

From the project root, with the FastAPI backend running on port `8000`:

```bash
uv run streamlit run streamlit_app.py
```

In the Streamlit UI:
- Backend URL should be `http://localhost:8000` (or your deployed FastAPI URL).
- You can speak/type in Hindi, English, etc.; the backend’s translator agent will normalize to English, route via the supervisor, and localize responses back to your language.

---

## 8. LiveKit Voice Agent (Optional)

With `LIVEKIT_*` and `DEEPGRAM_API_KEY` configured in `.env`, you can run the voice worker:

```bash
uv run python -m app.voice.main
```

This starts a LiveKit `VoicePipelineAgent` that:
- Uses **Deepgram STT** (`nova-2-general`) for multilingual speech recognition.
- Sends recognized text into the LangGraph supervisor graph via `GraphLLM`.
- Uses **Deepgram TTS** (`aura-asteria-en`) to speak back the answer.

Join the configured LiveKit room from a client to have real‑time voice conversations with the Techsprint assistant.

---

## 9. Extending the System

- **Memory**:
  - Implement real queries/writes in `app/memory/postgres.py` and `app/memory/qdrant_client.py` to enable persistent short‑term and long‑term memory.
- **Agents**:
  - Refine prompts in `app/agents/*` and factor prompts into a dedicated `app/llm/prompts/` module.
- **Orchestration**:
  - Extend `app/orchestration/graph.py` to:
    - Use Postgres‑backed LangGraph checkpoints.
    - Add multi‑agent or chained workflows.

This README should give you enough to install dependencies, run the API, and start iterating on the multi‑agent architecture with real memory and orchestration. 

