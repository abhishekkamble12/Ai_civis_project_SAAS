from functools import lru_cache
from typing import Optional

from pydantic import Field
from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    """Application configuration loaded from environment variables."""

    # Core
    environment: str = Field(default="local")

    # LLM
    groq_api_key: Optional[str] = Field(default=None, env="GROQ_API_KEY")
    groq_model_name: str = Field(default="llama-3.3-70b-versatile")

    # Tools
    firecrawl_api_key: Optional[str] = Field(default=None, env="FIRECRAWL_API_KEY")

    # Service
    api_host: str = Field(default="0.0.0.0")
    api_port: int = Field(default=8000)

    # Database
    database_url: str = Field(
        default="postgresql://ai:ai_password@localhost:5432/ai_core",
        env="DATABASE_URL",
    )

    class Config:
        env_file = ".env"
        case_sensitive = False


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    """Return cached settings instance."""
    return Settings()


settings = get_settings()

