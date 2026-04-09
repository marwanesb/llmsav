import tempfile
import os
import base64
import logging
import json
import uuid
import imaplib
import email as email_lib
import re
import smtplib
from email.message import EmailMessage
from datetime import datetime, timezone
from typing import Any, Optional
from pydantic import BaseModel
from dotenv import load_dotenv

load_dotenv()
from fastapi import APIRouter, HTTPException, UploadFile, File, Depends, WebSocket, WebSocketDisconnect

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
from sqlalchemy.orm import Session
from app.core.database import get_db
from app.models import TicketTrace
from app.agents.agent1_reception import Agent1Request, Agent1Response, parse_email
from app.schemas.ocr import OCRProcessRequest, Base64ImageProcessRequest
from app.agents.agent2_vision import run_agent2, VisionOutput
from app.agents.agent7_relance import run_agent_followup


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


class ExtendedProcessRequest(ProcessRequest):
    image_data: Optional[str] = None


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
latest_email_store = {}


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

class SendEmailRequest(BaseModel):
    response_text: str

from fastapi import BackgroundTasks
from app.core.database import SessionLocal
import asyncio

def get_html_template(content, subject, ticket_id):
    """Wraps text in a professional DXC-branded HTML template."""
    clean_id = ticket_id.replace("<", "").replace(">", "")
    # Convert newlines to breaks for HTML
    html_content = "".join([f"<p style='margin-bottom: 16px;'>{line}</p>" if line.strip() else "<br/>" for line in content.split("\n")])
    
    return f"""
    <!DOCTYPE html>
    <html>
    <head>
        <meta charset="UTF-8">
        <style>
            body {{
                font-family: 'Segoe UI', Roboto, Helvetica, Arial, sans-serif;
                line-height: 1.6;
                color: #334155;
                margin: 0;
                padding: 0;
                background-color: #f8fafc;
            }}
            .wrapper {{
                width: 100%;
                table-layout: fixed;
                background-color: #f8fafc;
                padding-bottom: 40px;
            }}
            .main {{
                background-color: #ffffff;
                margin: 0 auto;
                width: 100%;
                max-width: 600px;
                border-spacing: 0;
                font-family: sans-serif;
                color: #4a4a4a;
            }}
            .header-bar {{
                background-color: #5F01D0;
                height: 4px;
            }}
            .header {{
                padding: 30px;
                text-align: left;
                border-bottom: 1px solid #f1f5f9;
            }}
            .content {{
                padding: 40px 30px;
                background-color: #ffffff;
            }}
            .footer {{
                padding: 30px;
                background-color: #f8fafc;
                border-top: 1px solid #f1f5f9;
                text-align: left;
                font-size: 12px;
                color: #64748b;
            }}
            .logo {{
                height: 32px;
            }}
            .badge {{
                display: inline-block;
                padding: 4px 12px;
                background-color: #f1f5f9;
                color: #5F01D0;
                border-radius: 4px;
                font-weight: bold;
                font-size: 12px;
                margin-top: 10px;
            }}
        </style>
    </head>
    <body>
        <div class="wrapper">
            <table class="main" width="100%">
                <tr><td class="header-bar"></td></tr>
                <tr>
                    <td class="header" style="vertical-align: middle;">
                        <table width="100%" border="0" cellspacing="0" cellpadding="0">
                            <tr>
                                <td width="60" style="vertical-align: middle;">
                                    <img src="https://upload.wikimedia.org/wikipedia/commons/thumb/a/a3/DXC_Technology_logo_%282021%29.svg/250px-DXC_Technology_logo_%282021%29.svg.png" alt="DXC" style="height: 45px; width: auto; display: block;">
                                </td>
                                <td style="vertical-align: middle; padding-left: 15px;">
                                    <span style="font-size: 22px; font-weight: bold; color: #1e293b; font-family: 'Segoe UI', sans-serif;">DXC Technology</span>
                                </td>
                            </tr>
                        </table>
                    </td>
                </tr>
                <tr>
                    <td class="content">
                        <div style="font-size: 14px; text-transform: uppercase; letter-spacing: 1px; color: #64748b; margin-bottom: 8px;">Support Response</div>
                        <h2 style="margin: 0 0 20px 0; color: #1e293b; font-size: 20px;">{subject}</h2>
                        <div style="font-size: 16px; color: #334155;">
                            {html_content}
                        </div>
                    </td>
                </tr>
                <tr>
                    <td class="footer">
                        <div style="font-weight: bold; color: #1e293b; margin-bottom: 8px;">DXC Automotive Support</div>
                        <p style="margin: 4px 0;">This response was assisted by our AI Agent Engine.</p>
                        <p style="margin: 4px 0;">DXC Technology &copy; 2026. All rights reserved.</p>
                        <div class="badge">Reference ID: TKT-{clean_id}</div>
                    </td>
                </tr>
            </table>
        </div>
    </body>
    </html>
    """

def background_email_task(ticket_id: str, target_email: str, subject: str, content: str):
    """Worker function to send SMTP email in the background."""
    db = SessionLocal()
    try:
        clean_id = ticket_id.replace("<", "").replace(">", "")
        
        # Create message
        msg = EmailMessage()
        msg.set_content(f"{content}\n\nReference ID: TKT-{clean_id}") # Plain text fallback
        
        # Add HTML version
        html_body = get_html_template(content, subject, ticket_id)
        msg.add_alternative(html_body, subtype='html')
        
        msg["Subject"] = subject
        msg["From"] = EMAIL_ADDRESS
        msg["To"] = target_email
        msg["In-Reply-To"] = ticket_id
        msg["References"] = ticket_id

        # Sync SMTP send
        if SMTP_PORT == 465:
            server = smtplib.SMTP_SSL(SMTP_HOST, SMTP_PORT)
        else:
            server = smtplib.SMTP(SMTP_HOST, SMTP_PORT)
            server.starttls()
            
        server.login(EMAIL_ADDRESS, EMAIL_PASSWORD)
        server.send_message(msg)
        server.quit()
        
        # update DB
        ticket = db.query(TicketTrace).filter(TicketTrace.email_id == ticket_id).first()
        if ticket:
            ticket.status = "processed"
            
            # Store outgoing message in thread history
            entities = dict(ticket.extracted_entities or {})
            replies = entities.get("replies", [])
            replies.append({
                "from": "Support Agent",
                "text": content,
                "timestamp": datetime.now(timezone.utc).isoformat()
            })
            entities["replies"] = replies
            ticket.extracted_entities = entities
            
            db.commit()
            
        # Broadcast refresh signal (we need to find the loop since we're in a thread)
        try:
            loop = asyncio.get_event_loop()
            if loop.is_running():
                asyncio.run_coroutine_threadsafe(ws_manager.broadcast({"type": "refresh_tickets"}), loop)
            else:
                asyncio.run(ws_manager.broadcast({"type": "refresh_tickets"}))
        except:
            pass
            
    except Exception as e:
        logger.error(f"Background SMTP Error for {target_email}: {e}")
    finally:
        db.close()

@router.post("/tickets/{ticket_id}/send-email")
async def send_ticket_email(ticket_id: str, req: SendEmailRequest, bg_tasks: BackgroundTasks, db: Session = Depends(get_db)):
    ticket = db.query(TicketTrace).filter(TicketTrace.email_id == ticket_id).first()
    if not ticket:
        raise HTTPException(status_code=404, detail="Ticket not found")
        
    extracted = ticket.extracted_entities or {}
    # Prioritize explicit customerEmail from extracted entities
    target_email = extracted.get("customerEmail")
    
    if not target_email:
        raw_sender = extracted.get("from") or extracted.get("customerName") or ""
        # Extract email via regex as fallback
        email_match = re.search(r'[\w\.-]+@[\w\.-]+\.\w+', raw_sender)
        if not email_match:
            raise HTTPException(status_code=400, detail="Could not extract a valid email address from sender")
        target_email = email_match.group(0)
        
    subject = extracted.get("subject", "Support Request Reply")
    if not subject.upper().startswith("RE:"):
        subject = f"RE: {subject}"
        
    # Schedule the expensive SMTP work for background execution
    try:
        bg_tasks.add_task(background_email_task, ticket_id, target_email, subject, req.response_text)
        return {"success": True, "message": "Email queued for immediate delivery"}
    except Exception as e:
        logger.error(f"Failed to queue email task: {e}")
        raise HTTPException(status_code=500, detail=f"Internal Server Error: {e}")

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
            "customerEmail": entities.get("customerEmail", ""),
            "language": t.language or entities.get("language", ""),
            "category": t.classification or entities.get("category", ""),
            "attachments": entities.get("attachments", []),
            "replies": entities.get("replies", []),
            "aiResult": ai_result
        })

    return sorted(response_data, key=lambda x: x["submittedAt"], reverse=True)


@router.post("/tickets/{id}")
async def update_ticket(id: str, updates: dict, db: Session = Depends(get_db)):
    ticket = db.query(TicketTrace).filter(TicketTrace.email_id == id).first()
    if not ticket:
        raise HTTPException(status_code=404, detail="Ticket not found")
    
    # 1. Update top-level columns
    if "status" in updates:
        ticket.status = updates["status"]
    if "aiResult" in updates:
        # aiResult is stored in generated_response column as JSON-string or null
        if updates["aiResult"] is None:
            ticket.generated_response = None
        else:
            ticket.generated_response = json.dumps(updates["aiResult"])
    if "language" in updates:
        ticket.language = updates["language"]
    if "vin" in updates:
        ticket.vin = updates["vin"]
    
    # 2. Update extracted_entities (JSON column)
    # We create a NEW dict to ensure SQLAlchemy detects it as a modification
    entities = dict(ticket.extracted_entities or {})
    
    if "customerName" in updates:
        entities["customerName"] = updates["customerName"]
        entities["from"] = updates["customerName"]
        entities["sender"] = updates["customerName"]
    
    if "customer_message" in updates:
        entities["customer_message"] = updates["customer_message"]
        entities["raw_message"] = updates["customer_message"]
        
    if "model" in updates:
        entities["model"] = updates["model"]
        
    if "mileage" in updates:
        entities["mileage"] = updates["mileage"]

    if "vin" in updates:
        entities["vin"] = updates["vin"]

    if "customerEmail" in updates:
        entities["customerEmail"] = updates["customerEmail"]

    # Explicitly reassign to trigger SQLAlchemy's dirty detection
    ticket.extracted_entities = entities
    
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
