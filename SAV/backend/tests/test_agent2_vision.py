# tests/test_agent2_vision.py
import pytest
import numpy as np
from unittest.mock import patch, MagicMock, mock_open
from app.agents.agent2_vision import (
    _normalize_vin,
    _sanitize_vision_payload,
    preprocess_image,
    extract_data_from_image,
    run_agent2,
    VisionOutput,
    DocumentType,
    ImageProcessingError,
    DEFAULT_UNKNOWN_VIN
)

# --- 1. Test Data Normalization & Sanitization ---

def test_normalize_vin():
    """Tests the VIN normalization logic (17 chars extraction, truncating, etc)."""
    # Exact 17 chars
    assert _normalize_vin("WBA1234567890ABCD") == "WBA1234567890ABCD"
    
    # Buried in other text
    assert _normalize_vin("SOME TEXT WBA1234567890ABCD MORE TEXT") == "WBA1234567890ABCD"
    
    # Too short (fallback)
    assert _normalize_vin("SHORT123") == DEFAULT_UNKNOWN_VIN
    
    # Too long but no contiguous 17-char block (truncates to 20)
    assert _normalize_vin("1234567890123456789012345") == "12345678901234567890"
    
    # Empty/None
    assert _normalize_vin(None) == DEFAULT_UNKNOWN_VIN

def test_sanitize_vision_payload():
    """Tests the JSON payload sanitization before it hits Pydantic validation."""
    raw_payload = {
        "document_type": "REGISTRATION", # Should be lowercased
        "vin": "WBA1234567890ABCD",
        "license_plate": "AB-123-CD",
        "make_model": "Peugeot 208",
        "image_description": "A car document",
        "confidence_score": 1.5,         # Should be clamped to 1.0
        "mileage": "35,000 km",          # Should be extracted to int 35000
        "language": "French"             # Invalid ISO code, should become None
    }
    
    sanitized = _sanitize_vision_payload(raw_payload)
    
    assert sanitized["document_type"] == "registration"
    assert sanitized["confidence_score"] == 1.0
    assert sanitized["mileage"] == 35000
    assert sanitized["language"] is None

# --- 2. Test Image Preprocessing ---

@patch("app.agents.agent2_vision.os.path.exists")
@patch("app.agents.agent2_vision.cv2.imread")
def test_preprocess_image_success(mock_imread, mock_exists):
    """Tests that images are correctly converted to grayscale and enhanced."""
    mock_exists.return_value = True
    # Create a dummy 100x100 RGB image
    dummy_image = np.zeros((100, 100, 3), dtype=np.uint8)
    mock_imread.return_value = dummy_image
    
    result = preprocess_image("dummy/path.jpg")
    
    assert result is not None
    assert len(result.shape) == 2  # Result should be 2D (grayscale)

@patch("app.agents.agent2_vision.os.path.exists")
def test_preprocess_image_not_found(mock_exists):
    """Tests error handling when the image doesn't exist."""
    mock_exists.return_value = False
    
    with pytest.raises(ImageProcessingError, match="Image introuvable"):
        preprocess_image("nonexistent.jpg")

# --- 3. Test Gemini API Extraction ---

@patch("app.agents.agent2_vision.get_gemini_client")
def test_extract_data_from_image(mock_get_client):
    """Tests that the Gemini API is called and returns a valid VisionOutput."""
    # Mock the Gemini Client and its response
    mock_client = MagicMock()
    mock_response = MagicMock()
    # Simulate a successful JSON return from the LLM
    mock_response.text = '{"document_type": "registration", "vin": "WBA1234567890ABCD", "license_plate": "AB123CD", "make_model": "BMW X5", "image_description": "test", "confidence_score": 0.9, "mileage": 50000, "language": "fr"}'
    mock_client.models.generate_content.return_value = mock_response
    mock_get_client.return_value = mock_client

    dummy_image = np.zeros((100, 100), dtype=np.uint8)  # Dummy grayscale image
    result = extract_data_from_image(dummy_image)
    
    assert isinstance(result, VisionOutput)
    assert result.vin == "WBA1234567890ABCD"
    assert result.document_type == DocumentType.REGISTRATION
    assert result.mileage == 50000

# --- 4. Test Full Pipeline ---

@patch("app.agents.agent2_vision.preprocess_image")
@patch("app.agents.agent2_vision.extract_data_from_image")
@patch("builtins.open", new_callable=mock_open)
def test_run_agent2_pipeline(mock_file, mock_extract, mock_preprocess):
    """Tests the top-level run_agent2 orchestrator function."""
    mock_preprocess.return_value = np.zeros((10, 10), dtype=np.uint8)
    mock_extract.return_value = VisionOutput(document_type=DocumentType.INVOICE, vin="12345678901234567", license_plate="XX", make_model="YY", image_description="ZZ", confidence_score=0.8)
    
    run_agent2("fake/image/path.jpg")
    
    mock_preprocess.assert_called_once_with("fake/image/path.jpg")
    mock_extract.assert_called_once()
    mock_file.assert_called_once()  # Asserts that it tried to save the JSON output