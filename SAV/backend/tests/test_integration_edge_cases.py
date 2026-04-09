import os
os.environ["OPENAI_API_KEY"] = "dummy_test_key"

import pytest
import numpy as np
from unittest.mock import patch, MagicMock

from app.agents.orchestrator import WorkflowOrchestrator
from app.agents.agent2_vision import extract_data_from_image, ImageProcessingError

# -------------------------------------------------------------------
# 1. E2E Email -> Response Flow (Orchestrator)
# -------------------------------------------------------------------
@pytest.fixture
def orchestrator():
    """Mocks the external dependencies of the Orchestrator for pure state testing."""
    with patch("app.agents.orchestrator.get_agent5_matching") as mock_a5:
        mock_matcher = MagicMock()
        mock_a5.return_value = mock_matcher
        yield WorkflowOrchestrator(), mock_matcher

@patch("app.agents.orchestrator.run_intake")
@patch("app.agents.orchestrator.process_context")
@patch("app.agents.orchestrator.agent6_response")
def test_e2e_full_pipeline_success(mock_a6, mock_a3, mock_a1, orchestrator):
    """Tests that a standard email flows perfectly through all agents."""
    orch, mock_matcher = orchestrator
    
    # 1. Setup Mock Outputs for each step
    mock_a1.return_value = MagicMock(language="FR", vin="VF123456789012345", mileage=50000, images=False, text="Panne moteur.")
    mock_a3.return_value = {"intent": "Moteur", "type_panne": "Bruit", "urgence": "Haute", "vin": "VF123456789012345", "modele": "3008"}
    
    mock_match_result = MagicMock()
    mock_match_result.top_matches = [MagicMock(content="Vérifier courroie.")]
    mock_match_result.confidence_score = 0.95
    mock_matcher.match.return_value = mock_match_result
    
    mock_a6.return_value = {"reponse_finale": "Dossier pris en charge et validé."}

    # 2. Execute the Pipeline
    result = orch.process_ticket("Bonjour, j'ai un problème moteur. Mon VIN est le VF123456789012345.")

    # 3. Assert the State Flow
    assert result["vin_valide"] is True
    assert result["elements_manquants"] == []
    assert "- Vérifier courroie." in result["procedures_techniques"]
    assert result["agent6_result"]["reponse_finale"] == "Dossier pris en charge et validé."

# -------------------------------------------------------------------
# 2. Malformed / Oversized Attachments
# -------------------------------------------------------------------
@patch("app.agents.agent2_vision.cv2.imread")
@patch("app.agents.agent2_vision.os.path.exists")
def test_malformed_image_handling(mock_exists, mock_imread):
    """Tests that Agent 2 safely rejects corrupted image files."""
    from app.agents.agent2_vision import preprocess_image
    mock_exists.return_value = True
    mock_imread.return_value = None  # cv2 returns None for corrupted/unsupported images
    
    with pytest.raises(ImageProcessingError, match="corrompue ou format non supporté"):
        preprocess_image("uploads/corrupted_attachment.pdf")

# -------------------------------------------------------------------
# 3. Agent Failure & Fallback Handling (Gemini API Resilience)
# -------------------------------------------------------------------
@patch("app.agents.agent2_vision.get_gemini_client")
@patch("app.agents.agent2_vision.time.sleep") # Mock sleep so the test runs instantly
def test_agent2_gemini_fallback_and_retry(mock_sleep, mock_get_client):
    """Tests that Agent 2 automatically retries on 503 errors and falls back on 404 errors."""
    mock_client = MagicMock()
    mock_get_client.return_value = mock_client
    
    mock_response = MagicMock()
    mock_response.text = '{"document_type": "registration", "vin": "WBA12345", "license_plate": "AA", "make_model": "BMW", "image_description": "ok", "confidence_score": 0.9}'
    
    # We simulate a chaotic network sequence:
    # Attempt 1 (Main Model): 503 Service Unavailable -> Triggers sleep and retry
    # Attempt 2 (Main Model): 404 Not Found -> Triggers loop break to Fallback Model
    # Attempt 3 (Fallback Model): Success!
    mock_client.models.generate_content.side_effect = [
        Exception("503 Service Unavailable"),
        Exception("404 Model Not Found"),
        mock_response
    ]

    dummy_image = np.zeros((10, 10), dtype=np.uint8)
    result = extract_data_from_image(dummy_image)
    
    # Assertions
    assert result.vin == "UNKNOWNVIN0"  # Proves sanitization logic ran (WBA12345 is < 10 chars)
    assert mock_client.models.generate_content.call_count == 3  # Proves the retry logic looped correctly
    mock_sleep.assert_called_once()  # Proves it respected the rate limit cooldown on the 503 error