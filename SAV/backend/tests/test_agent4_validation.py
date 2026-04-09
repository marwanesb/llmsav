import pytest
from app.agents.agent4_validation import run_agent4

# Test cases for VIN validation
# format: (vin, expected_status, expected_missing, expected_alerts_part)
vin_test_cases = [
    # Valid
    ("WBA1234567890ABCD", True, [], None),
    ("VF3CCHNZ1HE123456", True, [], None),

    # Invalid length
    ("SHORT", False, [], "17 characters long"),
    ("WAYTOOLONGVIN123456789", False, [], "17 characters long"),

    # Invalid characters (I, O, Q)
    ("WBA123456789OABCD", False, [], "contain the letters I, O, or Q"),
    ("WBA123456789IABCD", False, [], "contain the letters I, O, or Q"),
    ("WBA123456789QABCD", False, [], "contain the letters I, O, or Q"),
    ("WBA12345-7890ABCD", False, [], "only alphanumeric characters"),

    # Missing VIN
    (None, False, ["VIN"], "Missing mandatory entity: VIN"),
    ("", False, ["VIN"], "Missing mandatory entity: VIN"),
]

@pytest.mark.parametrize("vin, expected_status, expected_missing, expected_alert_part", vin_test_cases)
def test_vin_validation_scenarios(vin, expected_status, expected_missing, expected_alert_part):
    """Tests various VIN validation scenarios in Agent 4."""
    mock_state = {"entities": {"vin": vin}}
    result = run_agent4(mock_state)

    assert result["validation_status"] == expected_status
    assert result["missing_elements"] == expected_missing
    
    if expected_alert_part:
        assert len(result["validation_alerts"]) > 0
        assert any(expected_alert_part in alert for alert in result["validation_alerts"])
    else:
        # For valid VINs, there should be no alerts
        if vin:
            assert len(result["validation_alerts"]) == 0

def test_run_agent4_with_other_entities():
    """Tests Agent 4 with a more complete state where validation should pass."""
    mock_state = {
        "entities": {
            "vin": "WBA1234567890ABCD",
            "model": "Peugeot 208",
            "mileage": 35000
        }
    }
    result = run_agent4(mock_state)
    
    assert result["validation_status"] is True
    assert result["missing_elements"] == []
    assert result["validation_alerts"] == []

def test_run_agent4_missing_entities_dict():
    """Tests Agent 4 when the 'entities' key is completely missing from the state."""
    mock_state = {}
    result = run_agent4(mock_state)
    
    assert result["validation_status"] is False
    assert "VIN" in result["missing_elements"]
    assert len(result["validation_alerts"]) > 0
    assert any("Missing mandatory entity: VIN" in alert for alert in result["validation_alerts"])

def test_run_agent4_empty_entities_dict():
    """Tests Agent 4 when the 'entities' dict is present but empty."""
    mock_state = {"entities": {}}
    result = run_agent4(mock_state)
    
    assert result["validation_status"] is False
    assert "VIN" in result["missing_elements"]
    assert len(result["validation_alerts"]) > 0
    assert any("Missing mandatory entity: VIN" in alert for alert in result["validation_alerts"])