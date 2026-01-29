from __future__ import annotations

import json
from typing import Any, Dict

from langchain_core.messages import HumanMessage
from langchain_core.prompts import ChatPromptTemplate

from app.llm.provider import llm_provider
from app.orchestration.state import SupervisorState


class TranslatorAgent:
    """
    Translator agent implementing the 'English Core, Multilingual Shell' pattern.

    - translate_input: detects language and translates user query into English.
    - localize_output: translates final English answer back to the user's language.
    """

    def __init__(self) -> None:
        # Use a fast, general-purpose model for translation
        self._llm = llm_provider.chat_groq(model_name="llama-3.3-70b-versatile")

        self._input_prompt = ChatPromptTemplate.from_template(
            (
                "You are a translation assistant.\n"
                "You MUST respond with a single JSON object only, no other text.\n"
                "The JSON schema is:\n"
                '{{"detected_language": "<language-name>", "english_query": "<query-in-english>"}}\n\n'
                "IMPORTANT: For detected_language, use the FULL language name:\n"
                "- Hindi (not hi or hi-IN)\n"
                "- Marathi (not mr or mr-IN)\n"
                "- Tamil (not ta or ta-IN)\n"
                "- English (not en or en-US)\n"
                "- Gujarati, Kannada, Telugu, Malayalam, Punjabi, etc.\n\n"
                "If the input is already in English, set detected_language to \"English\" "
                "and copy the text into english_query.\n"
                "If the input is empty or whitespace, set english_query to an empty string.\n\n"
                "User input:\n{user_input}"
            )
        )

        self._output_prompt = ChatPromptTemplate.from_template(
            (
                "You are an expert translation assistant.\n"
                "Translate the following English text into {target_language}.\n\n"
                "CRITICAL INSTRUCTIONS:\n"
                "1. Translate NATURALLY and FLUENTLY in {target_language}\n"
                "2. Maintain the meaning and tone of the original text\n"
                "3. Use proper grammar and natural phrasing\n"
                "4. Return ONLY the translated text, no explanations or notes\n"
                "5. Do NOT include phrases like 'Here is the translation' or 'Translation:'\n"
                "6. If {target_language} is English, return the text as-is\n\n"
                "English text to translate:\n{english_text}\n\n"
                "Translation in {target_language}:"
            )
        )

    async def translate_input(self, state: SupervisorState) -> SupervisorState:
        """
        Detect the user's language and translate the latest message into English.

        - Updates state['user_language'] with the detected language.
        - Overwrites the last HumanMessage content in state['messages'] with the English query.
        """
        messages = state.get("messages") or []
        human_messages = [m for m in messages if isinstance(m, HumanMessage)]
        if not human_messages:
            # No user message; default to English and return state as-is.
            state["user_language"] = "English"
            return state

        last_human = human_messages[-1]
        user_text = last_human.content.strip() if isinstance(last_human.content, str) else ""

        if not user_text:
            state["user_language"] = "English"
            return state

        chain = self._input_prompt | self._llm
        result = await chain.ainvoke({"user_input": user_text})
        raw = getattr(result, "content", str(result))

        detected_language = "English"
        english_query = user_text

        try:
            data: Dict[str, Any] = json.loads(raw)
            detected_language = str(data.get("detected_language") or "English")
            english_query = str(data.get("english_query") or user_text)
        except Exception:
            # Fallback: keep original text, assume English
            detected_language = "English"
            english_query = user_text

        state["user_language"] = detected_language or "English"

        # Overwrite the last HumanMessage in the state with the English query
        # while preserving the overall message list shape.
        for idx in range(len(messages) - 1, -1, -1):
            if isinstance(messages[idx], HumanMessage):
                messages[idx] = HumanMessage(content=english_query)
                break

        state["messages"] = messages
        return state

    async def localize_output(self, state: SupervisorState) -> SupervisorState:
        """
        Translate the final English response back to the user's language.

        - If user_language is English, this is a no-op.
        - Otherwise, state['final_response'] is replaced with the translated text.
        """
        final_text = state.get("final_response") or ""
        user_language = (state.get("user_language") or "English").strip()

        if not final_text or not user_language:
            return state

        # Normalize English variants
        lang_lower = user_language.lower()
        if lang_lower in {"english", "en", "en-us", "en-gb"}:
            return state

        chain = self._output_prompt | self._llm
        result = await chain.ainvoke(
            {"english_text": final_text, "target_language": user_language}
        )
        translated = getattr(result, "content", str(result)) or final_text
        state["final_response"] = translated
        return state


translator_agent = TranslatorAgent()

