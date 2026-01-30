# LangSmith Setup for Voice Context Hardening

This guide explains how to set up LangSmith for comprehensive evaluation and tracing of the voice context hardening system.

## Prerequisites

1. **LangSmith Account**: Sign up at [https://smith.langchain.com/](https://smith.langchain.com/)
2. **API Key**: Get your API key from the LangSmith dashboard
3. **Python Environment**: Ensure you have the required dependencies installed

## Environment Configuration

Add the following environment variables to your `.env` file:

```bash
# LangSmith Configuration
LANGSMITH_API_KEY=lsv2_pt_your_api_key_here
LANGSMITH_ENDPOINT=https://api.smith.langchain.com
LANGSMITH_PROJECT=voice-context-hardening
LANGSMITH_TRACING=true
```

### Getting Your API Key

1. Go to [https://smith.langchain.com/](https://smith.langchain.com/)
2. Sign in or create an account
3. Navigate to Settings → API Keys
4. Create a new API key
5. Copy the key (it starts with `lsv2_pt_`)

## Installation

Install the required LangSmith dependencies:

```bash
pip install langsmith
# or
uv add langsmith
```

## Testing the Integration

Run the integration test to verify everything is working:

```bash
python scripts/test_langsmith_integration.py
```

You should see output like:
```
🧪 Testing LangSmith Integration for Voice Context Hardening
============================================================
1. Initializing LangSmith voice tracer...
✅ LangSmith voice tracer initialized successfully

2. Testing ASR event tracing...
✅ ASR event traced successfully

...

🎉 All LangSmith integration tests passed!
```

## Running Comprehensive Evaluation

Run the full evaluation suite:

```bash
python scripts/evaluate_voice_system.py
```

This will:
- Create evaluation datasets for ASR confidence and conversation flow
- Run comprehensive evaluations
- Generate performance benchmarks
- Create analytics reports

## What Gets Traced

The voice context hardening system traces the following events to LangSmith:

### ASR Recognition Events
- Text transcription results
- Confidence scores and levels
- Processing decisions (process/wait/clarify)
- Language detection
- Processing latency

### Confidence Decisions
- Confidence thresholds and reasoning
- Decision outcomes
- Context about the decision process

### Voice Conversations
- Complete conversation turns
- Agent handoffs
- Context transfers
- Conversation metrics

### Agent Handoffs
- Source and target agents
- Context transferred
- Handoff reasons
- Success/failure status

### Barge-in Events
- Interruption points
- Interrupted content
- Recovery success
- User interaction patterns

### Performance Metrics
- Processing latencies
- Memory usage
- Throughput measurements
- Error rates

## Viewing Results

### LangSmith Dashboard

1. Go to [https://smith.langchain.com/](https://smith.langchain.com/)
2. Navigate to your project (e.g., "voice-context-hardening")
3. View traces, evaluations, and analytics

### Key Metrics to Monitor

- **ASR Confidence Accuracy**: How well confidence thresholds work
- **Processing Latency**: Voice-to-response time
- **Success Rate**: Percentage of successful interactions
- **Context Preservation**: Agent handoff success rate
- **User Satisfaction**: Based on conversation flow metrics

## Evaluation Datasets

The system creates several evaluation datasets:

### ASR Confidence Evaluation
- High confidence examples (>0.7)
- Medium confidence examples (0.5-0.7)
- Low confidence examples (<0.5)
- Tests processing decisions for each level

### Voice Conversation Evaluation
- Successful conversation flows
- Challenging scenarios (low confidence, interruptions)
- Multi-agent handoff scenarios
- Error recovery situations

## Custom Evaluations

You can create custom evaluations by:

1. Adding examples to the evaluation datasets
2. Creating custom evaluator functions
3. Running targeted evaluations for specific scenarios

Example:
```python
from app.voice.langsmith_integration import initialize_voice_tracer

tracer = initialize_voice_tracer()

# Create custom evaluation dataset
examples = [
    {
        "inputs": {"text": "Custom test case"},
        "outputs": {"expected_confidence": 0.8},
        "metadata": {"category": "custom"}
    }
]

await tracer.create_evaluation_dataset(
    dataset_name="custom-evaluation",
    examples=examples,
    description="Custom evaluation for specific scenarios"
)
```

## Troubleshooting

### Authentication Issues
- Verify your API key is correct and starts with `lsv2_pt_`
- Check that `LANGSMITH_API_KEY` is set in your environment
- Ensure you have access to the LangSmith project

### Tracing Not Working
- Check that `LANGSMITH_TRACING=true` is set
- Verify network connectivity to `https://api.smith.langchain.com`
- Look for error messages in the logs

### Performance Issues
- Traces are batched and sent asynchronously
- Large trace volumes may have delays
- Consider adjusting batch size and flush intervals

## Best Practices

1. **Use Descriptive Project Names**: Make it easy to find your traces
2. **Add Meaningful Metadata**: Include context that helps with analysis
3. **Regular Evaluation**: Run evaluations after system changes
4. **Monitor Key Metrics**: Set up alerts for important metrics
5. **Clean Up Old Data**: Archive or delete old evaluation runs

## Integration with CI/CD

Add evaluation to your CI/CD pipeline:

```yaml
# Example GitHub Actions step
- name: Run Voice System Evaluation
  run: |
    export LANGSMITH_API_KEY=${{ secrets.LANGSMITH_API_KEY }}
    python scripts/evaluate_voice_system.py
```

This ensures voice system quality is maintained across deployments.

## Support

For issues with LangSmith integration:
1. Check the [LangSmith documentation](https://docs.smith.langchain.com/)
2. Review the logs for specific error messages
3. Test with the integration test script first
4. Contact LangSmith support if needed