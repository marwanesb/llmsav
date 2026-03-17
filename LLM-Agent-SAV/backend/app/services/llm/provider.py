import os
import logging
from typing import Any
from langchain_google_genai import ChatGoogleGenerativeAI
from app.core.config import get_settings

logger = logging.getLogger(__name__)

class LLMProvider:
    def __init__(self):
        settings = get_settings()
        # Ensure the API key is set for LangChain
        os.environ["GOOGLE_API_KEY"] = settings.gemini_api_key
        
        # Primary Model (1.5-flash is fast and usually free tier friendly)
        self.primary_llm = ChatGoogleGenerativeAI(
            model=settings.gemini_model,
            temperature=0.2,
            max_retries=2,
            timeout=30.0  # 30 seconds timeout
        )
        
        # Fallback (1.5-flash or 1.5-pro if you want better quality)
        self.fallback_llm = ChatGoogleGenerativeAI(
            model=settings.gemini_fallback_model,
            temperature=0.2,
            max_retries=1,
            timeout=30.0
        )

    @staticmethod
    def clean_response(text: Any) -> str:
        """Robustly convert LLM response to clean string."""
        if text is None:
            return ""
        
        # Handle list of parts (common in some Gemini interfaces)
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

    def get_llm(self) -> ChatGoogleGenerativeAI:
        return self.primary_llm
    
    def generate_draft(self, prompt: str) -> str:
        # Try Primary
        try:
            raw_res = self.primary_llm.invoke(prompt).content
            return self.clean_response(raw_res)
        except Exception as e:
            logger.warning(f"Primary LLM ({get_settings().gemini_model}) failed: {e}. Trying Fallback.")
            
        # Try Fallback
        try:
            raw_res = self.fallback_llm.invoke(prompt).content
            return self.clean_response(raw_res)
        except Exception as e:
            logger.error(f"All LLMs failed: {e}")
            raise e
        
provider = LLMProvider()
def get_llm_provider() -> LLMProvider:
    return provider
