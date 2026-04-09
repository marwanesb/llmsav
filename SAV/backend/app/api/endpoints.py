import tempfile
import os
import base64
import logging
import json
import uuid
import imaplib
import email as email_lib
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
    from openpyxl.styles import Font, Alignment
except ImportError:
    Workbook = None
    Font = None
    Alignment = None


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


def generate_html_email(subject: str, body: str, reference_id: Optional[str] = None) -> str:
    """Generate a professional HTML email template with DXC Technology branding."""
    # Format the body text with proper line breaks
    formatted_body = body.replace('\n', '<br>')
    
    html = f"""
    <!DOCTYPE html>
    <html lang="en">
    <head>
        <meta charset="UTF-8">
        <meta name="viewport" content="width=device-width, initial-scale=1.0">
        <title>{subject}</title>
        <style>
            body {{
                font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, 'Helvetica Neue', Arial, sans-serif;
                line-height: 1.6;
                color: #333;
                background-color: #f5f5f5;
                margin: 0;
                padding: 0;
            }}
            .container {{
                width: 100%;
                background-color: #f5f5f5;
                padding: 20px 0;
            }}
            .email-wrapper {{
                max-width: 600px;
                margin: 0 auto;
                background-color: #ffffff;
                border-radius: 12px;
                overflow: hidden;
                box-shadow: 0 4px 12px rgba(0, 0, 0, 0.08);
            }}
            .header {{
                background: linear-gradient(135deg, #6B46C1 0%, #7C3AED 50%, #8B5CF6 100%);
                padding: 40px 20px;
                text-align: center;
                display: flex;
                flex-direction: column;
                align-items: center;
                justify-content: center;
            }}
            .logo {{
                height: 60px;
                margin-bottom: 20px;
                display: flex;
                align-items: center;
                justify-content: center;
                width: 100%;
            }}
            .logo img {{
                height: 100%;
                width: auto;
                max-width: 200px;
                display: block;
            }}
            .company-name {{
                color: #ffffff;
                font-size: 16px;
                font-weight: 700;
                letter-spacing: 0.3px;
                margin: 15px 0 0 0;
                text-transform: uppercase;
                text-align: center;
            }}
            .content {{
                padding: 40px;
            }}
            .content h1 {{
                color: #6B46C1;
                font-size: 20px;
                margin: 0 0 20px 0;
                font-weight: 700;
                line-height: 1.4;
            }}
            .content p {{
                margin: 0 0 16px 0;
                color: #555;
                line-height: 1.8;
                font-size: 14px;
            }}
            .content p:last-child {{
                margin-bottom: 0;
            }}
            .footer {{
                background-color: #f8fafc;
                padding: 24px 20px;
                border-top: 1px solid #e2e8f0;
                font-size: 12px;
                color: #666;
                text-align: center;
            }}
            .footer-section {{
                margin-bottom: 8px;
                color: #555;
            }}
            .footer-section strong {{
                color: #6B46C1;
                font-weight: 600;
            }}
            .footer-section:last-child {{
                margin-bottom: 0;
            }}
            .footer-note {{
                color: #999;
                font-size: 11px;
                margin-top: 16px;
                padding-top: 16px;
                border-top: 1px solid #e2e8f0;
            }}
            a {{
                color: #6B46C1;
                text-decoration: none;
                font-weight: 500;
            }}
            a:hover {{
                text-decoration: underline;
            }}
        </style>
    </head>
    <body>
        <div class="container">
            <div class="email-wrapper">
                <div class="header">
                    <div class="logo">
                        <img src="https://upload.wikimedia.org/wikipedia/commons/thumb/6/6b/DXC-Logo-2025.svg/1280px-DXC-Logo-2025.svg.png" alt="DXC Technology">
                    </div>
                    <p class="company-name">ITSM Support</p>
                </div>
                
                <div class="content">
                    <h1>{subject}</h1>
                    <p>{formatted_body}</p>
                </div>
                
                <div class="footer">
                    <div class="footer-section">
                        <strong>DXC Technology ITSM Support</strong>
                    </div>
                    <div class="footer-section">
                        This response was assisted by our AI Agent Engine.
                    </div>
                    <div class="footer-section">
                        DXC Technology © 2026. All rights reserved.
                    </div>
                    {f'<div class="footer-note">Reference ID: {reference_id}</div>' if reference_id else ''}
                </div>
            </div>
        </div>
    </body>
    </html>
    """
    return html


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

    # Generate professional HTML email with DXC Technologies branding
    html_content = generate_html_email(
        subject=payload.subject,
        body=payload.body,
        reference_id=str(uuid.uuid4())[:12].upper()
    )

    message = EmailMessage()
    message["From"] = sender_email
    message["To"] = payload.to_email
    message["Subject"] = payload.subject
    
    # Set both text and HTML versions
    message.set_content(payload.body)
    message.add_alternative(html_content, subtype="html")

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
        
        # Style headers
        header_font = Font(bold=True)
        for col_num, header in enumerate(headers, 1):
            cell = ws.cell(row=1, column=col_num, value=header)
            cell.font = header_font
        
        # Add data rows
        for row_num, ticket in enumerate(tickets, 2):
            entities = ticket.extracted_entities or {}
            sender = entities.get("from", entities.get("sender", entities.get("customerName", "")))
            subject = entities.get("subject", "")
            entities_str = json.dumps(ticket.extracted_entities, ensure_ascii=False) if ticket.extracted_entities else ""
            validation_str = json.dumps(ticket.validation_result, ensure_ascii=False) if ticket.validation_result else ""
            response_str = ""
            if ticket.generated_response:
                try:
                    response_data = json.loads(ticket.generated_response)
                    if isinstance(response_data, dict) and "response_text" in response_data:
                        response_str = response_data["response_text"]
                    else:
                        response_str = json.dumps(response_data, ensure_ascii=False)
                except Exception:
                    response_str = ticket.generated_response

            timestamp_str = ""
            if ticket.created_at:
                timestamp_str = ticket.created_at.astimezone(timezone.utc).isoformat().replace("+00:00", "Z")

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
            
            for col_num, value in enumerate(row_data, 1):
                ws.cell(row=row_num, column=col_num, value=value)
        
        # Auto-adjust column widths
        for col in ws.columns:
            max_length = 0
            column = col[0].column_letter
            for cell in col:
                try:
                    if cell.value is not None and len(str(cell.value)) > max_length:
                        max_length = len(str(cell.value))
                except Exception:
                    pass
            ws.column_dimensions[column].width = min(max_length + 2, 50)
        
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
