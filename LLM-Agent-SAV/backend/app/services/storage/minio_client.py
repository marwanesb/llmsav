import json
import logging
from typing import Any, Dict
from io import BytesIO
from minio import Minio
from minio.error import S3Error
import urllib3
from app.core.config import get_settings

logger = logging.getLogger(__name__)

class MinioStorageClient:
    def __init__(self):
        settings = get_settings()
        self.bucket_name = settings.minio_bucket_name
        
        try:
            http_client = urllib3.PoolManager(
                timeout=urllib3.Timeout(connect=2.0, read=2.0),
                retries=urllib3.Retry(total=0)
            )
            self.client = Minio(
                settings.minio_endpoint,
                access_key=settings.minio_access_key,
                secret_key=settings.minio_secret_key,
                secure=settings.minio_secure,
                http_client=http_client
            )
            self._ensure_bucket_exists()
        except Exception as e:
            logger.error(f"Failed to initialize MinIO client: {e}")
            self.client = None

    def _ensure_bucket_exists(self):
        """Creates the bucket on startup if it does not exist."""
        if not self.client:
            return
            
        try:
            if not self.client.bucket_exists(self.bucket_name):
                self.client.make_bucket(self.bucket_name)
                logger.info(f"Created MinIO bucket: {self.bucket_name}")
            else:
                logger.info(f"MinIO bucket {self.bucket_name} already exists.")
        except S3Error as e:
            logger.error(f"Error checking/creating MinIO bucket: {e}")

    def save_json(self, object_name: str, data: Dict[str, Any]) -> bool:
        """Save a Python dictionary as a JSON object in MinIO."""
        if not self.client:
            logger.warning("MinIO client not active; skipping save.")
            return False
            
        try:
            json_bytes = json.dumps(data, ensure_ascii=False, indent=2).encode("utf-8")
            reader = BytesIO(json_bytes)
            
            self.client.put_object(
                bucket_name=self.bucket_name,
                object_name=object_name,
                data=reader,
                length=len(json_bytes),
                content_type="application/json"
            )
            logger.info(f"Saved {object_name} to MinIO bucket {self.bucket_name}")
            return True
        except Exception as e:
            logger.error(f"Failed to save JSON to MinIO: {e}")
            return False

_minio_client = None

def get_minio_client() -> MinioStorageClient:
    global _minio_client
    if _minio_client is None:
        _minio_client = MinioStorageClient()
    return _minio_client
