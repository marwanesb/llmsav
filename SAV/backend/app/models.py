import uuid
from sqlalchemy import (
    Column, String, Float, Text, DateTime, JSON,
    Boolean, DECIMAL, Integer, Date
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


class DailyMetrics(Base):
    """
    Daily aggregated metrics for analytics dashboard.
    Records agent performance KPIs on a daily basis.
    """
    __tablename__ = "daily_metrics"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    metric_date = Column(Date, index=True, nullable=False, doc="Date of metrics")
    
    # Volume metrics
    total_emails_processed = Column(Integer, default=0, doc="Total emails processed this day")
    emails_successful = Column(Integer, default=0, doc="Emails processed successfully")
    emails_failed = Column(Integer, default=0, doc="Emails that failed processing")
    
    # Processing metrics
    automatic_processing_count = Column(Integer, default=0, doc="Emails auto-processed (no escalation)")
    escalated_count = Column(Integer, default=0, doc="Emails escalated for manual review")
    resync_count = Column(Integer, default=0, doc="Emails that required re-sync")
    
    # Latency metrics (in seconds)
    avg_response_latency = Column(Float, nullable=True, doc="Average response time in seconds")
    max_response_latency = Column(Float, nullable=True, doc="Max response time in seconds")
    min_response_latency = Column(Float, nullable=True, doc="Min response time in seconds")
    
    # Accuracy metrics
    ocr_confidence_avg = Column(Float, nullable=True, doc="Average OCR confidence score")
    classification_accuracy = Column(Float, nullable=True, doc="Classification accuracy %")
    
    # Category breakdown
    category_breakdown = Column(JSON, nullable=True, doc="JSON breakdown by incident type")
    language_breakdown = Column(JSON, nullable=True, doc="JSON breakdown by language")
    
    # Processing rate
    automatic_processing_rate = Column(Float, nullable=True, doc="% of emails auto-processed")
    
    # Timestamps
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now())

    def __repr__(self):
        return f"<DailyMetrics(metric_date={self.metric_date})>"


class HourlyMetrics(Base):
    """
    Hourly aggregated metrics for real-time analytics.
    """
    __tablename__ = "hourly_metrics"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    metric_hour = Column(DateTime(timezone=True), index=True, nullable=False, doc="Hour timestamp (truncated to hour)")
    
    # Volume metrics
    total_emails_processed = Column(Integer, default=0)
    emails_successful = Column(Integer, default=0)
    
    # Processing metrics
    automatic_processing_count = Column(Integer, default=0)
    escalated_count = Column(Integer, default=0)
    
    # Latency metrics (in seconds)
    avg_response_latency = Column(Float, nullable=True)
    
    # Accuracy metrics
    ocr_confidence_avg = Column(Float, nullable=True)
    
    created_at = Column(DateTime(timezone=True), server_default=func.now())

    def __repr__(self):
        return f"<HourlyMetrics(metric_hour={self.metric_hour})>"