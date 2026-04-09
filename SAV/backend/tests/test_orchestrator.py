import pytest
from unittest.mock import patch, MagicMock
from app.agents.orchestrator import build_orchestrator

@pytest.fixture
def mock_agents():
    """Mocks all the individual agents so we only test the LangGraph routing logic."""
    with patch("app.agents.orchestrator.teammate_run_agent2") as mock_a2, \
         patch("app.agents.orchestrator.process_context") as mock_a3, \
         patch("app.agents.orchestrator.my_run_agent4") as mock_a4, \
         patch("app.agents.orchestrator.get_agent5_matching") as mock_a5, \
         patch("app.agents.orchestrator.agent6_response") as mock_a6:
         
         # Setup default mock returns
         mock_vision = MagicMock()
         mock_vision.model_dump.return_value = {"vin": "VF123456789012345"}
         mock_a2.return_value = mock_vision
         
         mock_a3.return_value = {
             "intent": "Moteur",
             "vin": "VF123456789012345",
             "modele": "Peugeot 208",
         }
         
         mock_a4.return_value = {
             "validation_status": True,
             "missing_elements": []
         }
         
         mock_matcher = MagicMock()
         mock_match_result = MagicMock()
         mock_match_result.reasoning = "Strong match found in historical tickets."
         mock_matcher.match.return_value = mock_match_result
         mock_a5.return_value = mock_matcher
         
         mock_a6.return_value = {"reponse_finale": "Dossier pris en charge."}
         
         yield mock_a2, mock_a3, mock_a4, mock_a5, mock_a6

def test_orchestrator_happy_path_text_only(mock_agents):
    """Tests a standard ticket without images that passes validation."""
    mock_a2, mock_a3, mock_a4, mock_a5, mock_a6 = mock_agents
    
    app = build_orchestrator()
    initial_state = {
        "email_brut": "Bonjour, mon moteur fait du bruit.",
        "image_detectee": False,
        "texte_nettoye": "Bonjour, mon moteur fait du bruit."
    }
    
    final_state = app.invoke(initial_state)
    
    # Assert Agent 2 was skipped (no image)
    mock_a2.assert_not_called()
    
    # Assert the rest of the happy path was called
    mock_a3.assert_called_once()
    mock_a4.assert_called_once()
    mock_a5.assert_called_once()
    mock_a6.assert_called_once()
    
    assert final_state["validation_status"] is True
    assert final_state["reponse_finale"] == "Dossier pris en charge."
    assert final_state["template_match"] == "Strong match found in historical tickets."

def test_orchestrator_escalation_path_with_image(mock_agents):
    """Tests a ticket with an image that fails validation and routes to Agent 7."""
    mock_a2, mock_a3, mock_a4, mock_a5, mock_a6 = mock_agents
    
    # Override Agent 4 to simulate a validation failure (e.g. missing mileage)
    mock_a4.return_value = {"validation_status": False, "missing_elements": ["kilometrage"]}
    
    app = build_orchestrator()
    initial_state = {
        "email_brut": "Voici ma carte grise.",
        "image_detectee": True,
        "image_path": "uploads/carte_grise.jpg",
        "texte_nettoye": "Voici ma carte grise."
    }
    
    final_state = app.invoke(initial_state)
    
    # Assert Agent 2 WAS called because an image was detected
    mock_a2.assert_called_once_with("uploads/carte_grise.jpg")
    
    # Assert state reflects validation failure
    assert final_state["validation_status"] is False
    assert "kilometrage" in final_state["elements_manquants"]
    
    # Assert Agent 5 and 6 were SKIPPED because it routed to Agent 7
    mock_a5.return_value.match.assert_not_called()
    mock_a6.assert_not_called()