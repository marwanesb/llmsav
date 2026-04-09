# tests/test_agent1_validation.py
import pytest
from unittest.mock import patch, MagicMock
from app.agents.agent1_intake import run_intake
from app.agents.agent1_reception import Agent1Response

# Sample test cases for Agent 1 intake
# format: (raw_email_text, expected_category, expected_language, expected_vin)
email_test_cases = [
    # Valid English email
    ("Hello, I need help with my account. It is very important.", "other", "en", ""),
    # Empty email
    ("", "other", "unknown", ""),
    # Valid case with French and entities
    ("Bonjour, mon voyant moteur est allumé sur ma Peugeot 208. VIN: VF3CCHMZ6LT123456", "breakdown", "fr", "VF3CCHMZ6LT123456"),
]

@pytest.fixture
def mock_llm():
    """Mock the LLM provider to avoid hitting the API during language fallback."""
    with patch("app.agents.agent1_reception.get_llm_provider") as mock:
        provider_mock = MagicMock()
        provider_mock.generate_draft.return_value = "en"
        mock.return_value = provider_mock
        yield mock

@pytest.mark.parametrize("raw_email_text, expected_category, expected_language, expected_vin", email_test_cases)
def test_run_intake_scenarios(mock_llm, raw_email_text, expected_category, expected_language, expected_vin):
    """Tests various intake scenarios for Agent 1."""
    if expected_language == "unknown":
        mock_llm.return_value.generate_draft.return_value = "unknown"
    elif expected_language == "fr":
        mock_llm.return_value.generate_draft.return_value = "fr"

    response: Agent1Response = run_intake(raw_email_text)
    
    assert isinstance(response, Agent1Response)
    assert response.category == expected_category
    assert response.language == expected_language
    assert response.vin == expected_vin

def test_run_intake_with_special_characters(mock_llm):
    """Tests Agent 1 with special characters or symbols."""
    mock_llm.return_value.generate_draft.return_value = "en"
    raw_email_text = "Hello! @#%^&*() This is a test."
    response: Agent1Response = run_intake(raw_email_text)
    
    assert isinstance(response, Agent1Response)
    assert response.category == "other"
    assert "Hello!" in response.text