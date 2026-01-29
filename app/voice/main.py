from __future__ import annotations

import os

from livekit.agents import VoicePipelineAgent, WorkerOptions, JobContext, cli
from livekit.plugins.deepgram import DeepgramSTT, DeepgramTTS

from app.voice.adapter import GraphLLM


async def create_agent(ctx: JobContext) -> VoicePipelineAgent:
    """
    Factory function used by the LiveKit worker to create a VoicePipelineAgent.
    """
    # LLM backed by your LangGraph supervisor graph
    graph_llm = GraphLLM()

    # Deepgram STT configuration (multilingual-friendly nova-2)
    stt = DeepgramSTT(
        api_key=os.environ["DEEPGRAM_API_KEY"],
        model="nova-2-general",
        language="hi",  # or "en" if using Deepgram's language detection
    )

    # Deepgram TTS configuration (low-latency Aura voice)
    tts = DeepgramTTS(
        api_key=os.environ["DEEPGRAM_API_KEY"],
        voice="aura-asteria-en",
    )

    agent = VoicePipelineAgent(
        ctx=ctx,
        llm=graph_llm,
        stt=stt,
        tts=tts,
    )

    @agent.on_connect
    async def _on_connect(room, participant) -> None:
        """
        Greet the user as soon as they connect to the LiveKit room.
        """
        await agent.say(
            "Namaste. I am your Techsprint assistant. Ask me anything.",
            participant=participant,
        )

    return agent


if __name__ == "__main__":
    # LiveKit worker entrypoint
    cli.run_app(
        create_agent,
        WorkerOptions(
            url=os.environ["LIVEKIT_URL"],
            api_key=os.environ["LIVEKIT_API_KEY"],
            api_secret=os.environ["LIVEKIT_API_SECRET"],
        ),
    )

