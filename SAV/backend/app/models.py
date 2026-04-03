import uuid
from sqlalchemy import (
    Column, String, Float, Text, DateTime, JSON,
    Boolean, DECIMAL
)
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import declarative_base
from sqlalchemy.sql import func

# A single Base for all models to inherit from
Base = declarative_base()

class TicketTrace(Base):
    __tablename__ = "ticket_traces"

    # 📥 Agent 1: Reception
    email_id = Column(String, primary_key=True, index=True, doc="Unique ID of the incoming email")
    language = Column(String(10), nullable=True, doc="Detected language (e.g., 'fr', 'en')")
    
    # 🔍 Agent 2: OCR
    ocr_score = Column(Float, nullable=True, doc="Confidence score of the OCR extraction")
    
    # 🧠 Agent 3: Intent & Entity Extraction
    classification = Column(String(50), nullable=True, doc="Request type: SAV, Warranty, Info")
    vin = Column(String(17), index=True, nullable=True, doc="Vehicle Identification Number")
    extracted_entities = Column(JSON, nullable=True, doc="JSON containing model, mileage, issue summary")
    
    # ✅ Agent 4: Validation
    validation_result = Column(JSON, nullable=True, doc="JSON detailing validation status, missing_fields, errors")
    
    # 🗂️ Agent 5: Case Retrieval (RAG)
    rag_score = Column(Float, nullable=True, doc="Confidence score/similarity of the best matched case")
    
    # 💬 Agent 6 & 7: Response & Follow-up
    generated_response = Column(Text, nullable=True, doc="The final AI-generated response or follow-up draft")
    
    # 🎛️ Pipeline Status
    status = Column(String(50), default="received", index=True, doc="Current pipeline status: received, validated, follow_up, completed, escalated")
    
    # ⏱️ Timestamps
    created_at = Column(DateTime(timezone=True), server_default=func.now(), doc="Creation timestamp")
    updated_at = Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now(), doc="Last update timestamp")

    def __repr__(self):
        return f"<TicketTrace(email_id='{self.email_id}', status='{self.status}')>"

class SortiePrincipal(Base):
    __tablename__ = "sortie_principal"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    mail_brut = Column(Text, nullable=True)
    langue = Column(String(5), nullable=True)
    categorie = Column(String(100), index=True, nullable=True)
    mots_cles = Column(JSON, nullable=True)
    vin_detecte = Column(Boolean, default=False, index=True)
    vin_valeur = Column(String(17), nullable=True)
    vin_valide = Column(Boolean, default=False)
    vir_detecte = Column(Boolean, default=False)
    elements_manquants = Column(JSON, nullable=True)
    reponse_generee = Column(Text, nullable=True)
    relance_envoyee = Column(Boolean, default=False)
    reponse_client = Column(Boolean, default=False)
    actions_suggerees = Column(JSON, nullable=True)
    modele_estime = Column(String(100), nullable=True)
    categorie_vehicule = Column(String(20), nullable=True)
    score_confiance = Column(DECIMAL, nullable=True)
    date_reception = Column(DateTime(timezone=True), server_default=func.now())

    def __repr__(self):
        return f"<SortiePrincipal(id={self.id}, categorie='{self.categorie}')>"