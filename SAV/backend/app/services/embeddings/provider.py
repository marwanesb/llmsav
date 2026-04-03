from langchain_ollama import OllamaEmbeddings
from app.core.config import get_settings

class EmbeddingsProvider:
    def __init__(self):
        settings = get_settings()
        self.embeddings = OllamaEmbeddings(
            model=settings.ollama_embedding_model,
            base_url=settings.ollama_base_url,
        )

    def get_embeddings(self) -> OllamaEmbeddings:
        return self.embeddings

provider = EmbeddingsProvider()
def get_embeddings_provider() -> EmbeddingsProvider:
    return provider
