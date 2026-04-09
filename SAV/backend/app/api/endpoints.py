import tempfile
import os
import base64
import logging
import json
import uuid
import imaplib
import smtplib
import email as email_lib
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText
from datetime import datetime, timezone, timedelta, date
import smtplib
from datetime import datetime, timezone, timedelta
from typing import Any, Optional
from pydantic import BaseModel
from email.message import EmailMessage
from dotenv import load_dotenv
from io import BytesIO

load_dotenv()
from fastapi import APIRouter, HTTPException, UploadFile, File, Depends, WebSocket, WebSocketDisconnect, Query
from fastapi.responses import StreamingResponse

from app.schemas.domain import (
    ProcessRequest, ProcessResponse, ExtractedCaseContext, 
    IngestDocumentResponse, MatchResult
)
from app.services.rag.agent5_retrieval import get_agent5_retrieval
from app.agents.agent5_matching import get_agent5_matching
from app.services.business_rules.safeguards import Safeguards
from app.services.response.generator import get_response_generator
from app.services.ingestion.pipeline import get_ingestion_pipeline
from app.services.vectorstore.chroma_store import get_vector_store
from app.services.storage.minio_client import get_minio_client
from app.services.llm.provider import get_llm_provider
from app.services.lang.detector import detect_language
from app.services.analytics import AnalyticsService
from app.services.ticket_store import get_ticket_store
from sqlalchemy.orm import Session
from app.core.database import get_db
from app.models import TicketTrace
from app.agents.agent1_reception import Agent1Request, Agent1Response, parse_email
from app.schemas.ocr import OCRProcessRequest, Base64ImageProcessRequest
from app.agents.agent2_vision import run_agent2, VisionOutput
from app.agents.agent7_relance import run_agent_followup

try:
    from openpyxl import Workbook
    from openpyxl.styles import Font, Alignment, PatternFill, Border, Side
except ImportError:
    Workbook = None
    Font = None
    Alignment = None
    PatternFill = None
    Border = None
    Side = None


router = APIRouter()
logger = logging.getLogger(__name__)

UPLOAD_DIR = "uploads"
os.makedirs(UPLOAD_DIR, exist_ok=True)

EMAIL_ADDRESS = os.getenv("EMAIL_ADDRESS")
EMAIL_PASSWORD = os.getenv("EMAIL_PASSWORD")
IMAP_HOST = os.getenv("IMAP_HOST", "imap.zoho.com")
IMAP_PORT = int(os.getenv("IMAP_PORT", "993"))
SMTP_HOST = os.getenv("SMTP_HOST", "smtp.zoho.com")
SMTP_PORT = int(os.getenv("SMTP_PORT", "587"))


# Shared mailbox state used by polling/webhook flows.
latest_email_store: dict[str, Any] = {"data": None}
_email_settings: dict[str, str] = {
    "email": os.getenv("EMAIL_ADDRESS", "")
}



class ExtendedProcessRequest(ProcessRequest):
    image_data: Optional[str] = None


class SetupDomainRequest(BaseModel):
    domain: Optional[str] = None
    sector: Optional[str] = None
    company_name: Optional[str] = None
    metadata: Optional[dict[str, Any]] = None


# Lightweight in-memory workspace registry for onboarding flows.
_WORKSPACE_SETUP: dict[str, dict[str, Any]] = {}


@router.post("/setup/domain")
def setup_domain(payload: SetupDomainRequest):
    workspace_id = str(uuid.uuid4())
    setup_data = payload.model_dump(exclude_none=True)
    setup_data["created_at"] = datetime.now(timezone.utc).isoformat()
    _WORKSPACE_SETUP[workspace_id] = setup_data

    # Include common key variants for compatibility with external frontends.
    return {
        "success": True,
        "workspace_id": workspace_id,
        "workspaceId": workspace_id,
        "id": workspace_id,
        "message": "Domain setup saved",
    }


@router.get("/latest-email")
def get_latest_email():
    try:
        mail = imaplib.IMAP4_SSL(IMAP_HOST, IMAP_PORT)
        mail.login(EMAIL_ADDRESS, EMAIL_PASSWORD)
        mail.select("inbox")

        status, messages = mail.search(None, "ALL")
        email_ids = messages[0].split()

        if not email_ids:
            return {"found": False}

        last_id = email_ids[-1]
        res, msg_data = mail.fetch(last_id, "(RFC822)")
        msg = email_lib.message_from_bytes(msg_data[0][1])

        body = ""
        attachments = []
        if msg.is_multipart():
            for part in msg.walk():
                content_type = part.get_content_type()
                if content_type == "text/plain":
                    payload = part.get_payload(decode=True)
                    if payload:
                        body += payload.decode("utf-8", errors="replace")
                elif part.get_filename() and content_type.startswith("image/"):
                    filename = part.get_filename()
                    payload = part.get_payload(decode=True)
                    if payload:
                        b64_data = base64.b64encode(payload).decode("utf-8")
                        attachments.append({
                            "filename": filename,
                            "data": f"data:{content_type};base64,{b64_data}"
                        })
        else:
            payload = msg.get_payload(decode=True)
            if payload:
                body = payload.decode("utf-8", errors="replace")

        date_str = msg.get("Date")
        submitted_at = datetime.now(timezone.utc).isoformat()
        if date_str:
            try:
                from email.utils import parsedate_to_datetime
                dt = parsedate_to_datetime(date_str)
                submitted_at = dt.isoformat()
            except:
                pass

        mail.logout()

        return {
            "found": True,
            "id": msg.get("Message-ID", str(uuid.uuid4())),
            "from": msg.get("From"),
            "subject": msg.get("Subject"),
            "body": body,
            "submitted_at": submitted_at,
            "attachments": attachments
        }
    except Exception as e:
        logger.error(f"IMAP error: {e}")
        return {"found": False, "error": str(e)}


class ConnectionManager:
    def __init__(self):
        self.active_connections: list[WebSocket] = []

    async def connect(self, websocket: WebSocket):
        await websocket.accept()
        self.active_connections.append(websocket)

    def disconnect(self, websocket: WebSocket):
        if websocket in self.active_connections:
            self.active_connections.remove(websocket)

    async def broadcast(self, message: dict):
        for connection in self.active_connections:
            try:
                await connection.send_json(message)
            except Exception:
                pass


ws_manager = ConnectionManager()


class EmailSettingsRequest(BaseModel):
    email: str


class WebhookEmailRequest(BaseModel):
    sender: str
    subject: str
    body: str


class SendEmailRequest(BaseModel):
    to_email: str
    subject: str
    body: str


@router.get("/settings/email")
def get_email_settings() -> dict[str, str]:
    return {"email": _email_settings.get("email", "")}


@router.post("/settings/email")
def update_email_settings(payload: EmailSettingsRequest) -> dict[str, Any]:
    _email_settings["email"] = payload.email.strip()
    return {"success": True, "email": _email_settings["email"]}


@router.post("/webhook/email")
async def receive_webhook_email(payload: WebhookEmailRequest) -> dict[str, Any]:
    parsed = parse_email(Agent1Request(text=payload.body))
    parsed_data = parsed.model_dump() if hasattr(parsed, "model_dump") else parsed.dict()

    ticket = {
        "customerName": payload.sender,
        "subject": payload.subject,
        "customer_message": payload.body,
        "vin": parsed_data.get("vin", ""),
        "model": parsed_data.get("vehicle_model", ""),
        "mileage": parsed_data.get("mileage", ""),
        "language": parsed_data.get("language", ""),
        "category": parsed_data.get("category", "other"),
        "status": "pending",
    }

    created = get_ticket_store().add(ticket)
    latest_email_store["data"] = created
    await ws_manager.broadcast({"type": "new_email", "payload": created})
    return {"success": True, "ticket": created}


@router.post("/emails/send")
def send_email(payload: SendEmailRequest) -> dict[str, Any]:
    sender_email = os.getenv("EMAIL_ADDRESS", "").strip()
    sender_password = os.getenv("EMAIL_PASSWORD", "").strip()

    if not sender_email or not sender_password:
        raise HTTPException(
            status_code=400,
            detail="EMAIL_ADDRESS and EMAIL_PASSWORD must be configured to send emails",
        )

    message = EmailMessage()
    message["From"] = sender_email
    message["To"] = payload.to_email
    message["Subject"] = payload.subject
    message.set_content(payload.body)

    try:
        with smtplib.SMTP(SMTP_HOST, SMTP_PORT, timeout=20) as server:
            server.ehlo()
            if SMTP_PORT == 587:
                server.starttls()
                server.ehlo()
            server.login(sender_email, sender_password)
            server.send_message(message)
        return {"success": True}
    except Exception as e:
        logger.error(f"SMTP send failed: {e}")
        raise HTTPException(status_code=500, detail=f"Failed to send email: {e}")


@router.websocket("/ws/notifications")
async def websocket_endpoint(websocket: WebSocket):
    await ws_manager.connect(websocket)
    try:
        while True:
            await websocket.receive_text()
    except WebSocketDisconnect:
        ws_manager.disconnect(websocket)


class ApproveTicketRequest(BaseModel):
    id: str
    sender: str
    subject: str
    customer_message: str
    vin: str = ""
    model: str = ""
    mileage: str = ""
    language: str = ""
    category: str = ""
    attachments: list = []


@router.post("/tickets/approve")
async def approve_ticket(req: ApproveTicketRequest, db: Session = Depends(get_db)):
    existing = db.query(TicketTrace).filter(TicketTrace.email_id == req.id).first()

    extracted_data = {
        "raw_message": req.customer_message,
        "from": req.sender,
        "subject": req.subject,
        "vin": req.vin,
        "model": req.model,
        "mileage": req.mileage,
        "language": req.language,
        "category": req.category,
        "attachments": req.attachments
    }

    if existing:
        existing.status = "pending"
        existing.vin = req.vin
        existing.language = req.language
        existing.classification = req.category
        existing.extracted_entities = extracted_data
        db.commit()
    else:
        new_ticket = TicketTrace(
            email_id=req.id,
            status="pending",
            created_at=datetime.utcnow(),
            vin=req.vin,
            language=req.language,
            classification=req.category,
            extracted_entities=extracted_data
        )
        db.add(new_ticket)
        db.commit()

    await ws_manager.broadcast({"type": "refresh_tickets"})
    return {"success": True}


def save_base64_image(base64_str: str, filename: str) -> Optional[str]:
    if not base64_str:
        return None
    try:
        if "," in base64_str:
            base64_str = base64_str.split(",", 1)[1]
        file_path = os.path.join(UPLOAD_DIR, filename)
        with open(file_path, "wb") as f:
            f.write(base64.b64decode(base64_str))
        return f"/uploads/{filename}"
    except Exception as e:
        logger.error(f"Failed to save image {filename}: {e}")
        return None


@router.get("/health")
def health_check() -> Any:
    settings_ok = True
    try:
        from app.core.config import get_settings
        get_settings()
    except Exception:
        settings_ok = False

    return {
        "status": "online",
        "service": "agent-5-oussama",
        "gemini_configured": settings_ok
    }


@router.get("/tickets")
def get_all_tickets(db: Session = Depends(get_db)):
    """Fetches tickets for the React Admin Panel"""
    tickets = db.query(TicketTrace).all()

    response_data = []
    for t in tickets:
        entities = t.extracted_entities or {}
        # Try to parse generated_response if it's stored as a JSON string or dict
        ai_result = None
        if t.generated_response:
            try:
                ai_result = json.loads(t.generated_response)
            except:
                ai_result = t.generated_response

        customer_name = entities.get("from", entities.get("sender", entities.get("customerName")))
        customer_msg = entities.get("raw_message", entities.get("customer_message", ""))
        
        # Filter out "ghost" tickets (no name, error status, or no content)
        if not customer_name and (t.status == "error" or not customer_msg):
            continue

        response_data.append({
            "id": t.email_id,
            "customerName": customer_name or "Unknown Sender",
            "subject": entities.get("subject", "Support Request"),
            "customer_message": customer_msg,
            "status": t.status or "pending",
            "submittedAt": (t.created_at.astimezone(timezone.utc).isoformat().replace("+00:00", "Z")) if t.created_at else (datetime.now(timezone.utc).isoformat().replace("+00:00", "Z")),
            "vin": t.vin or entities.get("vin", ""),
            "model": entities.get("model", ""),
            "mileage": entities.get("mileage", ""),
            "language": t.language or entities.get("language", ""),
            "category": t.classification or entities.get("category", ""),
            "attachments": entities.get("attachments", []),
            "aiResult": ai_result
        })

    return sorted(response_data, key=lambda x: x["submittedAt"], reverse=True)


@router.post("/tickets/{id}")
async def update_ticket(id: str, updates: dict, db: Session = Depends(get_db)):
    ticket = db.query(TicketTrace).filter(TicketTrace.email_id == id).first()
    if not ticket:
        raise HTTPException(status_code=404, detail="Ticket not found")
    
    if "status" in updates:
        ticket.status = updates["status"]
    if "aiResult" in updates:
        ticket.generated_response = json.dumps(updates["aiResult"])
    if "language" in updates:
        ticket.language = updates["language"]
    
    db.commit()
    return {"success": True}


@router.delete("/tickets/{id}")
async def delete_ticket(id: str, db: Session = Depends(get_db)):
    ticket = db.query(TicketTrace).filter(TicketTrace.email_id == id).first()
    if not ticket:
        raise HTTPException(status_code=404, detail="Ticket not found")
    
    db.delete(ticket)
    db.commit()
    return {"success": True}


@router.post("/tickets/clear")
async def clear_tickets(db: Session = Depends(get_db)):
    db.query(TicketTrace).delete()
    db.commit()
    return {"success": True}


@router.post("/ingest", response_model=IngestDocumentResponse)
async def ingest_document(file: UploadFile = File(...)):
    """Ingest a file into the knowledge base vector store"""
    pipe = get_ingestion_pipeline()
    tmp_path = None
    try:
        with tempfile.NamedTemporaryFile(delete=False, suffix=f".{file.filename.split('.')[-1]}") as tmp:
            tmp.write(await file.read())
            tmp_path = tmp.name

        chunks_indexed = pipe.ingest_file(tmp_path, metadata={"filename": file.filename})
        return IngestDocumentResponse(
            success=True,
            chunks_indexed=chunks_indexed,
            source_id=file.filename
        )
    except Exception as e:
        logger.error(f"Ingestion error: {e}")
        return IngestDocumentResponse(success=False, chunks_indexed=0, source_id=file.filename, errors=str(e))
    finally:
        if tmp_path and os.path.exists(tmp_path):
            os.unlink(tmp_path)


@router.post("/search")
def search(query: str, top_k: int = 5):
    """Raw vector DB search endpoint for testing explorer"""
    kb = get_vector_store()
    results = kb.search(query, top_k=top_k)
    return {"results": [r.dict() for r in results]}


@router.post("/submit")
async def submit_ticket_user(request: ExtendedProcessRequest, db: Session = Depends(get_db)):
    """Store a ticket directly in the DB from the user portal without running the LLM pipeline"""
    interaction_id = str(uuid.uuid4())

    extracted_entities = {
        "raw_message": request.customer_message,
        "model": request.model,
        "mileage": request.mileage,
        "vin": request.vin,
        "language": request.language_override,
        "category": request.category,
        "from": "Customer (Portal)",
        "subject": "Portal Support Request"
    }

    if request.image_data:
        image_path = save_base64_image(request.image_data, f"{interaction_id}.png")
        if image_path:
            extracted_entities["images"] = [image_path]

    ticket_trace = TicketTrace(
        email_id=interaction_id,
        classification=request.category if request.category else "SAV",
        vin=request.vin,
        language=request.language_override,
        extracted_entities=extracted_entities,
        status="pending"
    )
    db.add(ticket_trace)
    db.commit()
    await ws_manager.broadcast({"type": "refresh_tickets"})

    return {"success": True, "ticket_id": interaction_id, "message": "Ticket stored successfully in DB"}


@router.post("/process", response_model=ProcessResponse)
def process_ticket(request: ExtendedProcessRequest, db: Session = Depends(get_db)):
    """End-to-End Pipeline for Agent 5"""
    print(f"DEBUG: Processing ticket for message: {request.customer_message[:20]}...")
    try:
        llm = get_llm_provider()
        extraction_prompt = f"""Extract context from this SAV ticket. Output pure JSON format (NO backticks).
        Message: '{request.customer_message}'
        JSON SCHEMA:
        {{
            "issue_summary": "Short 1 sentence summary", 
            "urgency": "low/medium/high", 
            "key_entities": {{
                "vin": "vin if present (validate format)", 
                "model": "vehicle model", 
                "mileage": "mileage as number if found",
                "year": "manufacturing year if found"
            }}
        }}"""

        context_str = llm.generate_draft(extraction_prompt)
        extracted_json: dict = {}
        try:
            extracted_json = json.loads(context_str)
        except json.JSONDecodeError:
            extracted_json = {"issue_summary": request.customer_message[:50], "urgency": "medium", "key_entities": {}}

        key_ents = extracted_json.get("key_entities")
        if not isinstance(key_ents, dict):
            key_ents = {}

        if request.vin: key_ents["vin"] = request.vin
        if request.model: key_ents["model"] = request.model

        extracted_json["key_entities"] = key_ents

        detected_lang = request.language_override or detect_language(request.customer_message)
        context = ExtractedCaseContext(
            detected_language=detected_lang,
            issue_summary=extracted_json.get("issue_summary", ""),
            urgency=extracted_json.get("urgency", "medium"),
            key_entities=extracted_json.get("key_entities", {})
        )

        agent5 = get_agent5_retrieval()
        match_result = agent5.process_matching(context, request.customer_message)

        mode = Safeguards.determine_response_mode(match_result, context)

        generator = get_response_generator()
        reply = generator.generate(request.customer_message, context, match_result, mode, request.language_override)

        agent7_res = None
        if mode == "follow_up_request":
            try:
                # 1. Determine what's actually missing
                missing_fields = []
                vin = context.key_entities.get("vin")
                if not vin or str(vin).strip().lower() in ["", "none", "null", "undefined"]:
                    missing_fields.append("vin")
                
                model = context.key_entities.get("model")
                if not model or str(model).strip().lower() in ["", "none", "null", "undefined"]:
                    missing_fields.append("modele") # Frontend/Agent 7 expects 'modele' internally

                # 2. Mock Agent 1/2 outputs for Agent 7
                a1_mock = {"langue_detectee": context.detected_language}
                a2_mock = {
                    "extracted_candidates": context.key_entities,
                    "confidence_scores": {k: 0.9 for k in context.key_entities.keys()},
                    "image_description": "the provided ticket details"
                }
                # 3. Agent 4 output based on calculated missing fields
                a4_mock = {
                    "missing_fields": missing_fields,
                    "validation_details": {k: ("MISSING" if k in missing_fields else "VALID") for k in ["vin", "modele", "kilometrage"]}
                }
                
                agent7_res = run_agent_followup(
                    agent_1_output=a1_mock,
                    agent_2_output=a2_mock,
                    agent_4_output=a4_mock,
                    num_tentative=1
                )
            except Exception as e:
                logger.error(f"Agent 7 Relance error: {e}")

        response_payload = {
            "detected_language": context.detected_language,
            "normalized_context": context,
            "match_result": match_result,
            "response_draft": reply,
            "status_path_taken": mode,
            "agent7_result": agent7_res
        }

        if request.image_data:
            interaction_id = str(uuid.uuid4())
            image_path = save_base64_image(request.image_data, f"{interaction_id}.png")
            if image_path:
                context.key_entities["images"] = [image_path]

        return response_payload
    except Exception as e:
        logger.error(f"Process error: {str(e)}", exc_info=True)
        raise HTTPException(status_code=500, detail=str(e))


class SendReplyRequest(BaseModel):
    to_email: str
    subject: str
    body: str


@router.post("/send-reply")
def send_reply(request: SendReplyRequest):
    """Send the AI-generated reply to the customer by email via SMTP."""
    if not EMAIL_ADDRESS or not EMAIL_PASSWORD:
        raise HTTPException(status_code=500, detail="SMTP credentials not configured. Check EMAIL_ADDRESS and EMAIL_PASSWORD in .env")

    try:
        msg = MIMEMultipart("alternative")
        msg["Subject"] = request.subject
        msg["From"] = EMAIL_ADDRESS
        msg["To"] = request.to_email

        # Plain text body
        plain_part = MIMEText(request.body, "plain", "utf-8")
        msg.attach(plain_part)

        with smtplib.SMTP(SMTP_HOST, SMTP_PORT) as server:
            server.ehlo()
            server.starttls()
            server.login(EMAIL_ADDRESS, EMAIL_PASSWORD)
            server.sendmail(EMAIL_ADDRESS, request.to_email, msg.as_string())

        logger.info(f"Reply sent successfully to {request.to_email}")
        return {"success": True, "message": f"Reply sent to {request.to_email}"}
    except Exception as e:
        logger.error(f"Failed to send reply email: {e}", exc_info=True)
        raise HTTPException(status_code=500, detail=f"Failed to send email: {str(e)}")



@router.post("/match", response_model=MatchResult)
def match_ticket(request: ProcessRequest):
    """
    Dedicated Agent-5 similarity matching endpoint.
    Run semantic search against the knowledge base and return a MatchResult
    with confidence scores and top retrieved chunks — without generating a
    full AI reply. Useful for testing / debugging the matching pipeline.
    """
    try:
        llm = get_llm_provider()
        extraction_prompt = f"""Extract context from this SAV ticket. Output pure JSON format (NO backticks).
        Message: '{request.customer_message}'
        JSON SCHEMA:
        {{
            "issue_summary": "Short 1 sentence summary",
            "urgency": "low/medium/high",
            "key_entities": {{
                "vin": "vin if present",
                "model": "vehicle model",
                "mileage": "mileage as number if found",
                "year": "manufacturing year if found"
            }}
        }}"""

        context_str = llm.generate_draft(extraction_prompt)
        extracted_json: dict = {}
        try:
            extracted_json = json.loads(context_str)
        except json.JSONDecodeError:
            extracted_json = {"issue_summary": request.customer_message[:50], "urgency": "medium", "key_entities": {}}

        key_ents = extracted_json.get("key_entities")
        if not isinstance(key_ents, dict):
            key_ents = {}
        if request.vin:
            key_ents["vin"] = request.vin
        if request.model:
            key_ents["model"] = request.model
        extracted_json["key_entities"] = key_ents

        detected_lang = request.language_override or detect_language(request.customer_message)
        context = ExtractedCaseContext(
            detected_language=detected_lang,
            issue_summary=extracted_json.get("issue_summary", ""),
            urgency=extracted_json.get("urgency", "medium"),
            key_entities=extracted_json.get("key_entities", {}),
        )

        agent5 = get_agent5_matching()
        match_result = agent5.match(context, request.customer_message)

        return match_result
    except Exception as e:
        logger.error(f"Match error: {str(e)}", exc_info=True)
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/agent1/analyze", response_model=Agent1Response)
def agent1_analyze_email(request: Agent1Request):
    """Agent 1: Detect language, extract parameters (VIN, Model, Mileage), and clean content."""
    try:
        return parse_email(request)
    except Exception as e:
        logger.error(f"Agent 1 Parsing Error: {e}", exc_info=True)
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/agent2/analyze") # Renamed to match frontend call
def analyze_base64_image_with_agent2(request: Base64ImageProcessRequest):
    """
    Receives a base64 encoded image, runs Agent 2 OCR, and returns the VisionOutput.
    Does not store the image in MinIO.
    """
    tmp_path = None
    try:
        # Decode base64 image
        # Handle potential data URI prefix (e.g., "data:image/png;base64,")
        header, encoded = request.base64_image.split(",", 1) if "," in request.base64_image else ("", request.base64_image)
        image_bytes = base64.b64decode(encoded)

        # Save to a temporary file
        ext = os.path.splitext(request.filename)[1] or ".jpg" # Default to .jpg if no extension
        with tempfile.NamedTemporaryFile(delete=False, suffix=ext) as tmp:
            tmp.write(image_bytes)
            tmp_path = tmp.name
        
        logger.info(f"Received base64 image for Agent 2: {request.filename}, temp path: {tmp_path}")
        result = run_agent2(tmp_path)
        logger.info(f"Agent 2 analysis complete for {request.filename}")
        return result.model_dump()

    except Exception as e:
        logger.error(f"Agent 2 base64 image processing error for {request.filename}: {e}", exc_info=True)
        raise HTTPException(status_code=500, detail=f"Agent 2 processing failed: {e}")
    finally:
        if tmp_path and os.path.exists(tmp_path):
            os.unlink(tmp_path) # Clean up the temporary file

@router.post("/ocr/process")
def process_ocr_from_minio(request: OCRProcessRequest):
    """
    Download an image from MinIO, run Agent 2 OCR, return JSON result,
    and save result JSON back to MinIO under agent2-results/.
    """
    tmp_path = None
    try:
        minio_client = get_minio_client()

        image_bytes = minio_client.download_file(
            object_name=request.object_name,
            bucket_name=request.bucket_name
        )

        ext = os.path.splitext(request.object_name)[1] or ".jpg"
        with tempfile.NamedTemporaryFile(delete=False, suffix=ext) as tmp:
            tmp.write(image_bytes)
            tmp_path = tmp.name

        result = run_agent2(tmp_path)

        result_name = f"agent2-results/{os.path.splitext(os.path.basename(request.object_name))[0]}_result.json"
        minio_client.save_json(result_name, result.model_dump())

        return result.model_dump()

    except Exception as e:
        logger.error(f"OCR process error: {e}", exc_info=True)
        raise HTTPException(status_code=500, detail=str(e))
    finally:
        if tmp_path and os.path.exists(tmp_path):
            os.unlink(tmp_path)


@router.get("/export/emails")
def export_emails(
    date_from: Optional[str] = Query(None, description="Start date in YYYY-MM-DD format"),
    date_to: Optional[str] = Query(None, description="End date in YYYY-MM-DD format"),
    scope: str = Query("all", description="Export scope: all or current"),
    ticket_id: Optional[str] = Query(None, description="Ticket ID to export when scope=current"),
    db: Session = Depends(get_db)
):
    """
    Export processed email data to Excel format with optional date filtering and scope.
    Returns a .xlsx file containing ticket traces with required fields.
    """
    if Workbook is None:
        raise HTTPException(status_code=500, detail="openpyxl not installed")

    try:
        if scope not in {"all", "current"}:
            raise HTTPException(status_code=400, detail="scope must be 'all' or 'current'")

        # Build query with optional scope and date filters
        query = db.query(TicketTrace)
        
        if scope == "current":
            if not ticket_id:
                raise HTTPException(status_code=400, detail="ticket_id is required when scope=current")
            query = query.filter(TicketTrace.email_id == ticket_id)

        if date_from:
            try:
                from_date = datetime.fromisoformat(date_from).replace(tzinfo=timezone.utc)
            except ValueError:
                raise HTTPException(status_code=400, detail="date_from must be in YYYY-MM-DD format")
            query = query.filter(TicketTrace.created_at >= from_date)
        
        if date_to:
            try:
                end_date = datetime.fromisoformat(date_to).replace(tzinfo=timezone.utc)
            except ValueError:
                raise HTTPException(status_code=400, detail="date_to must be in YYYY-MM-DD format")
            to_date = end_date + timedelta(days=1)
            query = query.filter(TicketTrace.created_at < to_date)
        
        tickets = query.all()
        
        # Create workbook
        wb = Workbook()
        ws = wb.active
        ws.title = "Email Tickets"
        
        # Define headers
        headers = [
            "email_id", "sender", "subject", "language", "VIN", 
            "classification", "entities extracted", "validation result", 
            "RAG score", "generated response", "status", "timestamps"
        ]
        
        # --- STYLING DEFINITIONS ---
        # Header: Light Blue background (#BDD7EE), Bold text
        header_fill = PatternFill(start_color="BDD7EE", end_color="BDD7EE", fill_type="solid")
        header_font = Font(bold=True, size=11)
        
        # Zebra: Light Grey background (#F2F2F2)
        zebra_fill = PatternFill(start_color="F2F2F2", end_color="F2F2F2", fill_type="solid")
        
        # Border: Thin black lines on all sides
        thin_side = Side(style='thin', color="000000")
        thin_border = Border(left=thin_side, right=thin_side, top=thin_side, bottom=thin_side)
        
        # Alignment: Top-aligned with text wrapping
        standard_alignment = Alignment(horizontal="left", vertical="top", wrap_text=True)
        number_alignment = Alignment(horizontal="right", vertical="top")

        # Style headers
        for col_num, header in enumerate(headers, 1):
            cell = ws.cell(row=1, column=col_num, value=header)
            cell.font = header_font
            cell.fill = header_fill
            cell.border = thin_border
            cell.alignment = Alignment(horizontal="center", vertical="center") # Centered headers for better look
        
        # Add data rows
        for row_num, ticket in enumerate(tickets, 2):
            entities = ticket.extracted_entities or {}
            sender = entities.get("from", entities.get("sender", entities.get("customerName", "")))
            subject = entities.get("subject", "")
            entities_str = json.dumps(ticket.extracted_entities, ensure_ascii=False, indent=2) if ticket.extracted_entities else ""
            validation_str = json.dumps(ticket.validation_result, ensure_ascii=False, indent=2) if ticket.validation_result else ""
            
            response_str = ""
            if ticket.generated_response:
                try:
                    response_data = json.loads(ticket.generated_response)
                    if isinstance(response_data, dict) and "response_text" in response_data:
                        response_str = response_data["response_text"]
                    else:
                        response_str = json.dumps(response_data, ensure_ascii=False, indent=2)
                except Exception:
                    response_str = ticket.generated_response

            timestamp_str = ""
            if ticket.created_at:
                timestamp_str = ticket.created_at.astimezone(timezone.utc).isoformat().replace("+00:00", "Z")

            # Finalize row_data
            row_data = [
                ticket.email_id,
                sender,
                subject,
                ticket.language or "",
                ticket.vin or "",
                ticket.classification or "",
                entities_str,
                validation_str,
                ticket.rag_score if ticket.rag_score is not None else "",
                response_str,
                ticket.status or "",
                timestamp_str
            ]
            
            # Apply styling to each cell in the row
            for col_num, value in enumerate(row_data, 1):
                cell = ws.cell(row=row_num, column=col_num, value=value)
                cell.border = thin_border
                
                # Alternate row coloring
                if row_num % 2 == 0:
                    cell.fill = zebra_fill
                
                # Apply alignment
                if isinstance(value, (int, float)):
                    cell.alignment = number_alignment
                else:
                    cell.alignment = standard_alignment
        
        # Set specific column widths for better readability
        column_widths = {
            1: 15, # email_id
            2: 25, # sender
            3: 30, # subject
            4: 10, # language
            5: 20, # VIN
            6: 15, # classification
            7: 40, # entities
            8: 40, # validation
            9: 10, # rag score
            10: 60, # response (wide for long text)
            11: 15, # status
            12: 25  # timestamps
        }
        
        for col_num, width in column_widths.items():
            column_letter = ws.cell(row=1, column=col_num).column_letter
            ws.column_dimensions[column_letter].width = width
        
        buffer = BytesIO()
        wb.save(buffer)
        buffer.seek(0)

        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        filename = f"email_tickets_export_{timestamp}.xlsx"

        return StreamingResponse(
            buffer,
            media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
            headers={"Content-Disposition": f"attachment; filename={filename}"}
        )
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Export error: {str(e)}", exc_info=True)
        raise HTTPException(status_code=500, detail=f"Export failed: {str(e)}")


# ──────────────────────────────────── ANALYTICS ENDPOINTS ────────────────────────────────────

@router.get("/analytics/summary")
def get_analytics_summary(
    days: int = Query(7, ge=1, le=365),
    db: Session = Depends(get_db)
):
    """
    Get KPI summary for the last N days.
    
    Query Parameters:
    - days: Number of days to include (default: 7, min: 1, max: 365)
    
    Returns:
    - total_emails_processed: Total emails processed in the period
    - automatic_processing_rate: % of emails auto-processed (target: ≥85%)
    - avg_response_latency: Average response time in seconds (target: <30s)
    - ocr_confidence_avg: Average OCR confidence score (target: >0.9)
    - escalation_rate: % of emails escalated
    - success_rate: % of successful processing
    - period_days: Number of days used in calculation
    """
    try:
        summary = AnalyticsService.get_kpi_summary(db, days)
        return {
            "status": "success",
            "data": summary,
            "timestamp": datetime.now(timezone.utc).isoformat()
        }
    except Exception as e:
        logger.error(f"Analytics summary error: {str(e)}", exc_info=True)
        raise HTTPException(status_code=500, detail=f"Analytics summary failed: {str(e)}")


@router.get("/analytics/metrics")
def get_analytics_metrics(
    start_date: str = Query(..., description="Start date in YYYY-MM-DD format"),
    end_date: str = Query(..., description="End date in YYYY-MM-DD format"),
    grouping: str = Query("daily", pattern="^(daily|weekly|monthly)$"),
    db: Session = Depends(get_db)
):
    """
    Get aggregated analytics metrics for a date range with specified grouping.
    
    Query Parameters:
    - start_date: Start date (YYYY-MM-DD)
    - end_date: End date (YYYY-MM-DD)
    - grouping: Time period grouping (daily, weekly, or monthly)
    
    Returns:
    - Array of metrics objects with aggregated data
    """
    try:
        # Parse dates
        try:
            start = datetime.strptime(start_date, "%Y-%m-%d").date()
            end = datetime.strptime(end_date, "%Y-%m-%d").date()
        except ValueError:
            raise HTTPException(status_code=400, detail="Dates must be in YYYY-MM-DD format")
        
        if start > end:
            raise HTTPException(status_code=400, detail="start_date must be before or equal to end_date")
        
        metrics = AnalyticsService.get_metrics_range(db, start, end, grouping)
        
        return {
            "status": "success",
            "data": metrics,
            "grouping": grouping,
            "date_range": {
                "start": start.isoformat(),
                "end": end.isoformat()
            },
            "count": len(metrics),
            "timestamp": datetime.now(timezone.utc).isoformat()
        }
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Analytics metrics error: {str(e)}", exc_info=True)
        raise HTTPException(status_code=500, detail=f"Analytics metrics failed: {str(e)}")


@router.get("/analytics/categories")
def get_category_breakdown(
    days: int = Query(7, ge=1, le=365),
    db: Session = Depends(get_db)
):
    """
    Get breakdown of tickets by incident category/classification.
    
    Query Parameters:
    - days: Number of days to include (default: 7)
    
    Returns:
    - Dict of category names with their ticket counts
    """
    try:
        categories = AnalyticsService.get_category_breakdown(db, days)
        
        # Sort by count (descending)
        sorted_categories = dict(sorted(
            categories.items(),
            key=lambda x: x[1],
            reverse=True
        ))
        
        return {
            "status": "success",
            "data": sorted_categories,
            "period_days": days,
            "total_categories": len(sorted_categories),
            "timestamp": datetime.now(timezone.utc).isoformat()
        }
    except Exception as e:
        logger.error(f"Category breakdown error: {str(e)}", exc_info=True)
        raise HTTPException(status_code=500, detail=f"Category breakdown failed: {str(e)}")
