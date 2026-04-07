import pytest
from unittest.mock import patch, MagicMock
from app.services.servicenow.ticket_manager import TicketManager

@pytest.fixture
def mock_client():
    with patch("app.services.servicenow.ticket_manager.ServiceNowClient") as mock:
        instance = mock.return_value
        yield instance

@pytest.fixture
def ticket_manager(mock_client):
    return TicketManager()

def test_create_ticket(ticket_manager, mock_client):
    """Test la création d'un ticket."""
    mock_client.post.return_value = {"result": {"sys_id": "dummy_sys_id_123"}}
    
    sys_id = ticket_manager.create_ticket(
        short_desc="Test",
        description="Description de test",
        urgency="1"
    )
    
    assert sys_id == "dummy_sys_id_123"
    mock_client.post.assert_called_once_with(
        "incident",
        data={"short_description": "Test", "description": "Description de test", "urgency": "1"}
    )

def test_get_ticket(ticket_manager, mock_client):
    """Test la récupération d'un ticket."""
    mock_client.get.return_value = {
        "result": {
            "sys_id": "dummy_sys_id_123",
            "number": "INC0001",
            "short_description": "Test"
        }
    }
    
    ticket = ticket_manager.get_ticket("dummy_sys_id_123")
    
    assert ticket.sys_id == "dummy_sys_id_123"
    assert ticket.number == "INC0001"
    mock_client.get.assert_called_once_with("incident/dummy_sys_id_123")

def test_update_ticket(ticket_manager, mock_client):
    """Test la mise à jour d'un ticket."""
    mock_client.patch.return_value = {"result": {"sys_id": "dummy_sys_id_123"}}
    
    updates = {"description": "Nouvelle description"}
    result = ticket_manager.update_ticket("dummy_sys_id_123", updates)
    
    assert "sys_id" in result
    mock_client.patch.assert_called_once_with(
        "incident",
        "dummy_sys_id_123",
        data={"description": "Nouvelle description"}
    )

def test_close_ticket(ticket_manager, mock_client):
    """Test la fermeture d'un ticket."""
    mock_client.patch.return_value = {"result": {"sys_id": "dummy_sys_id_123"}}
    
    result = ticket_manager.close_ticket("dummy_sys_id_123", "Problème résolu")
    
    mock_client.patch.assert_called_once_with(
        "incident",
        "dummy_sys_id_123",
        data={"state": 6, "close_notes": "Problème résolu"}
    )
