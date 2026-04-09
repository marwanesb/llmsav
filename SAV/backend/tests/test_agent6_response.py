import pytest
from unittest.mock import MagicMock, patch

from app.agents.agent6_response import agent6_response


# -----------------------------
# Mock LLM response
# -----------------------------
class MockLLMResponse:
    def __init__(self, content):
        self.content = content


# -----------------------------
# CAS A — dossier complet
# -----------------------------
@patch("app.agents.agent6_response.llm")
def test_agent6_cas_a(mock_llm):
    mock_llm.invoke.return_value = MockLLMResponse("Response CAS A OK")

    etat = {
        "elements_manquants": [],
        "vin_valide": True,
        "vin": "VF123456789012345",
        "categorie": "Moteur",
        "type_panne": "Ne démarre pas",
        "kilometrage": 50000,
        "codes_diagnostic": ["P001"],
        "langue": "FR",
        "procedures_techniques": "Check batterie"
    }

    result = agent6_response(etat)

    assert result["cas"] == "A - Dossier complet"
    assert result["reponse_finale"] is not None
    assert "STL-2024" in result["num_dossier"]


# -----------------------------
# CAS B — escalade
# -----------------------------
@patch("app.agents.agent6_response.llm")
def test_agent6_cas_b(mock_llm):
    mock_llm.invoke.return_value = MockLLMResponse("Escalade envoyée")

    etat = {
        "elements_manquants": ["vin"],
        "vin_valide": False,
        "langue": "FR"
    }

    result = agent6_response(etat)

    assert result["cas"] == "B - Escalade humain"
    assert result["reponse_finale"] is not None


# -----------------------------
# Test numéro dossier unique
# -----------------------------
@patch("app.agents.agent6_response.llm")
def test_agent6_num_dossier(mock_llm):
    mock_llm.invoke.return_value = MockLLMResponse("OK")

    etat = {
        "elements_manquants": [],
        "vin_valide": True,
        "vin": "VF00000000001234",
    }

    result = agent6_response(etat)

    assert result["num_dossier"].startswith("STL-2024-")


# -----------------------------
# Test default values
# -----------------------------
@patch("app.agents.agent6_response.llm")
def test_agent6_defaults(mock_llm):
    mock_llm.invoke.return_value = MockLLMResponse("OK")

    result = agent6_response({})

    assert result["cas"] == "B - Escalade humain"