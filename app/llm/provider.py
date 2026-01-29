from typing import Any, Dict, Optional

from langchain_groq import ChatGroq

from app.config import settings


class LLMProvider:
    """Central place to construct and configure LLM clients."""

    def __init__(
        self,
        api_key: Optional[str] = None,
        model_name: Optional[str] = None,
    ) -> None:
        self._api_key = api_key or settings.groq_api_key
        self._model_name = model_name or settings.groq_model_name

    def chat_groq(self, **overrides: Any) -> ChatGroq:
        """Return a configured ChatGroq instance."""
        params: Dict[str, Any] = {
            "model_name": self._model_name,
            "api_key": self._api_key,
        }
        params.update(overrides)
        return ChatGroq(**params)


llm_provider = LLMProvider()

