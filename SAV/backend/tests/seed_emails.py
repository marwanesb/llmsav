"""
Seed 5 realistic example support emails into the backend
via the webhook endpoint. Run with backend running:

    python tests/seed_emails.py
"""

import requests
import json

BASE = "http://localhost:8000/api/v1"

EMAILS = [
    {
        "sender": "oussama.echouiyab11@gmail.com",
        "subject": "Peugeot 208 won't start",
        "body": (
            "Hello, my 2022 Peugeot 208 has not started this morning. "
            "The battery is fine. VIN: VF3CCHMZ6LT123456. "
            "Mileage is around 34,500 km. Please help."
        ),
    },
    {
        "sender": "marco.rossi@yahoo.it",
        "subject": "Problema freni – Maserati Levante",
        "body": (
            "Buongiorno, la mia Maserati Levante 2021 ha un problema con i freni. "
            "Il pedale scende quasi fino al pavimento. "
            "VIN: ZAM57XSA5M1305412. Percorrenza: 52.000 km."
        ),
    },
    {
        "sender": "claire.dupont@orange.fr",
        "subject": "Voyant moteur allumé – Citroën C5 Aircross",
        "body": (
            "Bonjour, le voyant moteur de mon Citroën C5 Aircross 2020 s'est allumé "
            "hier soir sans raison apparente. La voiture fonctionne normalement. "
            "VIN: VF7ACWJZXML456789. Kilométrage : 68 200 km."
        ),
    },
    {
        "sender": "james.miller@gmail.com",
        "subject": "Jeep Grand Cherokee – Transmission Problem",
        "body": (
            "Hi, I have a 2019 Jeep Grand Cherokee and I'm experiencing jerking "
            "when shifting gears, especially between 2nd and 3rd. "
            "VIN: 1C4RJFAG4KC789012. Current mileage: 91,000 km."
        ),
    },
    {
        "sender": "ahmed.benali@hotmail.com",
        "subject": "Fiat 500 – Air conditioning not working",
        "body": (
            "Salam, my Fiat 500 2023 air conditioning stopped working last week. "
            "The fan blows but no cold air comes out. "
            "VIN: ZFABF1JA8P4098765. Around 12,000 km on the odometer."
        ),
    },
]


def seed():
    print("Seeding 5 example emails...\n")
    for i, email in enumerate(EMAILS, 1):
        try:
            resp = requests.post(f"{BASE}/webhook/email", json=email, timeout=30)
            resp.raise_for_status()
            ticket = resp.json().get("ticket", {})
            print(f"[{i}/5] ✅  {email['subject'][:40]:<40}  → ticket {ticket.get('id', '?')}")
        except requests.RequestException as e:
            print(f"[{i}/5] ❌  {email['subject'][:40]:<40}  error: {e}")

    print("\nDone! Refresh the Customer Portal to see the emails in the live inbox.")


if __name__ == "__main__":
    seed()
