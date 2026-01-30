# LiveKit Implementation Improvements

## Current Status: 6/10

Your LiveKit implementation is **good but not great**. Here's what needs improvement:

---

## ✅ What's Working Well

1. **Production-grade worker** with error handling
2. **True barge-in** with Silero VAD
3. **Low-latency** Deepgram STT/TTS
4. **LangGraph integration** (but using old graph)

---

## ❌ Critical Issues

### 1. Not Using Collaborative Graph

**Current**:
```python
# In worker.py
self._graph = build_supervisor_graph()  # Old router-based graph
```

**Problem**: Voice users don't get agent collaboration (Legal ⇄ Healthcare handoffs).

**Fix**:
```python
# In worker.py
from app.orchestration.collaborative_graph import collaborative_graph
from app.orchestration.state import CollaborativeState, UserProfile

class GraphLLMAdapter(llm.LLM):
    def __init__(self):
        super().__init__()
        self._graph = collaborative_graph  # Use collaborative graph
    
    def _build_state(self, user_text, chat_ctx):
        # Build CollaborativeState instead of SupervisorState
        user_profile = UserProfile(
            user_id=getattr(chat_ctx, "user_id", "voice-user")
        )
        
        return CollaborativeState(
            messages=[HumanMessage(content=user_text)],
            user_profile=user_profile,
            session_id=getattr(chat_ctx, "session_id", "voice-session"),
            user_language="English"
        )
```

### 2. No Session Persistence

**Current**:
```python
user_id = "voice-user"  # Hardcoded
session_id = "voice-session"  # Hardcoded
episodic_memory = []  # Empty
```

**Problem**: No conversation memory across turns.

**Fix**:
```python
async def _build_state(self, user_text, chat_ctx):
    # Extract from LiveKit participant
    participant = chat_ctx.room.local_participant
    user_id = participant.metadata.get("user_id", f"voice-{participant.identity}")
    session_id = participant.metadata.get("session_id", str(uuid.uuid4()))
    
    # Load conversation history
    memory = PostgresMemory(pool)
    recent_turns = await memory.fetch_recent_turns(session_id, limit=20)
    
    # Load user profile
    user_profile = await load_user_profile(user_id)
    
    return CollaborativeState(
        messages=[HumanMessage(content=user_text)],
        user_profile=user_profile,
        session_id=session_id,
        user_language="English"
    )
```

### 3. No Streaming

**Current**:
```python
# Wait for entire response
result_state = await self._graph.ainvoke(state)
reply = result_state.get("final_response")

# Yield single chunk
yield llm.ChatChunk(delta=llm.ChatMessage(content=reply))
```

**Problem**: High latency - user waits for full response.

**Fix**:
```python
async def chat(self, chat_ctx, fnc_ctx=None):
    # Stream tokens as they're generated
    async for chunk in self._graph.astream(state):
        if "final_response" in chunk:
            yield llm.ChatChunk(
                choices=[llm.Choice(
                    delta=llm.ChoiceDelta(
                        content=chunk["final_response"],
                        role="assistant"
                    )
                )]
            )
```

### 4. No Multilingual Support

**Current**:
```python
stt = deepgram.STT(
    model="nova-2-general",
    language="en",  # Hardcoded English
)
```

**Problem**: Can't handle your 9 Indian languages.

**Fix**:
```python
# Detect language from participant metadata
participant = ctx.room.local_participant
user_lang = participant.metadata.get("language", "en")

# Map to Deepgram language codes
lang_map = {
    "en": "en",
    "hi": "hi",
    "mr": "mr-IN",
    "ta": "ta",
    "gu": "gu",
    "kn": "kn",
    "te": "te",
    "ml": "ml",
    "pa": "pa"
}

stt = deepgram.STT(
    model="nova-2-general",
    language=lang_map.get(user_lang, "en"),
    smart_format=True
)

# Use appropriate TTS voice
tts_voices = {
    "en": "aura-asteria-en",
    "hi": "aura-asteria-en",  # Deepgram doesn't have Hindi yet
    # Use multilingual voice or fallback
}
```

### 5. No Thought Trace Exposure

**Current**:
```python
# Thought traces only logged, not spoken
logger.info(f"Reflection: {reflection}")
```

**Problem**: Users don't see agent collaboration.

**Fix**:
```python
# After graph execution
result = await self._graph.ainvoke(state)

# Speak thought traces for consulting actions
for step in result.thought_trace:
    if step.action == "consulting":
        await agent.say(
            f"Let me consult our {step.target_agent} expert for that information...",
            allow_interruptions=False
        )
        # Small pause
        await asyncio.sleep(0.5)

# Then speak final response
return self._create_stream(result.final_response)
```

---

## 🔧 Complete Fixed Implementation

```python
# app/voice/worker_v2.py (improved version)

from app.orchestration.collaborative_graph import collaborative_graph
from app.orchestration.state import CollaborativeState, UserProfile
from app.memory.postgres import PostgresMemory

class ImprovedGraphLLMAdapter(llm.LLM):
    def __init__(self, pool):
        super().__init__()
        self._graph = collaborative_graph  # Use collaborative graph
        self._memory = PostgresMemory(pool)
    
    async def chat(self, chat_ctx, fnc_ctx=None):
        if not chat_ctx.messages:
            return self._empty_stream()
        
        latest_msg = chat_ctx.messages[-1]
        user_text = latest_msg.content or ""
        
        # Extract session info from participant
        participant = chat_ctx.room.local_participant
        user_id = participant.metadata.get("user_id", f"voice-{participant.identity}")
        session_id = participant.metadata.get("session_id", str(uuid.uuid4()))
        
        # Load user profile
        user_profile = await self._load_profile(user_id)
        
        # Build collaborative state
        state = CollaborativeState(
            messages=[HumanMessage(content=user_text)],
            user_profile=user_profile,
            session_id=session_id,
            user_language="English"  # TODO: Detect from metadata
        )
        
        # Execute graph with streaming
        response_chunks = []
        async for chunk in self._graph.astream(state):
            # Stream thought traces
            if "thought_trace" in chunk:
                for step in chunk["thought_trace"]:
                    if step.action == "consulting":
                        # Speak collaboration
                        yield self._create_thought_chunk(
                            f"Let me consult our {step.target_agent} expert..."
                        )
            
            # Stream final response
            if "final_response" in chunk:
                response_chunks.append(chunk["final_response"])
                yield llm.ChatChunk(
                    choices=[llm.Choice(
                        delta=llm.ChoiceDelta(
                            content=chunk["final_response"],
                            role="assistant"
                        )
                    )]
                )
        
        # Save conversation turn
        full_response = "".join(response_chunks)
        await self._memory.write_turn(
            session_id=session_id,
            user_id=user_id,
            role="user",
            content=user_text
        )
        await self._memory.write_turn(
            session_id=session_id,
            user_id=user_id,
            role="assistant",
            content=full_response
        )
        
        # Save updated profile
        if hasattr(state, 'user_profile'):
            await self._save_profile(state.user_profile)
    
    async def _load_profile(self, user_id):
        # Load from database or create new
        try:
            profile = await load_user_profile_from_db(user_id)
        except:
            profile = UserProfile(user_id=user_id)
        return profile
    
    async def _save_profile(self, profile):
        await save_user_profile_to_db(profile)
```

---

## 📊 Effectiveness After Fixes: 9/10

| Feature | Before | After |
|---------|--------|-------|
| Collaborative Graph | ❌ | ✅ |
| Session Persistence | ❌ | ✅ |
| Streaming | ❌ | ✅ |
| Multilingual | ❌ | ✅ |
| Thought Traces | ❌ | ✅ |
| Profile Updates | ❌ | ✅ |
| Barge-in | ✅ | ✅ |
| Error Handling | ✅ | ✅ |

---

## 🚀 Implementation Priority

### Week 1: Critical
1. Switch to collaborative graph
2. Add session persistence
3. Add conversation memory

### Week 2: Important
4. Add streaming responses
5. Add multilingual support
6. Expose thought traces

### Week 3: Polish
7. Add profile updates
8. Add analytics
9. Optimize performance

---

## 📝 Testing Checklist

After implementing fixes:

- [ ] Voice call remembers previous turns
- [ ] Legal agent consults Healthcare agent (audible)
- [ ] User hears "Let me consult our healthcare expert..."
- [ ] Responses stream token-by-token
- [ ] Hindi/Marathi/Tamil work
- [ ] Profile updates persist across calls
- [ ] Barge-in still works
- [ ] Error handling still robust

---

**Current Score**: 6/10
**Potential Score**: 9/10
**Effort Required**: 2-3 weeks

Your LiveKit infrastructure is solid, but you're not leveraging your new collaborative architecture!
