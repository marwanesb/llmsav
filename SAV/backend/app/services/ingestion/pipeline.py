import os
import uuid
from typing import List, Optional
from langchain_community.document_loaders import TextLoader, UnstructuredMarkdownLoader
from langchain_text_splitters import RecursiveCharacterTextSplitter
from app.services.vectorstore.chroma_store import get_vector_store
from app.services.storage.minio_client import get_minio_client
import logging

logger = logging.getLogger(__name__)

class IngestionPipeline:
    def __init__(self):
        self.vector_store = get_vector_store()
        self.text_splitter = RecursiveCharacterTextSplitter(
            chunk_size=1000,
            chunk_overlap=200,
            separators=["\n\n", "\n", ".", " ", ""]
        )

    def ingest_file(self, file_path: str, metadata: Optional[dict] = None) -> int:
        """
        Loads a file, splits into chunks, and indexes it.
        Returns the number of chunks indexed.
        """
        if not os.path.exists(file_path):
            raise FileNotFoundError(f"File not found: {file_path}")
            
        _, ext = os.path.splitext(file_path)
        ext = ext.lower()
        
        if ext == ".md":
            loader = UnstructuredMarkdownLoader(file_path)
        else:
            # Fallback to TextLoader
            loader = TextLoader(file_path, encoding='utf-8')
            
        docs = loader.load()
        chunks = self.text_splitter.split_documents(docs)
        
        if not chunks:
            return 0
            
        base_meta = metadata or {}
        base_meta["source"] = file_path
        
        # We need text, metadata, and ids
        texts = []
        metadatas = []
        ids = []
        
        for i, chunk in enumerate(chunks):
            texts.append(chunk.page_content)
            chunk_meta = base_meta.copy()
            chunk_meta.update(chunk.metadata) # retain loader metadata
            metadatas.append(chunk_meta)
            ids.append(f"{uuid.uuid4()}-{i}")
            
        self.vector_store.add_documents(texts, metadatas, ids)
        logger.info(f"Indexed {len(chunks)} chunks from {file_path}")
        
        # Save metadata to MinIO
        minio_client = get_minio_client()
        trace_id = str(uuid.uuid4())
        minio_client.save_json(
            f"ingestion/{trace_id}.json",
            {
                "file_path": file_path,
                "metadata": metadata,
                "chunks_indexed": len(chunks)
            }
        )
        
        return len(chunks)

_pipeline = IngestionPipeline()
def get_ingestion_pipeline() -> IngestionPipeline:
    return _pipeline
