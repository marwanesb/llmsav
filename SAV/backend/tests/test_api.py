import pytest
from fastapi.testclient import TestClient
from app.main import app

client = TestClient(app)

def test_health_check():
    response = client.get("/api/v1/health")
    assert response.status_code == 200
    data = response.json()
    assert data["status"] == "online"
    assert "gemini_configured" in data

def test_config_loading():
    from app.core.config import get_settings
    settings = get_settings()
    assert settings.app_env in ["development", "production", "test"]
    assert settings.gemini_model is not None
    assert settings.vector_db_path is not None

def test_process_validation():
    # Test missing customer message validation
    response = client.post("/api/v1/process", json={
        "customer_message": "too short"
    })
    # Should fail pydantic min_length=10
    assert response.status_code == 422
    
def test_search_endpoint():
    # Simple check that the endpoint exists and returns 200
    response = client.post("/api/v1/search?query=test&top_k=1")
    assert response.status_code == 200
    data = response.json()
    assert "results" in data
