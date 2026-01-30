from functools import lru_cache
from typing import Optional

from pydantic import Field
from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    """Application configuration loaded from environment variables."""

    # Core
    environment: str = Field(default="local")
    debug: bool = Field(default=False, env="DEBUG")

    # LLM
    groq_api_key: Optional[str] = Field(default=None, env="GROQ_API_KEY")
    groq_model_name: str = Field(default="llama-3.3-70b-versatile")
    openai_api_key: Optional[str] = Field(default=None, env="OPENAI_API_KEY")

    # Tools
    firecrawl_api_key: Optional[str] = Field(default=None, env="FIRECRAWL_API_KEY")

    # Service
    api_host: str = Field(default="0.0.0.0")
    api_port: int = Field(default=8000)

    # LiveKit / Voice (optional, used by voice worker)
    livekit_url: Optional[str] = Field(default=None, env="LIVEKIT_URL")
    livekit_api_key: Optional[str] = Field(default=None, env="LIVEKIT_API_KEY")
    livekit_api_secret: Optional[str] = Field(default=None, env="LIVEKIT_API_SECRET")

    # Deepgram (note: DEEPGRAM_API_KEY is used by voice agent; DEEPGRA_API_KEY is accepted for compatibility)
    deepgram_api_key: Optional[str] = Field(default=None, env="DEEPGRAM_API_KEY")
    deepgra_api_key: Optional[str] = Field(default=None, env="DEEPGRA_API_KEY")

    # Database
    database_url: str = Field(
        default="postgresql://ai:ai_password@localhost:5432/ai_core",
        env="DATABASE_URL",
    )
    # RAG / Vector DB
    rag_enabled: bool = Field(default=True, env="RAG_ENABLED")

    # Monitoring & Observability
    opik_api_key: Optional[str] = Field(default=None, env="OPIK_API_KEY")
    langsmith_tracing: Optional[str] = Field(default=None, env="LANGSMITH_TRACING")
    langsmith_endpoint: Optional[str] = Field(default=None, env="LANGSMITH_ENDPOINT")
    langsmith_api_key: Optional[str] = Field(default=None, env="LANGSMITH_API_KEY")
    langsmith_project: Optional[str] = Field(default=None, env="LANGSMITH_PROJECT")

    class Config:
        env_file = ".env"
        case_sensitive = False


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    """Return cached settings instance."""
    return Settings()


settings = get_settings()

