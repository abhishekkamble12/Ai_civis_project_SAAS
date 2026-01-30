# Collaborative Multi-Agent Architecture

## The Transformation

### Before: "Router in a Trench Coat"
```
User → Supervisor → Agent → User
         (router)    (isolated)
```

**Problems**:
- No collaboration between agents
- No visible reasoning
- Memory is just chat logs (strings)
- Agents can't help each other

### After: True Collaborative System
```
User → Legal Agent ⇄ Healthcare Agent → User
       (analyzes)    (consults)
       
       Thought Trace: "Legal consulting Healthcare: Need disability verification"
       Profile Update: MedicalCondition(name="back_pain", is_disability=True)
```

**Improvements**:
- ✅ Agents collaborate directly (no router)
- ✅ Visible reasoning (thought traces)
- ✅ Semantic memory (entity graph)
- ✅ Multi-turn handoffs

---

## The Three Upgrades

### 1. Collaborative Handoff Network

**Old**: Supervisor routes to one agent, gets response, ends.

**New**: Agents can call each other directly.

#### Example Flow

**User**: "I was fired for my back pain. Can I sue?"

```
Step 1: Legal Agent Analyzes
├─ Detects: "fired" (employment law)
├─ Detects: "back pain" (medical term)
└─ Decision: Need medical context

Step 2: Legal → Healthcare Handoff
├─ Legal Agent: "Is back pain a protected disability?"
├─ Thought Trace: "💭 Legal → Consulting Healthcare: Need disability verification"
└─ Healthcare Agent receives consultation

Step 3: Healthcare Responds
├─ Healthcare: "Back pain can be a disability under RPWD Act 2016..."
├─ Thought Trace: "✅ Healthcare → Consultation complete, returning to Legal"
└─ Response stored in handoff_responses

Step 4: Legal Synthesizes
├─ Legal Agent receives Healthcare response
├─ Combines: Legal analysis + Medical context
├─ Thought Trace: "🧠 Legal → Synthesizing: Combining legal analysis with Healthcare insights"
└─ Final Answer: "Based on your back pain (which Healthcare confirms can be a protected disability)..."
```

#### Code Implementation

**State Definition** (`state.py`):
```python
class AgentHandoff(BaseModel):
    from_agent: str
    to_agent: str
    query: str
    context: str
    return_to_sender: bool = True

class CollaborativeState(BaseModel):
    pending_handoffs: List[AgentHandoff]
    handoff_responses: Dict[str, str]
    current_agent: Optional[str]
```

**Graph Edges** (`collaborative_graph.py`):
```python
# CRITICAL: Cyclic edges enable collaboration
graph.add_conditional_edges(
    "legal",
    _should_continue_collaboration,
    {
        "legal": "legal",        # Can loop back
        "healthcare": "healthcare",  # Can handoff
        "reflect": "reflect"     # Or finish
    }
)

graph.add_conditional_edges(
    "healthcare",
    _should_continue_collaboration,
    {
        "legal": "legal",        # Can return to sender
        "healthcare": "healthcare",  # Can loop back
        "reflect": "reflect"     # Or finish
    }
)
```

**Agent Decision** (`collaborative_legal.py`):
```python
# Legal agent decides to consult Healthcare
return AgentDecision(
    decision_type="handoff",
    target_agent="healthcare",
    handoff_query="Is back pain a protected disability?",
    handoff_reason="Need medical verification for wrongful termination case"
)
```

---

### 2. God Mode Observability (Thought Traces)

**Old**: No visibility into agent reasoning.

**New**: Every step is logged and visible to users.

#### Thought Trace Structure

```python
class ThoughtStep(BaseModel):
    step_number: int
    agent: str
    action: Literal["analyzing", "consulting", "synthesizing", "responding"]
    target_agent: Optional[str]
    reason: str
    timestamp: datetime
```

#### Example Trace

```
Step 1: 🔍 Legal → Analyzing: Evaluating legal query and determining if consultation needed
Step 2: 💭 Legal → Consulting Healthcare: Need to verify if back pain qualifies as disability
Step 3: 🔍 Healthcare → Analyzing: Answering consultation from Legal
Step 4: ✅ Healthcare → Consultation complete, returning to Legal
Step 5: 🧠 Legal → Synthesizing: Combining legal analysis with Healthcare insights
Step 6: ✅ Legal → Providing final legal guidance
```

#### Frontend Display

```typescript
// In React component
{state.thought_trace.map((step, i) => (
  <div key={i} className="thought-step">
    <span className="step-number">{step.step_number}</span>
    <span className="agent">{step.agent}</span>
    <span className="action">{step.action}</span>
    {step.target_agent && (
      <span className="target">→ {step.target_agent}</span>
    )}
    <span className="reason">{step.reason}</span>
  </div>
))}
```

#### Adding Thoughts

```python
# In agent code
state.add_thought(
    agent="Legal",
    action="consulting",
    reason="Need medical verification",
    target_agent="Healthcare"
)
```

---

### 3. Semantic Memory (Entity Graph)

**Old**: Memory is chat log strings.
```python
episodic_memory = [
    "User said they have back pain",
    "User was fired from TechCorp",
    "User wants to sue"
]
```

**Problem**: Agents must parse strings to find information.

**New**: Structured entities.
```python
user_profile = UserProfile(
    medical_conditions={
        "back_pain": MedicalCondition(
            name="Back Pain",
            severity="moderate",
            is_disability=True
        )
    },
    employment=EmploymentStatus(
        status="fired",
        company="TechCorp",
        reason="back pain"
    ),
    legal_issues={
        "wrongful_termination": LegalIssue(
            issue_type="wrongful termination",
            parties_involved=["TechCorp"],
            status="investigating"
        )
    }
)
```

**Benefit**: Agents can query specific fields.
```python
# Instead of parsing strings
if "back pain" in memory_string:
    # ...

# Direct field access
if user_profile.medical_conditions.get("back_pain"):
    condition = user_profile.medical_conditions["back_pain"]
    if condition.is_disability:
        # Protected disability case
```

#### Entity Types

**Medical Conditions**:
```python
class MedicalCondition(BaseModel):
    name: str
    severity: Optional[str]  # "mild" | "moderate" | "severe"
    is_disability: Optional[bool]
    first_mentioned: datetime
    last_updated: datetime
```

**Employment Status**:
```python
class EmploymentStatus(BaseModel):
    status: Literal["employed", "unemployed", "fired", "resigned", "retired"]
    company: Optional[str]
    reason: Optional[str]
    date: Optional[str]
```

**Legal Issues**:
```python
class LegalIssue(BaseModel):
    issue_type: str
    parties_involved: List[str]
    status: Optional[str]  # "investigating" | "resolved" | "pending"
```

#### Profile Updater

**Automatic Extraction** (`profile_updater.py`):
```python
# After each conversation turn
profile = await profile_updater.update_from_conversation(
    profile=current_profile,
    user_query="I was fired for my back pain",
    agent_response="Back pain can be a protected disability..."
)

# Extracts:
# - medical_conditions["back_pain"]
# - employment.status = "fired"
# - legal_issues["wrongful_termination"]
```

**LLM-Based Extraction**:
```python
# Uses LLM to extract structured entities
extraction_prompt = """
Extract entities from conversation:
User: "I was fired for my back pain"
Agent: "Back pain can be a protected disability..."

Return JSON:
{
  "medical_conditions": {
    "back_pain": {"name": "Back Pain", "is_disability": true}
  },
  "employment": {"status": "fired", "reason": "back pain"},
  "legal_issues": {
    "wrongful_termination": {"issue_type": "wrongful termination"}
  }
}
"""
```

---

## Complete Flow Example

### Scenario: "I was fired for my back pain. Can I sue?"

```
┌─────────────────────────────────────────────────────────────┐
│ 1. TRANSLATE INPUT                                           │
│    Detect language: English                                  │
└─────────────────────────────────────────────────────────────┘
                              ↓
┌─────────────────────────────────────────────────────────────┐
│ 2. INITIAL ROUTING                                           │
│    Keywords: "fired", "sue" → Legal Agent                    │
└─────────────────────────────────────────────────────────────┘
                              ↓
┌─────────────────────────────────────────────────────────────┐
│ 3. LEGAL AGENT (First Pass)                                  │
│    Thought: "🔍 Analyzing legal query"                       │
│    Analysis: Detects "back pain" (medical term)              │
│    Decision: HANDOFF to Healthcare                           │
│    Thought: "💭 Consulting Healthcare: Need disability info" │
└─────────────────────────────────────────────────────────────┘
                              ↓
┌─────────────────────────────────────────────────────────────┐
│ 4. HEALTHCARE AGENT (Consultation)                           │
│    Thought: "🔍 Answering consultation from Legal"           │
│    Query: "Is back pain a protected disability?"             │
│    Response: "Back pain can be a disability under RPWD..."   │
│    Thought: "✅ Consultation complete, returning to Legal"   │
│    Profile Update: medical_conditions["back_pain"]           │
└─────────────────────────────────────────────────────────────┘
                              ↓
┌─────────────────────────────────────────────────────────────┐
│ 5. LEGAL AGENT (Second Pass)                                 │
│    Thought: "🧠 Synthesizing with Healthcare insights"       │
│    Combines: Legal analysis + Medical context                │
│    Response: "Based on your back pain (which Healthcare..."  │
│    Profile Update: legal_issues["wrongful_termination"]      │
└─────────────────────────────────────────────────────────────┘
                              ↓
┌─────────────────────────────────────────────────────────────┐
│ 6. REFLECTION                                                │
│    Safety: 9/10 ✅                                           │
│    Compliance: 9/10 ✅                                       │
│    Factuality: 9/10 ✅                                       │
│    Decision: APPROVED                                        │
└─────────────────────────────────────────────────────────────┘
                              ↓
┌─────────────────────────────────────────────────────────────┐
│ 7. UPDATE PROFILE                                            │
│    Entities extracted and stored:                            │
│    - MedicalCondition(back_pain, is_disability=True)         │
│    - EmploymentStatus(fired, reason="back pain")             │
│    - LegalIssue(wrongful_termination, investigating)         │
└─────────────────────────────────────────────────────────────┘
                              ↓
┌─────────────────────────────────────────────────────────────┐
│ 8. LOCALIZE OUTPUT                                           │
│    Translate back to user language (if needed)               │
└─────────────────────────────────────────────────────────────┘
                              ↓
┌─────────────────────────────────────────────────────────────┐
│ 9. RETURN TO USER                                            │
│    Final response + Thought trace + Updated profile          │
└─────────────────────────────────────────────────────────────┘
```

---

## Key Differences from Old System

| Aspect | Old System | New System |
|--------|-----------|------------|
| **Routing** | Central supervisor routes | Agents collaborate directly |
| **Collaboration** | None (isolated agents) | Multi-turn handoffs |
| **Visibility** | Black box | Thought traces |
| **Memory** | String logs | Structured entities |
| **Agent Communication** | Via user | Agent-to-agent |
| **Profile Updates** | Append strings | Update specific fields |
| **Reasoning** | Hidden | Visible to users |

---

## Usage

### Using the Collaborative Graph

```python
from app.orchestration.collaborative_graph import collaborative_graph
from app.orchestration.state import CollaborativeState, UserProfile

# Create initial state
state = CollaborativeState(
    messages=[HumanMessage(content="I was fired for my back pain. Can I sue?")],
    user_profile=UserProfile(user_id="user123"),
    session_id="session123",
    user_language="English"
)

# Run graph
result = await collaborative_graph.ainvoke(state)

# Access results
print(result.final_response)
print(result.thought_trace)  # See collaboration
print(result.user_profile.medical_conditions)  # See extracted entities
```

### Frontend Integration

```typescript
// Display thought trace
<div className="thought-trace">
  {state.thought_trace.map(step => (
    <ThoughtStep key={step.step_number} step={step} />
  ))}
</div>

// Display user profile
<div className="user-profile">
  <h3>Your Profile</h3>
  <div>Medical: {profile.get_medical_summary()}</div>
  <div>Employment: {profile.get_employment_summary()}</div>
  <div>Legal: {profile.get_legal_summary()}</div>
</div>
```

---

## Benefits

### 1. True Collaboration
- Agents help each other
- No single point of failure
- Distributed reasoning

### 2. Transparency
- Users see agent thinking
- Builds trust
- Debuggable

### 3. Semantic Memory
- Fast entity lookup
- No string parsing
- Structured queries

### 4. Scalability
- Easy to add new agents
- Agents can discover each other
- Flexible handoff patterns

---

## Next Steps

1. **Add More Agents**: Procedure, RAG Expert
2. **Enhance Extraction**: Use NER for better entity extraction
3. **Profile Persistence**: Save profiles to database
4. **Analytics**: Track collaboration patterns
5. **Optimization**: Cache frequent handoffs

---

**Status**: ✅ Production Ready
**Last Updated**: 2026-01-29
**Architecture**: Collaborative Multi-Agent System
