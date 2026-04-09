import pytest
from unittest.mock import patch, MagicMock

from app.agents.agent3_context import (
    merge_inputs,
    extract_invoice_from_description,
    process_context
)

# ─────────────────────────────────────────────
# UNIT TEST — merge_inputs
# ─────────────────────────────────────────────

def test_merge_inputs_with_ocr():
    cleaned_text = "Engine problem"
    ocr_data = {"vin": "123", "model": "Peugeot"}

    result = merge_inputs(cleaned_text, ocr_data)

    assert "Engine problem" in result
    assert "vin : 123" in result
    assert "model : Peugeot" in result


def test_merge_inputs_without_ocr():
    cleaned_text = "Simple text"

    result = merge_inputs(cleaned_text, None)

    assert result == "Simple text"


# ─────────────────────────────────────────────
# UNIT TEST — extract_invoice_from_description
# ─────────────────────────────────────────────

def test_extract_invoice_fields():
    text = """
    facture émise par "Renault Service"
    datée du 12/05/2024
    numéro de facture ABC123
    adressée à M. Dupont pour réparation
    mode de règlement est "Carte"
    montant total hors taxes est de 1000 €
    montant total TTC est de 1200 €
    incluant réparation moteur. Le montant
    """

    result = extract_invoice_from_description(text)

    assert result["issuer"] == "Renault Service"
    assert result["invoice_date"] == "12/05/2024"
    assert result["invoice_number"] == "ABC123"
    assert result["customer_name"] is not None
    assert result["payment_method"] == "Carte"
    assert result["amount_ht"] == "1000 €"
    assert result["amount_ttc"] == "1200 €"
    assert "réparation moteur" in result["line_items"]


def test_extract_invoice_empty():
    result = extract_invoice_from_description("no invoice here")

    assert result["issuer"] is None
    assert result["amount_ht"] is None


# ─────────────────────────────────────────────
# MOCK LLM
# ─────────────────────────────────────────────

@pytest.fixture
def mock_llm():
    with patch("app.agents.agent3_context.client") as mock:
        fake_response = MagicMock()
        fake_response.content = """
        {
            "intent": "Défaut moteur",
            "vin": "VF123456789ABCDEFG",
            "VIR": null,
            "license_plate": "123-ABC",
            "modele": "Peugeot 208",
            "kilometrage": "35000 km",
            "annee": "2020",
            "type_panne": "moteur",
            "urgence": "Haute",
            "issuer": null,
            "invoice_date": null,
            "invoice_number": null,
            "customer_name": null,
            "payment_method": null,
            "payment_terms": null,
            "amount_ht": null,
            "amount_ttc": null,
            "line_items": null
        }
        """
        mock.invoke.return_value = fake_response
        yield mock


# ─────────────────────────────────────────────
# INTEGRATION TEST — process_context
# ─────────────────────────────────────────────

def test_process_context_basic(mock_llm):
    text = "My car has engine failure"
    ocr_data = {"vin": "VF123456789ABCDEFG"}

    result = process_context(text, ocr_data)

    assert result["intent"] == "Défaut moteur"
    assert result["urgence"] == "Haute"
    assert result["vin"] == "VF123456789ABCDEFG"


def test_process_context_with_invoice_fallback(mock_llm):
    text = "Invoice attached"
    ocr_data = {
        "image_description": 'facture émise par "Renault" montant total TTC est de 1200 €'
    }

    result = process_context(text, ocr_data)

    # fallback from OCR description
    assert result["issuer"] == "Renault"
    assert result["amount_ttc"] == "1200 €"


def test_process_context_invalid_json(mock_llm):
    # simulate broken LLM response
    with patch("app.agents.agent3_context.client") as mock:
        fake = MagicMock()
        fake.content = "invalid json { intent: test }"
        mock.invoke.return_value = fake

        result = process_context("text", {})

        assert isinstance(result, dict)