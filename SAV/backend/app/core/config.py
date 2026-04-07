from functools import lru_cache
from pathlib import Path
from pydantic_settings import BaseSettings, SettingsConfigDict

BASE_DIR = Path(__file__).resolve().parents[2]
ENV_FILE = BASE_DIR / ".env"

class Settings(BaseSettings):
    ollama_base_url: str = "http://localhost:11434"
    ollama_model: str = "qwen2.5:3b"
    ollama_embedding_model: str = "nomic-embed-text"
    database_url: str = "postgresql://postgres:20022002@localhost:5432/llm_agent_db"
    
    vector_db_path: str = "./data/vectorstore"
    
    app_env: str = "development"
    log_level: str = "INFO"
    api_prefix: str = "/api/v1"
    
    # Matching thresholds for Agents
    strong_match_threshold: float = 0.72
    weak_match_threshold: float = 0.45
    no_match_threshold: float = 0.30
    top_k_retrieval: int = 3
    
    # MinIO Backup Storage
    minio_endpoint: str = "127.0.0.1:9000"
    minio_access_key: str = "minioadmin"
    minio_secret_key: str = "minioadmin123"
    minio_bucket_name: str = "agents-api"
    minio_secure: bool = False
    
    # Listening Email
    listening_email: str = "support@votre-domaine.com"

    # Gmail IMAP Polling
    gmail_email: str = ""           # e.g. test@gmail.com
    gmail_app_password: str = ""    # Gmail App Password (not your login password)
    gmail_poll_interval: int = 30   # seconds between polls

    model_config = SettingsConfigDict(env_file=str(ENV_FILE), extra="ignore")

@lru_cache()
def get_settings() -> Settings:
    return Settings()
