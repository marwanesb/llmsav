import logging
from typing import Any
from langchain_ollama import ChatOllama
from app.core.config import get_settings

logger = logging.getLogger(__name__)

class LLMProvider:
    def __init__(self):
        settings = get_settings()

        self.primary_llm = ChatOllama(
            model=settings.ollama_model,
            base_url=settings.ollama_base_url,
            temperature=0.2,
            num_predict=1024, # Ensure it doesn't cut off early
        )

    @staticmethod
    def clean_response(text: Any) -> str:
        """Robustly convert LLM response to clean string."""
        if text is None:
            return ""

        if isinstance(text, list):
            parts = []
            for item in text:
                if isinstance(item, dict) and "text" in item:
                    parts.append(item["text"])
                elif isinstance(item, str):
                    parts.append(item)
                else:
                    parts.append(str(item))
            text = "".join(parts)

        if not isinstance(text, str):
            text = str(text)

        # Remove markdown code blocks if present
        text = text.replace('```json', '').replace('```', '').strip()
        return text

    def get_llm(self) -> ChatOllama:
        return self.primary_llm

    def generate_draft(self, prompt: str) -> str:
        try:
            raw_res = self.primary_llm.invoke(prompt).content
            return self.clean_response(raw_res)
        except Exception as e:
            logger.error(f"Ollama LLM ({get_settings().ollama_model}) failed: {e}")
            raise e

provider = LLMProvider()
def get_llm_provider() -> LLMProvider:
    return provider
