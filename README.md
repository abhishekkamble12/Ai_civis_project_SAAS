## Techsprint Multi-Agent AI System

This project is a production-ready skeleton for a **supervisor‑orchestrated, multi‑agent AI system** with plug‑and‑play support for:
- A **Supervisor Agent** that routes user queries.
- Domain agents:
  - **Legal Reasoner**
  - **Healthcare Benefit Agent**
  - **Procedure Guide**
- A LangGraph‑based orchestration layer.
- Stubs for **PostgreSQL** (structured memory) and **Qdrant** (vector memory) to support long, multi‑session conversations.

---

## 1. Project Layout

- `app/`
  - `main.py` – FastAPI application exposing `/v1/chat`.
  - `config.py` – settings/env configuration.
  - `llm/provider.py` – centralized LLM client (Groq by default).
  - `agents/`
    - `base.py` – shared agent interfaces (`AgentInput`, `AgentOutput`).
    - `legal.py` – legal reasoning agent.
    - `healthcare.py` – healthcare benefits agent.
    - `procedure.py` – procedural guidance agent.
    - `supervisor.py` – supervisor that routes to the above agents.
  - `orchestration/`
    - `state.py` – `SupervisorState` definition.
    - `graph.py` – LangGraph wiring of supervisor + agents.
  - `memory/`
    - `postgres.py` – stub for structured memory via Postgres.
    - `qdrant_client.py` – stub for vector memory via Qdrant.
- `infra/`
  - `docker-compose.yml` – services for `api`, `postgres`, and `qdrant`.
  - `Dockerfile.api` – API container image.

---

## 2. Prerequisites

- **Python**: 3.12+
- **uv**: for dependency management and running the app (`pip install uv` if not installed).
- **Groq API key** (or adjust LLM provider):
  - Set `GROQ_API_KEY` in your environment or `.env` file at the project root.

Optional (for full stack with external services):
- **Docker + Docker Compose** (for Postgres and Qdrant).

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

## 7. Extending the System

- **Memory**:
  - Implement real queries/writes in `app/memory/postgres.py` and `app/memory/qdrant_client.py` to enable persistent short‑term and long‑term memory.
- **Agents**:
  - Refine prompts in `app/agents/*` and factor prompts into a dedicated `app/llm/prompts/` module.
- **Orchestration**:
  - Extend `app/orchestration/graph.py` to:
    - Use Postgres‑backed LangGraph checkpoints.
    - Add multi‑agent or chained workflows.

This README should give you enough to install dependencies, run the API, and start iterating on the multi‑agent architecture with real memory and orchestration. 

