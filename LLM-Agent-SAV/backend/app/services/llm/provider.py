import os
import logging
from langchain_google_genai import ChatGoogleGenerativeAI
from app.core.config import get_settings

logger = logging.getLogger(__name__)

class LLMProvider:
    def __init__(self):
        settings = get_settings()
        # Ensure the API key is set for LangChain
        os.environ["GOOGLE_API_KEY"] = settings.gemini_api_key
        
        # Primary Model
        self.primary_llm = ChatGoogleGenerativeAI(
            model=settings.gemini_model,
            temperature=0.2,
            max_retries=2
        )
        
        # Fallback 1 (e.g., gemini-2.0-flash)
        self.fallback_llm = ChatGoogleGenerativeAI(
            model=settings.gemini_fallback_model,
            temperature=0.2,
            max_retries=2
        )

        # Fallback 2 (Reliable lite model)
        self.secondary_fallback_llm = ChatGoogleGenerativeAI(
            model="gemini-2.5-flash-lite",
            temperature=0.2,
            max_retries=1
        )

    def get_llm(self) -> ChatGoogleGenerativeAI:
        return self.primary_llm
    
    def generate_draft(self, prompt: str) -> str:
        # Try Primary (2.5-flash)
        try:
            return self.primary_llm.invoke(prompt).content
        except Exception as e:
            logger.warning(f"Primary LLM ({get_settings().gemini_model}) failed: {e}. Trying Fallback 1.")
            
        # Try Fallback 1 (2.5-flash or 2.5-flash-lite)
        try:
            return self.fallback_llm.invoke(prompt).content
        except Exception as e:
            logger.warning(f"Fallback 1 ({get_settings().gemini_fallback_model}) failed: {e}. Trying Fallback 2.")
            
        # Try Fallback 2 (8b is very stable)
        try:
            return self.secondary_fallback_llm.invoke(prompt).content
        except Exception as e:
            logger.error(f"All LLMs failed: {e}")
            raise e
        
provider = LLMProvider()
def get_llm_provider() -> LLMProvider:
    return provider
