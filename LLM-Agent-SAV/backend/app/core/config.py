from functools import lru_cache
from pydantic_settings import BaseSettings, SettingsConfigDict

class Settings(BaseSettings):
    gemini_api_key: str
    gemini_model: str = "gemini-flash-latest"
    gemini_fallback_model: str = "gemini-flash-latest"
    gemini_embedding_model: str = "models/gemini-embedding-001"
    
    vector_db_path: str = "./data/vectorstore"
    
    app_env: str = "development"
    log_level: str = "INFO"
    api_prefix: str = "/api/v1"
    
    # Matching thresholds for Agent 5
    strong_match_threshold: float = 0.72
    weak_match_threshold: float = 0.45
    no_match_threshold: float = 0.30
    top_k_retrieval: int = 3
    
    # MinIO Backup Storage
    minio_endpoint: str = "127.0.0.1:9000"
    minio_access_key: str = "minioadmin"
    minio_secret_key: str = "minioadmin123"
    minio_bucket_name: str = "agent5-oussama"
    minio_secure: bool = False

    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

@lru_cache()
def get_settings() -> Settings:
    return Settings()
