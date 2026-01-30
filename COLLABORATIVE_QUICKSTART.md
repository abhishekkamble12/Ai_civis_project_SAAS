# Quick Start: Collaborative Multi-Agent System

## Installation

```bash
# Already installed with existing dependencies
# No new packages needed
```

## Usage

### 1. Basic Example

```python
from langchain_core.messages import HumanMessage
from app.orchestration.collaborative_graph import collaborative_graph
from app.orchestration.state import CollaborativeState, UserProfile

# Create initial state
state = CollaborativeState(
    messages=[HumanMessage(content="I was fired for my back pain. Can I sue?")],
    user_profile=UserProfile(user_id="user123"),
    session_id="session123",
    user_language="English"
)

# Run collaborative graph
result = await collaborative_graph.ainvoke(state)

# Access results
print("Final Response:", result.final_response)
print("\nThought Trace:")
for step in result.thought_trace:
    print(f"  {step.to_display()}")

print("\nUser Profile:")
print(f"  Medical: {result.user_profile.get_medical_summary()}")
print(f"  Employment: {result.user_profile.get_employment_summary()}")
print(f"  Legal: {result.user_profile.get_legal_summary()}")
```

### 2. Expected Output

```
Final Response: Based on your back pain, which Healthcare confirms can be 
considered a protected disability under the Rights of Persons with Disabilities 
Act, 2016, you may have grounds for a wrongful termination case. If your 
employer fired you specifically due to your back pain without reasonable 
accommodation, this could constitute discrimination...

Thought Trace:
  💭 Legal → Consulting Healthcare: Need to verify if back pain qualifies as disability
  🔍 Healthcare → Analyzing: Answering consultation from Legal
  ✅ Healthcare → Consultation complete, returning to Legal
  🧠 Legal → Synthesizing: Combining legal analysis with Healthcare insights
  ✅ Legal → Providing final legal guidance

User Profile:
  Medical: - Back Pain [protected disability]
  Employment: Status: fired (reason: back pain)
  Legal: - wrongful_termination [investigating]
```

---

## Test Scenarios

### Scenario 1: Legal → Healthcare Handoff

```python
query = "I was fired for my back pain. Can I sue?"

# Expected flow:
# 1. Legal analyzes query
# 2. Legal detects "back pain" (medical term)
# 3. Legal requests handoff to Healthcare
# 4. Healthcare provides medical context
# 5. Legal synthesizes final answer
```

### Scenario 2: Direct Healthcare Query

```python
query = "What is PM-JAY and am I eligible?"

# Expected flow:
# 1. Healthcare analyzes query
# 2. Healthcare provides information
# 3. No handoff needed
```

### Scenario 3: Profile Updates

```python
# First query
query1 = "My name is Priya and I have diabetes"

# Second query (uses profile)
query2 = "What healthcare schemes are available for me?"

# Expected: Agent references "your diabetes" from profile
```

---

## Integration with Existing API

### Option 1: Replace Old Graph

```python
# In app/main.py
from app.orchestration.collaborative_graph import collaborative_graph

# Replace
# graph_app = build_supervisor_graph()

# With
graph_app = collaborative_graph
```

### Option 2: Add New Endpoint

```python
# In app/main.py
from app.orchestration.collaborative_graph import collaborative_graph
from app.orchestration.state import CollaborativeState, UserProfile

@app.post("/v1/chat/collaborative")
async def chat_collaborative(request: Request):
    body = await request.json()
    
    # Load or create user profile
    user_profile = await load_user_profile(body["user_id"])
    
    # Create collaborative state
    state = CollaborativeState(
        messages=[HumanMessage(content=body["message"])],
        user_profile=user_profile,
        session_id=body["session_id"],
        user_language=body.get("user_language", "English")
    )
    
    # Run collaborative graph
    result = await collaborative_graph.ainvoke(state)
    
    # Save updated profile
    await save_user_profile(result.user_profile)
    
    return {
        "reply": result.final_response,
        "thought_trace": [step.to_display() for step in result.thought_trace],
        "profile_updates": {
            "medical": result.user_profile.get_medical_summary(),
            "employment": result.user_profile.get_employment_summary(),
            "legal": result.user_profile.get_legal_summary()
        }
    }
```

---

## Frontend Integration

### Display Thought Trace

```typescript
// React component
interface ThoughtStep {
  step_number: number;
  agent: string;
  action: string;
  target_agent?: string;
  reason: string;
  timestamp: string;
}

function ThoughtTrace({ steps }: { steps: ThoughtStep[] }) {
  return (
    <div className="thought-trace">
      <h3>Agent Collaboration</h3>
      {steps.map((step, i) => (
        <div key={i} className="thought-step">
          <span className="step-number">{step.step_number}</span>
          <span className="agent">{step.agent}</span>
          {step.action === "consulting" && (
            <span className="handoff">
              → Consulting {step.target_agent}
            </span>
          )}
          <span className="reason">{step.reason}</span>
        </div>
      ))}
    </div>
  );
}
```

### Display User Profile

```typescript
interface UserProfile {
  medical_summary: string;
  employment_summary: string;
  legal_summary: string;
}

function ProfileCard({ profile }: { profile: UserProfile }) {
  return (
    <div className="profile-card">
      <h3>Your Profile</h3>
      <div className="profile-section">
        <h4>Medical</h4>
        <p>{profile.medical_summary}</p>
      </div>
      <div className="profile-section">
        <h4>Employment</h4>
        <p>{profile.employment_summary}</p>
      </div>
      <div className="profile-section">
        <h4>Legal</h4>
        <p>{profile.legal_summary}</p>
      </div>
    </div>
  );
}
```

---

## Testing

### Unit Tests

```python
import pytest
from app.orchestration.state import CollaborativeState, UserProfile
from app.agents.collaborative_legal import CollaborativeLegalAgent

@pytest.mark.asyncio
async def test_legal_healthcare_handoff():
    """Test Legal agent requests Healthcare consultation."""
    agent = CollaborativeLegalAgent()
    
    state = CollaborativeState(
        messages=[],
        user_profile=UserProfile(user_id="test"),
        session_id="test",
        user_language="English"
    )
    
    agent_input = CollaborativeAgentInput(
        query="I was fired for my back pain. Can I sue?",
        session_id="test",
        user_profile=state.user_profile
    )
    
    decision = await agent.run(agent_input, state)
    
    # Should request handoff
    assert decision.decision_type == "handoff"
    assert decision.target_agent == "healthcare"
    assert "back pain" in decision.handoff_query.lower()
```

### Integration Tests

```python
@pytest.mark.asyncio
async def test_full_collaboration_flow():
    """Test complete Legal → Healthcare → Legal flow."""
    from app.orchestration.collaborative_graph import collaborative_graph
    
    state = CollaborativeState(
        messages=[HumanMessage(content="I was fired for my back pain. Can I sue?")],
        user_profile=UserProfile(user_id="test"),
        session_id="test",
        user_language="English"
    )
    
    result = await collaborative_graph.ainvoke(state)
    
    # Should have final response
    assert result.final_response is not None
    
    # Should have thought trace showing collaboration
    assert len(result.thought_trace) > 0
    consulting_steps = [s for s in result.thought_trace if s.action == "consulting"]
    assert len(consulting_steps) > 0
    
    # Should have updated profile
    assert "back_pain" in result.user_profile.medical_conditions
    assert result.user_profile.employment is not None
    assert result.user_profile.employment.status == "fired"
```

---

## Monitoring

### Log Collaboration Patterns

```python
import logging

logger = logging.getLogger(__name__)

# After graph execution
logger.info(
    "Collaboration completed",
    extra={
        "session_id": result.session_id,
        "num_handoffs": len([s for s in result.thought_trace if s.action == "consulting"]),
        "agents_involved": list(set(s.agent for s in result.thought_trace)),
        "profile_updates": len(result.user_profile.medical_conditions) + 
                          len(result.user_profile.legal_issues)
    }
)
```

### Track Metrics

```python
# Metrics to track
metrics = {
    "handoff_rate": len(consulting_steps) / len(total_queries),
    "avg_thought_steps": sum(len(r.thought_trace) for r in results) / len(results),
    "profile_update_rate": len(queries_with_updates) / len(total_queries),
    "collaboration_success": len(successful_handoffs) / len(total_handoffs)
}
```

---

## Troubleshooting

### Issue: No handoffs happening

**Check**:
```python
# Verify agent analysis
decision = await legal_agent.run(agent_input, state)
print(f"Decision type: {decision.decision_type}")
print(f"Target agent: {decision.target_agent}")
```

**Solution**: Adjust analysis prompt to be more sensitive to medical terms.

### Issue: Thought trace empty

**Check**:
```python
# Verify thoughts are being added
state.add_thought(agent="Test", action="analyzing", reason="Test")
print(f"Thought trace length: {len(state.thought_trace)}")
```

**Solution**: Ensure `add_thought()` is called in agent code.

### Issue: Profile not updating

**Check**:
```python
# Verify profile updater
profile = await profile_updater.update_from_conversation(
    profile=user_profile,
    user_query="I have back pain",
    agent_response="Back pain can be a disability"
)
print(f"Medical conditions: {profile.medical_conditions}")
```

**Solution**: Check LLM extraction prompt and JSON parsing.

---

## Performance

### Expected Latency

| Operation | Latency |
|-----------|---------|
| Single agent (no handoff) | ~2s |
| Legal → Healthcare handoff | ~4s |
| Profile update | ~1s |
| Total (with handoff) | ~5s |

### Optimization Tips

1. **Cache frequent handoffs**
   ```python
   # Cache Healthcare responses for common queries
   if query in handoff_cache:
       return handoff_cache[query]
   ```

2. **Parallel profile updates**
   ```python
   # Update profile asynchronously
   asyncio.create_task(profile_updater.update(...))
   ```

3. **Batch entity extraction**
   ```python
   # Extract entities from multiple turns at once
   await profile_updater.batch_update(turns)
   ```

---

## Next Steps

1. **Deploy**: Use collaborative graph in production
2. **Monitor**: Track handoff patterns and profile updates
3. **Extend**: Add more agents (Procedure, RAG Expert)
4. **Optimize**: Cache and parallelize where possible
5. **Iterate**: Improve based on user feedback

---

**Status**: ✅ Ready to Use
**Documentation**: See `COLLABORATIVE_ARCHITECTURE.md`
**Last Updated**: 2026-01-29
