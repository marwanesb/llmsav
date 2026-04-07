from typing import Optional, Dict, Any
from .client import ServiceNowClient
from .models import TicketCreate, TicketUpdate, TicketResponse

class TicketManager:
    """
    Gestionnaire pour les opérations CRUD sur les tickets ServiceNow (table 'incident').
    """

    def __init__(self):
        """Initialise le gestionnaire avec un client ServiceNow."""
        self.client = ServiceNowClient()
        self.table = "incident"

    def create_ticket(self, short_desc: str, description: str, urgency: Optional[str] = None, category: Optional[str] = None) -> str:
        """
        Crée un nouveau ticket (incident) dans ServiceNow.
        
        Args:
            short_desc: Le résumé du ticket.
            description: La description détaillée.
            urgency: Le niveau d'urgence.
            category: La catégorie correspondante.
            
        Returns:
            Le sys_id du ticket créé.
        """
        ticket_data = TicketCreate(
            short_description=short_desc,
            description=description,
            urgency=urgency,
            category=category
        )
        # Exclure les valeurs non fournies pour l'API ServiceNow
        payload = {k: v for k, v in ticket_data.model_dump().items() if v is not None}
        
        response = self.client.post(self.table, data=payload)
        return response.get("result", {}).get("sys_id", "")

    def get_ticket(self, ticket_id: str) -> TicketResponse:
        """
        Récupère les détails d'un ticket spécifique par son sys_id.
        
        Args:
            ticket_id: Le sys_id du ticket.
            
        Returns:
            Un objet TicketResponse contenant les informations du ticket.
        """
        response = self.client.get(f"{self.table}/{ticket_id}")
        result = response.get("result", {})
        return TicketResponse(**result)

    def update_ticket(self, ticket_id: str, updates: Dict[str, Any]) -> Dict[str, Any]:
        """
        Met à jour les informations d'un ticket existant.
        
        Args:
            ticket_id: Le sys_id du ticket.
            updates: Dictionnaire contenant les champs à mettre à jour.
            
        Returns:
            Les données résultantes après mise à jour.
        """
        ticket_update = TicketUpdate(**updates)
        payload = {k: v for k, v in ticket_update.model_dump().items() if v is not None}
        
        response = self.client.patch(self.table, ticket_id, data=payload)
        return response.get("result", {})

    def close_ticket(self, ticket_id: str, resolution_notes: str) -> Dict[str, Any]:
        """
        Ferme un ticket en positionnant son état à 6 (Resolved) avec des notes de résolution.
        
        Args:
            ticket_id: Le sys_id du ticket.
            resolution_notes: Notes expliquant la résolution.
            
        Returns:
            Les données résultantes après mise à jour.
        """
        updates = {
            "state": 6,
            "close_notes": resolution_notes
        }
        return self.update_ticket(ticket_id, updates)
