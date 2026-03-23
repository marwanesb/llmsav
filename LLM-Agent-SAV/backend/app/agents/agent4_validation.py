import re
from typing import Dict, Any, List, Tuple

def validate_vin(vin: str) -> Tuple[bool, str]:
    """
    Validates a Vehicle Identification Number (VIN) based on ISO 3779 standard.
    """
    if not vin:
        return False, "VIN is missing."
    
    vin = vin.upper()
    
    # Rule 1: Exactly 17 characters [cite: 115]
    if len(vin) != 17:
        return False, "VIN must be exactly 17 characters long."
        
    # Rule 2: Alphanumeric only [cite: 115]
    if not vin.isalnum():
        return False, "VIN must contain only alphanumeric characters."
        
    # Rule 3: Exclusions - No I, O, or Q [cite: 115]
    if re.search(r'[IOQ]', vin):
        return False, "VIN cannot contain the letters I, O, or Q."
        
    # Note: VDS and VIS logic can be expanded here later if needed [cite: 115]
    
    return True, "VIN is valid."

def run_agent4(state: dict) -> dict:
    """
    Agent 4: Validation & Rule Engine
    Validates extracted entities and determines if the workflow can proceed.
    """
    print("--- Running Agent 4: Validation Engine ---")
    
    # Initialize validation outputs [cite: 113]
    is_valid = True
    missing_elements: List[str] = []
    validation_alerts: List[str] = []
    
    # Extract the entities found by Agent 3 (Context & Intent) [cite: 112]
    entities = state.get("entities", {})
    
    # 1. VIN Validation
    vin = entities.get("vin")
    
    if not vin:
        is_valid = False
        missing_elements.append("VIN")
        validation_alerts.append("Missing mandatory entity: VIN")
    else:
        vin_is_valid, vin_message = validate_vin(vin)
        if not vin_is_valid:
            is_valid = False
            # Action if fail: Reject + indicate exactly why [cite: 115]
            validation_alerts.append(f"VIN Error: {vin_message}")
            
    # 2. VIR Validation (Placeholder for future logic)
    vir = entities.get("vir")
    if not vir and state.get("category") == "warranty": # Example condition
        # is_valid = False
        # missing_elements.append("VIR")
        pass

    # Return the updated English variables to the LangGraph state [cite: 113]
    return {
        "validation_status": is_valid,
        "missing_elements": missing_elements,
        "validation_alerts": validation_alerts
    }

# --- Quick Local Test ---
if __name__ == "__main__":
    # Test with a valid VIN
    mock_state_valid = {"entities": {"vin": "WBA1234567890ABCD"}}
    print("Valid Test:", run_agent4(mock_state_valid))
    
    # Test with an invalid VIN (contains 'O' and wrong length)
    mock_state_invalid = {"entities": {"vin": "WBA12345O"}}
    print("Invalid Test:", run_agent4(mock_state_invalid))