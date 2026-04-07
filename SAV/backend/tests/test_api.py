import pytest
from fastapi.testclient import TestClient
from app.main import app
from io import BytesIO
from openpyxl import load_workbook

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

def test_export_emails_endpoint():
    """Test the Excel export endpoint"""
    response = client.get("/api/v1/export/emails")
    assert response.status_code == 200
    assert response.headers["content-type"] == "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
    assert "attachment" in response.headers["content-disposition"]
    assert "email_tickets_export_" in response.headers["content-disposition"]
    content = response.content
    assert len(content) > 0
    assert content.startswith(b"PK")

    workbook = load_workbook(filename=BytesIO(content), read_only=True)
    sheet = workbook.active
    headers = [cell.value for cell in next(sheet.iter_rows(min_row=1, max_row=1))]
    assert headers == [
        "email_id", "sender", "subject", "language", "VIN",
        "classification", "entities extracted", "validation result",
        "RAG score", "generated response", "status", "timestamps"
    ]


def test_export_emails_with_date_filters():
    """Test export with date range filtering"""
    from_date = "2024-01-01"
    to_date = "2024-12-31"
    response = client.get(f"/api/v1/export/emails?date_from={from_date}&date_to={to_date}")
    assert response.status_code == 200
    assert response.headers["content-type"] == "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
    content = response.content
    assert len(content) > 0
    assert content.startswith(b"PK")


def test_export_emails_current_scope_missing_ticket():
    """Test current incident scope when ticket_id does not exist"""
    response = client.get("/api/v1/export/emails?scope=current&ticket_id=missing-ticket")
    assert response.status_code == 200
    assert response.headers["content-type"] == "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
    workbook = load_workbook(filename=BytesIO(response.content), read_only=True)
    sheet = workbook.active
    row_count = sum(1 for _ in sheet.iter_rows())
    assert row_count == 1


def test_export_emails_invalid_date_format():
    """Test export with invalid date format"""
    response = client.get("/api/v1/export/emails?date_from=invalid-date")
    # Should return 500 with error message
    assert response.status_code == 500
    data = response.json()
    assert "detail" in data
