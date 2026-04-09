import pytest
from unittest.mock import patch, MagicMock
from app.agents.agent7_relance import run_agent_followup
from datetime import datetime

# -----------------------------
# MOCK INPUTS
# -----------------------------
@pytest.fixture
def mock_agents():
    agent_1_output = {"langue_detectee": "FR"}

    agent_2_output = {
        "extracted_candidates": {
            "vin": "VF1ABC12345678901",
            "kilometrage": "120000",
            "modele": "3008",
        },
        "confidence_scores": {
            "vin": 0.9,
            "kilometrage": 0.4,  # Low confidence → illisible
            "modele": 0.95,
        },
        "image_description": "photo de la carte grise",
    }

    agent_4_output = {
        "missing_fields": ["description_panne", "plaque"],
        "validation_details": {
            "vin": "VALID",
            "kilometrage": "VALID",
            "modele": "VALID",
            "description_panne": "MISSING",
            "plaque": "MISSING"
        },
        "is_valid": True,
        "coherence_alerts": []
    }

    agent_6_output = {"num_dossier": "STL-2024-1234"}

    return agent_1_output, agent_2_output, agent_4_output, agent_6_output

# -----------------------------
# TEST AGENT 7
# -----------------------------
@patch("app.agents.agent7_relance.get_llm_provider")
def test_agent7_basic(mock_get_provider, mock_agents):
    mock_provider = MagicMock()
    mock_provider.generate_draft.return_value = '{"objet": "Info", "corps": "Il manque le kilométrage et la description détaillée de la panne pour le véhicule 3008 (VIN: VF1ABC12345678901).\\n\\nCordialement,\\nService SAV Stellantis", "resume_relance": "Relance"}'
    mock_get_provider.return_value = mock_provider

    agent_1_output, agent_2_output, agent_4_output, agent_6_output = mock_agents
    result = run_agent_followup(
        agent_1_output=agent_1_output,
        agent_2_output=agent_2_output,
        agent_4_output=agent_4_output,
        agent_6_output=agent_6_output,
        num_tentative=1
    )

    # Language detection
    assert result["langue"] == "FR"

    # Missing fields
    assert "description_panne" in result["champs_manquants"]
    assert "plaque" in result["champs_manquants"]
    assert "Description détaillée de la panne (type de panne)" in result["champs_manquants_libelles"]

    # Illisible image field
    assert "kilometrage" in result["champs_illisibles_image"]
    assert result["demande_renvoi_image"] is True

    # Known context
    assert "vin" in result["contexte_connu"]
    assert "modele" in result["contexte_connu"]

    # Email checks
    corps = result["email_relance"]["corps"]
    assert "kilométrage" in corps or "kilometrage" in corps
    assert "description détaillée de la panne" in corps
    assert "VF1ABC12345678901" in corps  # known info
    assert "3008" in corps
    assert corps.strip().endswith("Cordialement,\nService SAV Stellantis")

    # Dossier number
    assert result["num_dossier"] == "STL-2024-1234"

@patch("app.agents.agent7_relance.get_llm_provider")
def test_agent7_no_missing_fields(mock_get_provider):
    mock_provider = MagicMock()
    mock_provider.generate_draft.return_value = '{"objet": "All good", "corps": "We have all info.\\n\\nSincerely,\\nStellantis After-Sales Service", "resume_relance": "No missing"}'
    mock_get_provider.return_value = mock_provider

    # All fields present, high confidence
    agent_1_output = {"langue_detectee": "EN"}
    agent_2_output = {
        "extracted_candidates": {"vin": "VF1ABC12345678901"},
        "confidence_scores": {"vin": 0.9},
        "image_description": "vehicle photo"
    }
    agent_4_output = {"missing_fields": [], "validation_details": {"vin": "VALID"}, "is_valid": True, "coherence_alerts": []}
    agent_6_output = {"num_dossier": "STL-2024-5678"}

    result = run_agent_followup(agent_1_output, agent_2_output, agent_4_output, agent_6_output)

    assert result["champs_manquants"] == []
    assert result["champs_illisibles_image"] == {}
    assert result["demande_renvoi_image"] is False
    assert "Sincerely," in result["email_relance"]["corps"]

@patch("app.agents.agent7_relance.get_llm_provider")
def test_agent7_multiple_attempts(mock_get_provider, mock_agents):
    mock_provider = MagicMock()
    mock_provider.generate_draft.return_value = '{"objet": "Urgent", "corps": "Ceci est notre 3ème tentative. Veuillez répondre.\\n\\nCordialement,\\nService SAV Stellantis", "resume_relance": "3eme"}'
    mock_get_provider.return_value = mock_provider

    agent_1_output, agent_2_output, agent_4_output, agent_6_output = mock_agents
    result = run_agent_followup(agent_1_output, agent_2_output, agent_4_output, agent_6_output, num_tentative=3)

    # Check urgency note included
    assert "3ème tentative" in result["email_relance"]["corps"]

def test_agent7_fallback_local():
    # Force LLM failure by passing invalid provider
    from app.agents.agent7_relance import local_relance_fallback

    agent_1_output = {"langue_detectee": "FR"}
    agent_2_output = {"extracted_candidates": {}, "confidence_scores": {}, "image_description": ""}
    agent_4_output = {"missing_fields": ["vin"], "validation_details": {"vin": "MISSING"}, "is_valid": False, "coherence_alerts": []}
    agent_6_output = {"num_dossier": "STL-2024-9999"}

    result = local_relance_fallback(
        lang="FR",
        dossier="STL-2024-9999",
        m_raw=["vin"],
        m_labels=["Numéro VIN (17 caractères)"],
        known={},
        agent4_out=agent_4_output
    )

    assert "Numéro VIN" in result["email_relance"]["corps"]
    assert result["model_used"] == "local_fallback"