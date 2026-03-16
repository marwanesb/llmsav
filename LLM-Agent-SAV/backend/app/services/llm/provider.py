import os
from langchain_google_genai import ChatGoogleGenerativeAI
from app.core.config import get_settings

class LLMProvider:
    def __init__(self):
        settings = get_settings()
        # Ensure the API key is set for LangChain
        os.environ["GOOGLE_API_KEY"] = settings.gemini_api_key
        # We explicitly enforce the safety settings to be less restrictive for MVP if needed, 
        # but defaults are usually fine.
        self.llm = ChatGoogleGenerativeAI(
            model=settings.gemini_model,
            temperature=0.2, # Low temperature for more deterministic/factual responses
            max_retries=2
        )

    def get_llm(self) -> ChatGoogleGenerativeAI:
        return self.llm
    
    def generate_draft(self, prompt: str) -> str:
        response = self.llm.invoke(prompt)
        return response.content
        
provider = LLMProvider()
def get_llm_provider() -> LLMProvider:
    return provider
