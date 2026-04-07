import requests

URL = "http://localhost:8000/api/v1/agent/analyze"

try:
    response = requests.post(URL, json={
        "text": "Test VIN VF3CCHNZ1HE123456"
    })

    print("Status:", response.status_code)
    print("Response:", response.text)

    if response.status_code == 200:
        print("✅ TEST PASSED")
    else:
        print("❌ TEST FAILED")

except Exception as e:
    print("❌ ERROR:", e)
