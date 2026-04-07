from pydantic import BaseModel, Field
from typing import Optional

class TicketCreate(BaseModel):
    """Modèle Pydantic pour la création d'un ticket ServiceNow."""
    short_description: str = Field(..., description="Résumé du ticket")
    description: str = Field(..., description="Description détaillée du problème")
    urgency: Optional[str] = Field(None, description="Niveau d'urgence du ticket (ex: '1', '2', '3')")
    category: Optional[str] = Field(None, description="Catégorie du ticket (ex: 'software', 'hardware')")

class TicketUpdate(BaseModel):
    """Modèle Pydantic pour la mise à jour d'un ticket ServiceNow."""
    short_description: Optional[str] = None
    description: Optional[str] = None
    state: Optional[int] = Field(None, description="État du ticket (ex: 6 pour résolu/fermé)")
    close_notes: Optional[str] = Field(None, description="Notes de résolution si le ticket est fermé")
    work_notes: Optional[str] = Field(None, description="Notes de travail internes")

class TicketResponse(BaseModel):
    """Modèle Pydantic représentant la réponse d'un ticket ServiceNow."""
    sys_id: str
    number: Optional[str] = None
    short_description: Optional[str] = None
    state: Optional[str] = None
    sys_created_on: Optional[str] = None
