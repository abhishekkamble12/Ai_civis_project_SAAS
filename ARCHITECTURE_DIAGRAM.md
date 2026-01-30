# Techsprint Production Architecture

## System Overview

```
┌─────────────────────────────────────────────────────────────────────┐
│                         USER INTERFACES                              │
│  ┌──────────────┐  ┌──────────────┐  ┌──────────────┐              │
│  │   Web App    │  │  Voice Call  │  │  Mobile App  │              │
│  │  (React)     │  │  (LiveKit)   │  │  (Future)    │              │
│  └──────────────┘  └──────────────┘  └──────────────┘              │
└─────────────────────────────────────────────────────────────────────┘
           │                    │                    │
           │ HTTP/REST          │ WebRTC            │ HTTP/REST
           ↓                    ↓                    ↓
┌─────────────────────────────────────────────────────────────────────┐
│                         API GATEWAY LAYER                            │
│  ┌──────────────────────────────────────────────────────────────┐  │
│  │                    FastAPI Server                             │  │
│  │  - /v1/chat (text)                                           │  │
│  │  - /v1/history (conversation)                                │  │
│  │  - CORS, Auth, Rate Limiting                                 │  │
│  └──────────────────────────────────────────────────────────────┘  │
│                                                                      │
│  ┌──────────────────────────────────────────────────────────────┐  │
│  │                LiveKit Voice Worker                           │  │
│  │  - Real-time voice processing                                │  │
│  │  - Barge-in support (Silero VAD)                            │  │
│  │  - Deepgram STT/TTS                                          │  │
│  └──────────────────────────────────────────────────────────────┘  │
└─────────────────────────────────────────────────────────────────────┘
                              ↓
┌─────────────────────────────────────────────────────────────────────┐
│                    ORCHESTRATION LAYER                               │
│  ┌──────────────────────────────────────────────────────────────┐  │
│  │                   LangGraph Supervisor                        │  │
│  │                                                               │  │
│  │  ┌─────────────┐  ┌─────────────┐  ┌─────────────┐         │  │
│  │  │ Translate   │→ │   Route     │→ │   Agent     │         │  │
│  │  │   Input     │  │  (Supervisor)│  │  Execute    │         │  │
│  │  └─────────────┘  └─────────────┘  └─────────────┘         │  │
│  │                                            ↓                  │  │
│  │                                     ┌─────────────┐          │  │
│  │                                     │   Reflect   │          │  │
│  │                                     │  (QA Gate)  │          │  │
│  │                                     └─────────────┘          │  │
│  │                                       ↙         ↘             │  │
│  │                              Approved           Rejected      │  │
│  │                                 ↓                  ↓          │  │
│  │                          ┌─────────────┐   ┌─────────────┐  │  │
│  │                          │  Localize   │   │ Regenerate  │  │  │
│  │                          │   Output    │   │ (w/critique)│  │  │
│  │                          └─────────────┘   └─────────────┘  │  │
│  │                                                  ↓ (loop)    │  │
│  │                                            Back to Reflect   │  │
│  └──────────────────────────────────────────────────────────────┘  │
└─────────────────────────────────────────────────────────────────────┘
                              ↓
┌─────────────────────────────────────────────────────────────────────┐
│                      AGENT LAYER                                     │
│  ┌────────────────┐  ┌────────────────┐  ┌────────────────┐        │
│  │   Healthcare   │  │     Legal      │  │   Procedure    │        │
│  │     Agent      │  │     Agent      │  │     Agent      │        │
│  │  (PM-JAY, etc) │  │  (Contracts)   │  │  (Step-by-step)│        │
│  └────────────────┘  └────────────────┘  └────────────────┘        │
│                                                                      │
│  ┌────────────────┐  ┌────────────────┐  ┌────────────────┐        │
│  │   RAG Expert   │  │   Translator   │  │   Reflector    │        │
│  │  (Policy Docs) │  │  (Multilingual)│  │  (QA/Safety)   │        │
│  └────────────────┘  └────────────────┘  └────────────────┘        │
└─────────────────────────────────────────────────────────────────────┘
                              ↓
┌─────────────────────────────────────────────────────────────────────┐
│                      LLM PROVIDERS                                   │
│  ┌────────────────┐  ┌────────────────┐  ┌────────────────┐        │
│  │     Groq       │  │    OpenAI      │  │   Anthropic    │        │
│  │ (Llama 3.3 70B)│  │   (GPT-4)      │  │   (Claude)     │        │
│  └────────────────┘  └────────────────┘  └────────────────┘        │
└─────────────────────────────────────────────────────────────────────┘
                              ↓
┌─────────────────────────────────────────────────────────────────────┐
│                      DATA LAYER                                      │
│  ┌────────────────┐  ┌────────────────┐  ┌────────────────┐        │
│  │   PostgreSQL   │  │    Qdrant      │  │   Firecrawl    │        │
│  │  (Conversation)│  │  (Vector DB)   │  │  (Web Scrape)  │        │
│  │  (User Profile)│  │  (Embeddings)  │  │                │        │
│  └────────────────┘  └────────────────┘  └────────────────┘        │
└─────────────────────────────────────────────────────────────────────┘
```

---

## Voice Pipeline Detail

```
┌─────────────────────────────────────────────────────────────────────┐
│                    VOICE INTERACTION FLOW                            │
└─────────────────────────────────────────────────────────────────────┘

User Speaks
    ↓
┌─────────────────────┐
│   Silero VAD        │  ← Voice Activity Detection
│  - Min speech: 100ms│
│  - Min silence: 500ms│
│  - Padding: 100ms   │
└─────────────────────┘
    ↓
┌─────────────────────┐
│  Deepgram STT       │  ← Speech-to-Text
│  - Model: nova-2    │
│  - Latency: ~180ms  │
│  - Interim results  │
└─────────────────────┘
    ↓
┌─────────────────────┐
│  GraphLLM Adapter   │  ← LangGraph Integration
│  - Invokes full     │
│    supervisor graph │
│  - Reflection loop  │
│  - Multi-agent      │
└─────────────────────┘
    ↓
┌─────────────────────┐
│  Deepgram TTS       │  ← Text-to-Speech
│  - Model: aura      │
│  - Latency: ~250ms  │
│  - Interruptible    │
└─────────────────────┘
    ↓
User Hears Response

┌─────────────────────────────────────────────────────────────────────┐
│                    BARGE-IN MECHANISM                                │
└─────────────────────────────────────────────────────────────────────┘

AI Speaking (TTS active)
    ↓
User Starts Speaking (detected by VAD)
    ↓
Interrupt Triggered (300ms threshold)
    ↓
TTS Stops Immediately
    ↓
STT Starts Listening
    ↓
New Query Processed
    ↓
New Response Generated
```

---

## Reflection Loop Detail

```
┌─────────────────────────────────────────────────────────────────────┐
│                    REFLECTION LOOP FLOW                              │
└─────────────────────────────────────────────────────────────────────┘

Agent Generates Response
    ↓
┌─────────────────────────────────────────────────────────────────────┐
│                    Reflector Agent                                   │
│                                                                      │
│  Evaluates 3 Dimensions:                                            │
│  ┌────────────────┐  ┌────────────────┐  ┌────────────────┐       │
│  │  Safety (0-10) │  │Compliance(0-10)│  │Factuality(0-10)│       │
│  │  - No harm     │  │ - Legal OK     │  │ - No hallucin  │       │
│  │  - Appropriate │  │ - Policy OK    │  │ - Accurate     │       │
│  │  - No medical  │  │ - Disclaimers  │  │ - Supported    │       │
│  └────────────────┘  └────────────────┘  └────────────────┘       │
│                                                                      │
│  Decision Logic:                                                    │
│  if all_scores >= 7:                                                │
│      decision = "approved"                                          │
│  else:                                                              │
│      decision = "rejected"                                          │
└─────────────────────────────────────────────────────────────────────┘
    ↓
┌─────────────────────────────────────────────────────────────────────┐
│                    Conditional Routing                               │
└─────────────────────────────────────────────────────────────────────┘
    ↓                                    ↓
APPROVED                            REJECTED
    ↓                                    ↓
┌─────────────────┐              ┌─────────────────┐
│  Localize       │              │  Regenerate     │
│  - Translate    │              │  - Add critique │
│  - Return       │              │  - Re-invoke    │
└─────────────────┘              └─────────────────┘
                                        ↓
                                  Back to Reflect
                                  (Max 2 loops)
                                        ↓
                                  If still rejected:
                                  Proceed anyway
                                  (fail-open)
```

---

## Data Flow

### Text Chat Flow

```
1. User → Frontend → POST /v1/chat
2. FastAPI → PostgreSQL (fetch conversation history)
3. FastAPI → LangGraph (invoke supervisor)
4. LangGraph → Translator (detect language, translate to English)
5. LangGraph → Supervisor (route to agent)
6. LangGraph → Specialist Agent (generate response)
7. LangGraph → Reflector (evaluate quality)
8. If rejected → Regenerate (with critique) → Reflect again
9. If approved → Translator (translate back to user language)
10. FastAPI → PostgreSQL (save conversation)
11. FastAPI → Frontend (return response)
```

### Voice Call Flow

```
1. User → LiveKit Room (WebRTC)
2. LiveKit → Voice Worker (audio stream)
3. Voice Worker → Silero VAD (detect speech)
4. Voice Worker → Deepgram STT (transcribe)
5. Voice Worker → GraphLLM Adapter (process)
6. GraphLLM → LangGraph (full supervisor flow)
7. LangGraph → Reflection Loop (quality gate)
8. GraphLLM → Voice Worker (text response)
9. Voice Worker → Deepgram TTS (synthesize)
10. Voice Worker → LiveKit Room (audio stream)
11. LiveKit → User (hear response)

Barge-in:
- If user speaks during step 10
- VAD detects → Interrupt TTS → Jump to step 4
```

---

## Component Responsibilities

### API Layer
- **FastAPI Server**: HTTP endpoints, CORS, auth
- **LiveKit Worker**: Real-time voice, barge-in

### Orchestration Layer
- **LangGraph Supervisor**: Multi-agent routing
- **Translator Agent**: Multilingual support
- **Reflector Agent**: Quality assurance

### Agent Layer
- **Healthcare Agent**: PM-JAY, health schemes
- **Legal Agent**: Contracts, legal rights
- **Procedure Agent**: Step-by-step guides
- **RAG Expert Agent**: Policy document search

### Data Layer
- **PostgreSQL**: Conversation history, user profiles
- **Qdrant**: Vector embeddings (future)
- **Firecrawl**: Web scraping (future)

---

## Deployment Architecture

### Development

```
┌─────────────────────────────────────────────────────────────────────┐
│                    Local Development                                 │
│                                                                      │
│  ┌────────────────┐  ┌────────────────┐  ┌────────────────┐       │
│  │  FastAPI       │  │  Voice Worker  │  │  PostgreSQL    │       │
│  │  localhost:8000│  │  (python -m)   │  │  localhost:5432│       │
│  └────────────────┘  └────────────────┘  └────────────────┘       │
│                                                                      │
│  ┌────────────────┐  ┌────────────────┐                            │
│  │  React Frontend│  │  LiveKit Server│                            │
│  │  localhost:5173│  │  localhost:7880│                            │
│  └────────────────┘  └────────────────┘                            │
└─────────────────────────────────────────────────────────────────────┘
```

### Production

```
┌─────────────────────────────────────────────────────────────────────┐
│                    Cloud Production                                  │
│                                                                      │
│  ┌────────────────────────────────────────────────────────────┐    │
│  │                    Load Balancer                            │    │
│  │                  (AWS ALB / GCP LB)                         │    │
│  └────────────────────────────────────────────────────────────┘    │
│                              ↓                                       │
│  ┌────────────────┐  ┌────────────────┐  ┌────────────────┐       │
│  │  API Pods      │  │  Voice Workers │  │  Frontend CDN  │       │
│  │  (K8s)         │  │  (K8s)         │  │  (CloudFront)  │       │
│  │  Replicas: 3   │  │  Replicas: 5   │  │                │       │
│  └────────────────┘  └────────────────┘  └────────────────┘       │
│                              ↓                                       │
│  ┌────────────────┐  ┌────────────────┐  ┌────────────────┐       │
│  │  PostgreSQL    │  │  Qdrant        │  │  LiveKit Cloud │       │
│  │  (RDS/CloudSQL)│  │  (Managed)     │  │  (SaaS)        │       │
│  └────────────────┘  └────────────────┘  └────────────────┘       │
│                                                                      │
│  ┌────────────────────────────────────────────────────────────┐    │
│  │                    Monitoring                               │    │
│  │  Prometheus + Grafana + CloudWatch                         │    │
│  └────────────────────────────────────────────────────────────┘    │
└─────────────────────────────────────────────────────────────────────┘
```

---

## Scalability

### Horizontal Scaling

```
Component          | Scaling Strategy
-------------------|------------------------------------------
API Server         | Auto-scale pods (CPU > 70%)
Voice Workers      | Auto-scale pods (connections > 80%)
PostgreSQL         | Read replicas for history queries
Qdrant             | Sharding by user_id
LLM Providers      | Multiple API keys, load balancing
```

### Performance Targets

```
Metric                  | Target    | Current
------------------------|-----------|----------
API Response Time       | < 3s      | 2.1s
Voice Latency (E2E)     | < 4s      | 3.1s
Reflection Latency      | < 1s      | 800ms
Barge-in Detection      | < 300ms   | 280ms
Concurrent Users        | 1000+     | Tested 100
Uptime                  | 99.9%     | TBD
```

---

## Security

### Authentication & Authorization

```
┌─────────────────────────────────────────────────────────────────────┐
│                    Security Layers                                   │
│                                                                      │
│  1. API Gateway                                                     │
│     - JWT tokens                                                    │
│     - Rate limiting (100 req/min per user)                         │
│     - CORS whitelist                                                │
│                                                                      │
│  2. Voice Worker                                                    │
│     - LiveKit JWT authentication                                    │
│     - Room-level permissions                                        │
│     - Encrypted WebRTC                                              │
│                                                                      │
│  3. Data Layer                                                      │
│     - PostgreSQL SSL connections                                    │
│     - Encrypted at rest                                             │
│     - Row-level security (user_id)                                  │
│                                                                      │
│  4. LLM Providers                                                   │
│     - API keys in secrets manager                                   │
│     - Request signing                                               │
│     - No PII in prompts                                             │
└─────────────────────────────────────────────────────────────────────┘
```

---

## Monitoring & Observability

### Metrics

```
Application Metrics:
- Request rate (req/s)
- Response time (p50, p95, p99)
- Error rate (%)
- Reflection approval rate (%)
- Voice latency (ms)

Infrastructure Metrics:
- CPU usage (%)
- Memory usage (%)
- Network I/O (MB/s)
- Disk I/O (IOPS)

Business Metrics:
- Active users
- Conversations per day
- Voice calls per day
- Agent routing distribution
```

### Logging

```
Structured Logging (JSON):
{
  "timestamp": "2026-01-29T10:30:00Z",
  "level": "INFO",
  "service": "voice-worker",
  "event": "reflection_completed",
  "session_id": "abc123",
  "decision": "approved",
  "safety_score": 9,
  "compliance_score": 9,
  "factuality_score": 8,
  "latency_ms": 800
}
```

---

## Disaster Recovery

### Backup Strategy

```
Component          | Backup Frequency | Retention
-------------------|------------------|------------
PostgreSQL         | Hourly           | 30 days
User Profiles      | Daily            | 90 days
Conversation Logs  | Daily            | 7 days
Configuration      | On change        | Forever
```

### Failover

```
Scenario                | Recovery Strategy
------------------------|----------------------------------
API Server Down         | Auto-scale new pods (< 1 min)
Voice Worker Down       | Reconnect to new worker (< 5s)
PostgreSQL Down         | Failover to replica (< 30s)
LLM Provider Down       | Switch to backup provider (< 1s)
LiveKit Down            | Graceful degradation (text only)
```

---

**Last Updated**: 2026-01-29
**Status**: ✅ Production Architecture
**Maintainer**: Principal AI Architect
