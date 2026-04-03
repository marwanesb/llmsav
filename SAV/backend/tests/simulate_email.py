import requests
import json
import time

BASE_URL = "http://localhost:8000/api/v1"

def simulate_email(sender, subject, body):
    print(f"Sending mock email from {sender}...")
    payload = {
        "sender": sender,
        "subject": subject,
        "body": body
    }
    response = requests.post(f"{BASE_URL}/webhook/email", json=payload)
    if response.status_code == 200:
        print("Success! Ticket created.")
        print(json.dumps(response.json(), indent=2))
    else:
        print(f"Failed: {response.status_code}")
        print(response.text)

if __name__ == "__main__":
    # Test case 1: Peugeot with VIN
    simulate_email(
        "oussama@gmail.com", 
        "My car is not working", 
        "Hello, my 2022 Peugeot 208 has not started this morning. The battery is fine. VIN: ABC123DEF4567890. Please help."
    )
    
    time.sleep(2)
    
    # Test case 2: Maserati with mileage
    simulate_email(
        "customer@yahoo.it",
        "Problema freni",
        "Buongiorno, la mia Maserati Levante ha un fischio ai freni. KM: 15.000. VIN: MAS789ABC012345678."
    )
