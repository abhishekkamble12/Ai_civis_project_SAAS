# 🎤 ChatGPT-Level Voice Mode Setup Guide

This guide will help you set up a **ChatGPT Voice Mode-like experience** for your AI assistant using LiveKit and Deepgram.

## 🌟 What You'll Get

Your voice agent will have:

✅ **Ultra-low latency** - Responses stream token-by-token (like ChatGPT Voice)  
✅ **Natural interruptions** - True barge-in (interrupt AI mid-sentence)  
✅ **Visible reasoning** - Hear agent collaboration ("Let me consult our healthcare expert...")  
✅ **Session memory** - Remembers previous conversations  
✅ **Multilingual** - Supports 9 Indian languages + English  
✅ **Production-ready** - Error handling, reconnection, monitoring  

## 📋 Prerequisites

### 1. LiveKit Account (Free Tier Available)

1. Go to [LiveKit Cloud](https://cloud.livekit.io/)
2. Sign up for a free account
3. Create a new project
4. Note down:
   - **LiveKit URL** (e.g., `wss://your-project.livekit.cloud`)
   - **API Key** (e.g., `APIxxxxx`)
   - **API Secret** (e.g., `xxxxx`)

### 2. Deepgram Account (Free $200 Credit)

1. Go to [Deepgram](https://deepgram.com/)
2. Sign up for a free account
3. Create an API key
4. Note down:
   - **Deepgram API Key** (e.g., `xxxxx`)

### 3. Python Dependencies

```bash
# Install LiveKit and Deepgram plugins
uv add livekit livekit-agents livekit-plugins-deepgram livekit-plugins-silero
```

### 4. Frontend Dependencies

```bash
cd frontend
npm install livekit-client
```

## 🚀 Quick Start (5 Minutes)

### Step 1: Configure Environment Variables

Add to your `.env` file:

```env
# Existing variables
GROQ_API_KEY=your_groq_api_key
DATABASE_URL=postgresql://ai:ai_password@localhost:5432/ai_core

# NEW: LiveKit Configuration
LIVEKIT_URL=wss://your-project.livekit.cloud
LIVEKIT_API_KEY=APIxxxxx
LIVEKIT_API_SECRET=xxxxx

# NEW: Deepgram Configuration
DEEPGRAM_API_KEY=xxxxx
```

### Step 2: Start Backend Services

```bash
# Start PostgreSQL (if using Docker)
cd infra
docker compose up -d postgres

# Start FastAPI backend
cd ..
uv run uvicorn app.main:app --host 0.0.0.0 --port 8000 --reload
```

### Step 3: Start Voice Worker

In a **new terminal**:

```bash
# Start the advanced voice worker
uv run python -m app.voice.advanced_worker
```

You should see:
```
🚀 Starting ChatGPT-Level Voice Worker...
🌐 LiveKit URL: wss://your-project.livekit.cloud
✅ Worker started successfully
```

### Step 4: Start Frontend

In a **new terminal**:

```bash
cd frontend
npm run dev
```

### Step 5: Test Voice Mode

1. Open `http://localhost:5173` in your browser
2. Click the **"Start Voice Call"** button
3. Allow microphone access
4. Start speaking!

## 🎯 Usage Examples

### Example 1: Healthcare Query

**You:** "What is PM-JAY?"

**AI:** "Let me consult our healthcare expert. PM-JAY is the Pradhan Mantri Jan Arogya Yojana, India's largest health insurance scheme..."

### Example 2: Legal Question

**You:** "What are my rights under consumer protection?"

**AI:** "Let me consult our legal expert. Under the Consumer Protection Act 2019, you have the right to..."

### Example 3: Multilingual (Hindi)

**You (in Hindi):** "मुझे स्वास्थ्य योजना के बारे में बताएं"

**AI (in Hindi):** "मुझे हमारे स्वास्थ्य विशेषज्ञ से परामर्श करने दें। PM-JAY योजना..."

## 🔧 Advanced Configuration

### Customize Voice Settings

Edit `app/voice/advanced_worker.py`:

```python
# Change greeting message
LANGUAGE_MAP = {
    "en": {
        "greeting": "Your custom greeting here!",
        "tts_voice": "aura-asteria-en",  # Change voice
    },
}

# Adjust barge-in sensitivity
agent = VoicePipelineAgent(
    allow_interruptions=True,
    interrupt_speech_duration=0.3,  # Lower = more sensitive (0.1-0.5)
    interrupt_min_words=0,
)

# Adjust VAD (Voice Activity Detection)
vad = silero.VAD.load(
    min_speech_duration=0.1,  # Minimum speech to detect (0.05-0.2)
    min_silence_duration=0.5,  # Silence before ending (0.3-1.0)
)
```

### Add More Languages

```python
LANGUAGE_MAP["es"] = {
    "code": "es",
    "name": "Spanish",
    "greeting": "¡Hola! Soy tu asistente de IA...",
    "tts_voice": "aura-asteria-en",  # Deepgram doesn't have Spanish yet
}
```

### Customize Thought Traces

```python
THOUGHT_MESSAGES = {
    "en": {
        "consulting_healthcare": "Checking with our medical expert...",
        "consulting_legal": "Consulting our legal team...",
        "analyzing": "Analyzing your question...",
    },
}
```

## 🎨 Frontend Integration

### Option 1: Use LiveKit Component

```tsx
import { LiveKitVoice } from './components/Voice/LiveKitVoice';

function App() {
    return (
        <LiveKitVoice
            language="en"
            userId="user-123"
            sessionId="session-456"
            onTranscript={(text, isFinal) => console.log('User said:', text)}
            onResponse={(text) => console.log('AI said:', text)}
        />
    );
}
```

### Option 2: Custom Integration

```tsx
import { Room } from 'livekit-client';

async function startVoiceCall() {
    // Get token from backend
    const response = await fetch('http://localhost:8000/v1/voice/token', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
            user_id: 'user-123',
            session_id: 'session-456',
            language: 'en',
        }),
    });
    
    const { token, url } = await response.json();
    
    // Connect to LiveKit
    const room = new Room();
    await room.connect(url, token);
    
    // Enable microphone
    await room.localParticipant.setMicrophoneEnabled(true);
}
```

## 📊 Monitoring & Debugging

### Check Voice Worker Status

```bash
# View worker logs
uv run python -m app.voice.advanced_worker

# Look for these indicators:
# ✅ Connected to LiveKit room
# 👤 Participant joined
# 💬 Processing: [user message]
# 💭 Thought: Let me consult...
# ✅ Response generated
```

### Check Backend Status

```bash
curl http://localhost:8000/v1/voice/status
```

Expected response:
```json
{
    "available": true,
    "url": "wss://your-project.livekit.cloud",
    "message": "Voice features available"
}
```

### Common Issues

#### Issue: "Voice features not available"

**Solution:** Install LiveKit SDK:
```bash
uv add livekit livekit-agents livekit-plugins-deepgram
```

#### Issue: "Failed to connect to LiveKit"

**Solution:** Check environment variables:
```bash
echo $LIVEKIT_URL
echo $LIVEKIT_API_KEY
echo $LIVEKIT_API_SECRET
```

#### Issue: "No audio output"

**Solution:** Check browser permissions:
1. Click the lock icon in address bar
2. Allow microphone access
3. Refresh page

#### Issue: "High latency"

**Solution:** Optimize settings:
```python
# Use faster STT model
stt = deepgram.STT(
    model="nova-2-general",  # Fastest model
    interim_results=True,    # Show partial results
)

# Use low-latency TTS
tts = deepgram.TTS(
    model="aura-asteria-en",  # Lowest latency
    sample_rate=24000,        # High quality
)
```

## 🚀 Production Deployment

### 1. Deploy Voice Worker

**Option A: Docker**

```dockerfile
# Dockerfile.voice
FROM python:3.12-slim

WORKDIR /app
COPY . .

RUN pip install uv
RUN uv sync

CMD ["uv", "run", "python", "-m", "app.voice.advanced_worker"]
```

```bash
docker build -f Dockerfile.voice -t voice-worker .
docker run -d --env-file .env voice-worker
```

**Option B: Systemd Service**

```ini
# /etc/systemd/system/voice-worker.service
[Unit]
Description=Voice Worker
After=network.target

[Service]
Type=simple
User=www-data
WorkingDirectory=/opt/app
Environment="PATH=/opt/app/.venv/bin"
EnvironmentFile=/opt/app/.env
ExecStart=/opt/app/.venv/bin/python -m app.voice.advanced_worker
Restart=always

[Install]
WantedBy=multi-user.target
```

```bash
sudo systemctl enable voice-worker
sudo systemctl start voice-worker
```

### 2. Scale Voice Workers

LiveKit automatically load-balances across multiple workers:

```bash
# Start multiple workers
docker compose up --scale voice-worker=3
```

### 3. Monitor Production

```bash
# View worker metrics
curl https://your-livekit-instance.livekit.cloud/metrics

# View active rooms
curl https://your-livekit-instance.livekit.cloud/rooms
```

## 📈 Performance Optimization

### Reduce Latency

1. **Use Deepgram's fastest models:**
   ```python
   stt = deepgram.STT(model="nova-2-general")  # Fastest
   tts = deepgram.TTS(model="aura-asteria-en")  # Lowest latency
   ```

2. **Enable interim results:**
   ```python
   stt = deepgram.STT(interim_results=True)  # Show partial transcripts
   ```

3. **Optimize VAD settings:**
   ```python
   vad = silero.VAD.load(
       min_speech_duration=0.05,  # Detect speech faster
       min_silence_duration=0.3,  # End speech sooner
   )
   ```

4. **Stream responses token-by-token:**
   ```python
   # Already implemented in advanced_worker.py
   async for chunk in self._graph.astream(state):
       stream._event_ch.send_nowait(chunk)
   ```

### Reduce Costs

1. **Use Deepgram's free tier:** $200 credit (enough for ~1000 hours)
2. **Use LiveKit's free tier:** 10,000 minutes/month
3. **Cache user profiles:** Reduce database queries
4. **Batch conversation saves:** Save every N messages instead of every message

## 🎯 Next Steps

### Week 1: Core Features
- [x] Set up LiveKit and Deepgram
- [x] Implement streaming responses
- [x] Add barge-in support
- [x] Add session persistence

### Week 2: Enhanced Experience
- [ ] Add voice activity visualization
- [ ] Add conversation history UI
- [ ] Add language auto-detection
- [ ] Add voice cloning (custom voices)

### Week 3: Production Polish
- [ ] Add analytics and monitoring
- [ ] Add A/B testing for voice settings
- [ ] Add user feedback collection
- [ ] Add performance optimization

## 🆘 Support

### Documentation
- [LiveKit Docs](https://docs.livekit.io/)
- [Deepgram Docs](https://developers.deepgram.com/)
- [LangGraph Docs](https://langchain-ai.github.io/langgraph/)

### Community
- [LiveKit Discord](https://discord.gg/livekit)
- [Deepgram Discord](https://discord.gg/deepgram)
- [LangChain Discord](https://discord.gg/langchain)

### Issues
If you encounter issues:
1. Check logs: `uv run python -m app.voice.advanced_worker`
2. Check status: `curl http://localhost:8000/v1/voice/status`
3. Check environment: `echo $LIVEKIT_URL`

---

## 🎉 You're Ready!

Your voice agent is now **ChatGPT-level**:
- ✅ Ultra-low latency streaming
- ✅ Natural interruptions
- ✅ Visible reasoning
- ✅ Session memory
- ✅ Multilingual support
- ✅ Production-ready

**Start a voice call and experience the magic!** 🚀
