# Memory Fix - Quick Reference

## What Was Fixed

### The Bug
- ❌ Agents forgot everything between messages
- ❌ User says "my name is Abhishek" → later asks "what's my name?" → agent has no idea
- ❌ Repetitive responses with no context building

### The Fix
- ✅ Load last 30 messages before processing
- ✅ Pass full conversation history to graph
- ✅ Extract and save user details (name, age, location)
- ✅ Frontend loads history on mount
- ✅ Multilingual context preserved

---

## Files Changed

### Backend
1. **app/main.py** - Load history before graph execution
2. **app/memory/postgres.py** - New methods for history and detail extraction

### Frontend
3. **frontend/src/lib/api.ts** - Add getChatHistory function
4. **frontend/src/pages/Chat.tsx** - Load history on mount

---

## Key Code Changes

### Backend: Load History (app/main.py)

```python
# BEFORE
initial_state: SupervisorState = {
    "messages": [HumanMessage(content=message)],  # Only current message
}

# AFTER
# 1. Load history
history = await memory.get_chat_history(session_id, limit=30)

# 2. Convert to LangChain messages
conversation_messages = []
for hist_msg in history:
    if hist_msg["role"] == "user":
        conversation_messages.append(HumanMessage(content=hist_msg["content"]))
    elif hist_msg["role"] == "assistant":
        conversation_messages.append(AIMessage(content=hist_msg["content"], name=hist_msg["agent_name"]))

# 3. Append current message
conversation_messages.append(HumanMessage(content=message))

# 4. Pass full history
initial_state: SupervisorState = {
    "messages": conversation_messages,  # Full conversation
}
```

### Memory: New Methods (app/memory/postgres.py)

```python
# Get conversation history
async def get_chat_history(session_id: str, limit: int = 30) -> List[Dict[str, Any]]:
    """Returns messages in chronological order"""
    
# Save message
async def save_chat_message(session_id, user_id, role, content, agent_name=None):
    """Saves to chat_history table"""

# Extract user details
async def extract_and_save_user_details(user_id, user_message, agent_response):
    """Extracts name, age, location and saves to user_profiles"""
```

### Frontend: Load History (Chat.tsx)

```typescript
useEffect(() => {
    const loadHistory = async () => {
        if (!activeSessionId) return;
        if (historyLoadedRef.current.has(activeSessionId)) return;
        
        const historyResponse = await getChatHistory(activeSessionId);
        const loadedMessages = historyResponse.messages.map((msg, idx) => ({
            id: `history-${idx}-${Date.now()}`,
            role: msg.role,
            content: msg.content,
            agent: msg.agent_name || undefined,
            timestamp: new Date(msg.created_at).getTime(),
        }));
        
        setMessages(activeSessionId, loadedMessages);
        historyLoadedRef.current.add(activeSessionId);
    };
    
    loadHistory();
}, [activeSessionId]);
```

---

## Testing

### Test Name Recall

```bash
# Terminal 1: Start backend
python -m uvicorn app.main:app --reload

# Terminal 2: Test conversation
curl -X POST http://localhost:8000/v1/chat \
  -H "Content-Type: application/json" \
  -d '{
    "user_id": "test-user",
    "session_id": "test-session",
    "message": "My name is Abhishek"
  }'

# Wait a moment, then ask for name
curl -X POST http://localhost:8000/v1/chat \
  -H "Content-Type: application/json" \
  -d '{
    "user_id": "test-user",
    "session_id": "test-session",
    "message": "What is my name?"
  }'

# Should respond with "Your name is Abhishek"
```

### Test History Endpoint

```bash
curl http://localhost:8000/v1/history/test-session

# Should return:
# {
#   "session_id": "test-session",
#   "messages": [
#     {"role": "user", "content": "My name is Abhishek", ...},
#     {"role": "assistant", "content": "Nice to meet you...", ...},
#     {"role": "user", "content": "What is my name?", ...},
#     {"role": "assistant", "content": "Your name is Abhishek", ...}
#   ]
# }
```

### Test User Profile

```sql
-- Check if name was extracted
SELECT static_context FROM user_profiles WHERE user_id = 'test-user';

-- Should show:
-- {"name": "Abhishek", "role": "guest", "technical_level": "beginner"}
```

---

## Deployment

### 1. Database Migration

```sql
-- Ensure indexes exist
CREATE INDEX IF NOT EXISTS idx_session_created 
ON chat_history (session_id, created_at);

-- Ensure user_profiles has required columns
ALTER TABLE user_profiles 
ADD COLUMN IF NOT EXISTS static_context JSONB DEFAULT '{}',
ADD COLUMN IF NOT EXISTS episodic_memory JSONB DEFAULT '[]';
```

### 2. Backend Deployment

```bash
git pull
pip install -r requirements.txt  # If dependencies changed
systemctl restart techsprint-api
```

### 3. Frontend Deployment

```bash
cd frontend
npm install  # If dependencies changed
npm run build
# Deploy dist/ to hosting
```

### 4. Verify

```bash
# Check backend health
curl http://localhost:8000/health

# Check history endpoint
curl http://localhost:8000/v1/history/test-session

# Test full conversation flow
# (Use curl commands from Testing section above)
```

---

## Troubleshooting

### History Not Loading

**Symptom**: Agent still forgets context

**Check**:
```python
# Add logging in main.py
logger.info(f"Loaded {len(history)} messages for session {session_id}")
logger.info(f"Conversation messages: {len(conversation_messages)}")
```

**Common Causes**:
- Database connection issue
- session_id mismatch
- chat_history table empty

### Name Not Extracted

**Symptom**: User profile doesn't have name

**Check**:
```python
# Add logging in postgres.py
logger.info(f"Extracted name: {static_context.get('name')}")
```

**Common Causes**:
- Regex pattern doesn't match input
- extract_and_save_user_details not called
- Database update failed

### Frontend Not Loading History

**Symptom**: Messages don't appear on page reload

**Check**:
```typescript
// Add logging in Chat.tsx
console.log(`Loaded ${loadedMessages.length} messages from history`);
```

**Common Causes**:
- API endpoint not reachable
- session_id not persisted
- localStorage cache interfering

---

## Performance

### Expected Metrics
- **History Load**: <100ms for 30 messages
- **Name Extraction**: ~50ms regex processing
- **Total Overhead**: ~150ms per request

### Optimization Tips
1. Add Redis cache for hot sessions
2. Increase limit to 50 for longer context
3. Add message summarization for very long conversations
4. Use connection pooling (already implemented)

---

## Summary

**Before**: Agents had amnesia - forgot everything between messages

**After**: Agents remember:
- ✅ Full conversation history (30 messages)
- ✅ User's name, age, location
- ✅ Previous topics discussed
- ✅ Context across languages

**Result**: Natural, progressive conversations with proper context building!

---

## Example Conversation

```
User: "My name is Abhishek and I'm from Mumbai"
Agent: "Nice to meet you, Abhishek! How can I help you today?"

User: "I need help with PM-JAY"
Agent: "I can help you with PM-JAY. What would you like to know?"

User: "mere naam kya hai?" (what is my name?)
Agent: "आपका नाम अभिषेक है" (Your name is Abhishek)

User: "and where am I from?"
Agent: "You're from Mumbai"
```

✅ **Context preserved across all messages!**
