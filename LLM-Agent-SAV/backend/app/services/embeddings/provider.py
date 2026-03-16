import os
from langchain_google_genai import GoogleGenerativeAIEmbeddings
from app.core.config import get_settings

class EmbeddingsProvider:
    def __init__(self):
        settings = get_settings()
        os.environ["GOOGLE_API_KEY"] = settings.gemini_api_key
        self.embeddings = GoogleGenerativeAIEmbeddings(
            model=settings.gemini_embedding_model
        )

    def get_embeddings(self) -> GoogleGenerativeAIEmbeddings:
        return self.embeddings

provider = EmbeddingsProvider()
def get_embeddings_provider() -> EmbeddingsProvider:
    return provider
