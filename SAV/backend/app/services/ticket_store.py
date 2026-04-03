import json
import os
from typing import List, Dict, Any, Optional
from datetime import datetime
import uuid

TICKETS_FILE = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(__file__))), "data", "email_tickets.json")

class TicketStore:
    def __init__(self):
        os.makedirs(os.path.dirname(TICKETS_FILE), exist_ok=True)
        if not os.path.exists(TICKETS_FILE):
            with open(TICKETS_FILE, 'w') as f:
                json.dump([], f)

    def get_all(self) -> List[Dict[str, Any]]:
        try:
            with open(TICKETS_FILE, 'r') as f:
                return json.load(f)
        except (json.JSONDecodeError, FileNotFoundError):
            return []

    def add(self, ticket: Dict[str, Any]) -> Dict[str, Any]:
        tickets = self.get_all()
        new_ticket = {
            "id": f"email-{str(uuid.uuid4())[:8]}",
            "submittedAt": datetime.now().isoformat(),
            **ticket
        }
        tickets.insert(0, new_ticket)
        with open(TICKETS_FILE, 'w') as f:
            json.dump(tickets, f, indent=2)
        return new_ticket

    def update(self, ticket_id: str, updates: Dict[str, Any]) -> Optional[Dict[str, Any]]:
        tickets = self.get_all()
        for i, t in enumerate(tickets):
            if t["id"] == ticket_id:
                tickets[i].update(updates)
                with open(TICKETS_FILE, 'w') as f:
                    json.dump(tickets, f, indent=2)
                return tickets[i]
        return None

    def delete(self, ticket_id: str) -> bool:
        tickets = self.get_all()
        initial_len = len(tickets)
        tickets = [t for t in tickets if t["id"] != ticket_id]
        if len(tickets) < initial_len:
            with open(TICKETS_FILE, 'w') as f:
                json.dump(tickets, f, indent=2)
            return True
        return False

    def clear(self):
        with open(TICKETS_FILE, 'w') as f:
            json.dump([], f)

_store = None

def get_ticket_store() -> TicketStore:
    global _store
    if _store is None:
        _store = TicketStore()
    return _store
