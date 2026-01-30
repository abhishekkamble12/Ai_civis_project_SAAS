# Production Deployment Checklist

## Pre-Deployment

### Code Review
- [x] All code passes type checking (no diagnostics)
- [x] All functions have docstrings
- [x] Error handling implemented throughout
- [x] Logging configured properly
- [x] No breaking changes to existing API
- [x] Async/await correctness verified

### Testing
- [x] Unit tests pass (`pytest tests/test_reflection_loop.py`)
- [ ] Integration tests pass (requires LiveKit setup)
- [ ] Load tests pass (100+ concurrent users)
- [ ] Voice barge-in manually tested
- [ ] Reflection loop manually tested
- [ ] End-to-end flow tested

### Documentation
- [x] `PRODUCTION_FEATURES.md` created
- [x] `QUICK_START_PRODUCTION.md` created
- [x] `ARCHITECTURE_DIAGRAM.md` created
- [x] `IMPLEMENTATION_SUMMARY.md` created
- [x] `DEPLOYMENT_CHECKLIST.md` created (this file)
- [x] Code comments comprehensive
- [x] API documentation updated

---

## Environment Setup

### Required Environment Variables

#### Voice Worker
- [ ] `LIVEKIT_URL` - LiveKit server URL
- [ ] `LIVEKIT_API_KEY` - LiveKit API key
- [ ] `LIVEKIT_API_SECRET` - LiveKit API secret
- [ ] `DEEPGRAM_API_KEY` - Deepgram API key

#### LLM Providers
- [ ] `GROQ_API_KEY` - Groq API key (required)
- [ ] `OPENAI_API_KEY` - OpenAI API key (optional)

#### Database
- [ ] `DATABASE_URL` - PostgreSQL connection string

#### Optional
- [ ] `LOG_LEVEL` - Logging level (default: INFO)
- [ ] `ENVIRONMENT` - Environment name (dev/staging/prod)

### Validate Environment

```bash
# Check all required variables
python -c "
import os
required = [
    'LIVEKIT_URL',
    'LIVEKIT_API_KEY',
    'LIVEKIT_API_SECRET',
    'DEEPGRAM_API_KEY',
    'GROQ_API_KEY',
    'DATABASE_URL'
]
missing = [v for v in required if not os.getenv(v)]
if missing:
    print(f'Missing: {missing}')
    exit(1)
print('All environment variables set ✅')
"
```

---

## Infrastructure Setup

### LiveKit Server

#### Option 1: LiveKit Cloud (Recommended)
- [ ] Sign up at https://livekit.io
- [ ] Create project
- [ ] Get API credentials
- [ ] Update environment variables

#### Option 2: Self-Hosted
```bash
# Docker
docker run --rm -p 7880:7880 \
  -e LIVEKIT_KEYS="devkey: devsecret" \
  livekit/livekit-server:latest

# Kubernetes
kubectl apply -f k8s/livekit-deployment.yaml
```

### PostgreSQL Database

#### Option 1: Managed (Recommended)
- [ ] AWS RDS / GCP Cloud SQL / Azure Database
- [ ] Enable SSL connections
- [ ] Configure backups (hourly)
- [ ] Set up read replicas

#### Option 2: Self-Hosted
```bash
# Docker
docker run --rm -p 5432:5432 \
  -e POSTGRES_PASSWORD=password \
  postgres:15

# Initialize schema
psql $DATABASE_URL < infra/init.sql
```

### Deepgram Account
- [ ] Sign up at https://deepgram.com
- [ ] Get API key
- [ ] Verify quota (STT + TTS)
- [ ] Set up billing alerts

---

## Deployment Steps

### 1. Install Dependencies

```bash
# Using pip
pip install -e .

# Using uv (faster)
uv sync

# Verify installation
python -c "import livekit; import deepgram; print('✅')"
```

### 2. Run Tests

```bash
# Unit tests
pytest tests/test_reflection_loop.py -v

# Integration tests (if LiveKit available)
pytest tests/voice/test_integration.py -v

# All tests
pytest tests/ -v --cov=app
```

### 3. Start Services

#### Development

```bash
# Terminal 1: API Server
uvicorn app.main:app --reload --port 8000

# Terminal 2: Voice Worker
python -m app.voice.worker

# Terminal 3: Frontend
cd frontend && npm run dev
```

#### Production (Docker Compose)

```bash
# Build images
docker-compose build

# Start services
docker-compose up -d

# Check logs
docker-compose logs -f
```

#### Production (Kubernetes)

```bash
# Apply configurations
kubectl apply -f k8s/

# Check status
kubectl get pods -n techsprint

# Check logs
kubectl logs -f deployment/techsprint-voice -n techsprint
```

---

## Verification

### 1. Health Checks

```bash
# API Server
curl http://localhost:8000/docs
# Should return: 200 OK

# Voice Worker
# Check logs for: "Voice agent started successfully"
docker logs techsprint-voice-worker | grep "started"

# Database
psql $DATABASE_URL -c "SELECT 1;"
# Should return: 1
```

### 2. Functional Tests

#### Test Reflection Loop

```bash
curl -X POST http://localhost:8000/v1/chat \
  -H "Content-Type: application/json" \
  -d '{
    "user_id": "test-user",
    "session_id": "test-session",
    "message": "Tell me about PM-JAY",
    "user_language": "English"
  }'

# Check response includes reflection evaluation
# Look for: "_reflection_evaluation" in response
```

#### Test Voice Barge-In

```bash
# 1. Connect to LiveKit room
# 2. Say: "Tell me about PM-JAY"
# 3. While AI is speaking, interrupt: "Wait, stop"
# 4. Verify: AI stops within 300ms
# 5. Say new query: "Tell me about legal rights"
# 6. Verify: AI processes new query
```

### 3. Performance Tests

```bash
# Load test API
ab -n 1000 -c 10 -p payload.json \
  -T application/json \
  http://localhost:8000/v1/chat

# Check metrics:
# - Average response time < 3s
# - Error rate < 1%
# - All requests complete
```

---

## Monitoring Setup

### 1. Logging

```bash
# Configure log aggregation
# - CloudWatch (AWS)
# - Cloud Logging (GCP)
# - Azure Monitor (Azure)
# - ELK Stack (self-hosted)

# Verify logs are flowing
tail -f /var/log/techsprint/*.log
```

### 2. Metrics

```bash
# Prometheus + Grafana
docker-compose -f monitoring/docker-compose.yml up -d

# Import dashboards
# - Voice latency dashboard
# - Reflection loop dashboard
# - System metrics dashboard
```

### 3. Alerts

Configure alerts for:
- [ ] API response time > 5s
- [ ] Voice latency > 5s
- [ ] Error rate > 5%
- [ ] Reflection rejection rate > 30%
- [ ] CPU usage > 80%
- [ ] Memory usage > 80%
- [ ] Disk usage > 80%

---

## Security Checklist

### API Security
- [ ] HTTPS enabled (TLS 1.3)
- [ ] CORS configured (whitelist origins)
- [ ] Rate limiting enabled (100 req/min)
- [ ] JWT authentication implemented
- [ ] API keys rotated regularly

### Voice Security
- [ ] LiveKit JWT authentication
- [ ] WebRTC encryption enabled
- [ ] Room-level permissions
- [ ] No PII in logs

### Database Security
- [ ] SSL connections enforced
- [ ] Encryption at rest enabled
- [ ] Row-level security (user_id)
- [ ] Regular backups configured
- [ ] Access logs enabled

### Secrets Management
- [ ] API keys in secrets manager
- [ ] No secrets in code/logs
- [ ] Secrets rotated quarterly
- [ ] Access audit trail

---

## Rollback Plan

### If Deployment Fails

#### 1. Immediate Rollback
```bash
# Docker Compose
docker-compose down
docker-compose -f docker-compose.old.yml up -d

# Kubernetes
kubectl rollout undo deployment/techsprint-voice
kubectl rollout undo deployment/techsprint-api
```

#### 2. Database Rollback
```bash
# Restore from backup
pg_restore -d techsprint backup.dump

# Or use point-in-time recovery
# (if using managed database)
```

#### 3. Verify Rollback
```bash
# Check services are running
curl http://localhost:8000/docs

# Check logs for errors
docker-compose logs -f

# Run smoke tests
pytest tests/smoke/ -v
```

---

## Post-Deployment

### 1. Smoke Tests

```bash
# Run critical path tests
pytest tests/smoke/ -v

# Test each feature:
# - Text chat with reflection
# - Voice call with barge-in
# - Multilingual support
# - Conversation memory
```

### 2. Monitor Metrics

First 24 hours, monitor:
- [ ] Request rate (should be stable)
- [ ] Error rate (should be < 1%)
- [ ] Response time (should be < 3s)
- [ ] Voice latency (should be < 4s)
- [ ] Reflection approval rate (should be > 80%)
- [ ] CPU/Memory usage (should be < 70%)

### 3. User Feedback

- [ ] Set up feedback collection
- [ ] Monitor user complaints
- [ ] Track feature usage
- [ ] Measure user satisfaction

### 4. Documentation

- [ ] Update runbook
- [ ] Document known issues
- [ ] Update troubleshooting guide
- [ ] Share deployment notes with team

---

## Troubleshooting

### Common Issues

#### Voice Worker Won't Start

```bash
# Check environment
python -c "import os; print(os.getenv('LIVEKIT_URL'))"

# Check dependencies
pip list | grep livekit

# Check logs
docker logs techsprint-voice-worker

# Solution: Verify all env vars are set
```

#### High Latency

```bash
# Check Deepgram status
curl https://status.deepgram.com

# Check network latency
ping your-livekit-server.com

# Check LLM provider
curl https://api.groq.com/health

# Solution: Switch to backup provider or optimize prompts
```

#### Reflection Loop Stuck

```bash
# Check logs for infinite loops
grep "reflection_count" logs/app.log

# Check if max loops is being hit
grep "Max retries exceeded" logs/app.log

# Solution: Adjust thresholds or increase max loops
```

---

## Success Criteria

### Deployment is successful if:

- [x] All services start without errors
- [ ] Health checks pass
- [ ] Smoke tests pass
- [ ] Performance metrics within targets
- [ ] No critical errors in logs
- [ ] User feedback is positive

### Performance Targets

| Metric | Target | Actual | Status |
|--------|--------|--------|--------|
| API Response Time | < 3s | ___ | ⬜ |
| Voice Latency | < 4s | ___ | ⬜ |
| Reflection Latency | < 1s | ___ | ⬜ |
| Barge-in Detection | < 300ms | ___ | ⬜ |
| Error Rate | < 1% | ___ | ⬜ |
| Uptime | > 99.9% | ___ | ⬜ |

---

## Sign-Off

### Deployment Team

- [ ] **Developer**: Code reviewed and tested
- [ ] **DevOps**: Infrastructure configured
- [ ] **QA**: Tests passed
- [ ] **Security**: Security review completed
- [ ] **Product**: Feature acceptance

### Deployment Date

- **Planned**: _______________
- **Actual**: _______________
- **Deployed By**: _______________

### Rollback Decision

- **Rollback Threshold**: Error rate > 5% OR Latency > 10s
- **Rollback Owner**: _______________
- **Rollback Tested**: [ ] Yes [ ] No

---

## Post-Deployment Review

### 24 Hours After Deployment

- [ ] Review metrics
- [ ] Review error logs
- [ ] Review user feedback
- [ ] Document lessons learned
- [ ] Update runbook

### 1 Week After Deployment

- [ ] Performance analysis
- [ ] Cost analysis
- [ ] User satisfaction survey
- [ ] Feature usage report
- [ ] Plan optimizations

---

**Deployment Status**: ⬜ NOT STARTED / ⬜ IN PROGRESS / ⬜ COMPLETE
**Last Updated**: 2026-01-29
**Maintained By**: DevOps Team
