import os
from typing import List, Dict, Any
from langchain_community.vectorstores import Chroma
from app.core.config import get_settings
from app.services.embeddings.provider import get_embeddings_provider
from app.schemas.domain import RetrievalResult

class VectorStore:
    def __init__(self):
        self.settings = get_settings()
        self.embedding_provider = get_embeddings_provider().get_embeddings()
        
        # Ensure dir exists
        os.makedirs(self.settings.vector_db_path, exist_ok=True)
        
        self.vectorstore = Chroma(
            embedding_function=self.embedding_provider,
            persist_directory=self.settings.vector_db_path,
            collection_name="sav_knowledge_base"
        )
        
    def add_documents(self, texts: List[str], metadatas: List[Dict[str, Any]], ids: List[str]):
        """Add documents to the vector store"""
        self.vectorstore.add_texts(texts=texts, metadatas=metadatas, ids=ids)
        
    def search(self, query: str, top_k: int = None) -> List[RetrievalResult]:
        """Search the vector store using similarity search with score"""
        k = top_k or self.settings.top_k_retrieval
        # similarity_search_with_score returns (Document, score)
        # For Chroma, lower score is better (distance), but we typically 
        # want to normalize it or treat it as a distance metric. 
        # Using similarity_search_with_relevance_scores returns 0-1 scores.
        results = self.vectorstore.similarity_search_with_relevance_scores(query, k=k)
        
        retrieval_results = []
        for doc, score in results:
            retrieval_results.append(
                RetrievalResult(
                    source_id=doc.metadata.get("source_id", "unknown"),
                    content=doc.page_content,
                    score=float(score),
                    metadata=doc.metadata
                )
            )
        return retrieval_results

_store = None
def get_vector_store() -> VectorStore:
    global _store
    if _store is None:
        _store = VectorStore()
    return _store
