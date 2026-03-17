from typing import Any
import json

def clean_response(text: Any) -> str:
    """Robustly convert LLM response to clean string."""
    if text is None:
        return ""
    
    # Handle list of parts (common in some Gemini interfaces)
    if isinstance(text, list):
        parts = []
        for item in text:
            if isinstance(item, dict) and "text" in item:
                parts.append(item["text"])
            elif isinstance(item, str):
                parts.append(item)
            else:
                parts.append(str(item))
        text = "".join(parts)
    
    if not isinstance(text, str):
        text = str(text)
        
    # Remove markdown code blocks if present
    text = text.replace('```json', '').replace('```', '').strip()
    return text

# Test with list of dicts
test_list = [{"text": "Hello "}, {"text": "World"}]
print(f"Test 1 (list of dicts): {clean_response(test_list)}")

# Test with list of strings
test_list_str = ["Hello ", "World"]
print(f"Test 2 (list of strings): {clean_response(test_list_str)}")

# Test with single string
test_str = "```json{\"key\": \"val\"}```"
print(f"Test 3 (markdown string): {clean_response(test_str)}")

# Test with something else
test_other = 123
print(f"Test 4 (int): {clean_response(test_other)}")
