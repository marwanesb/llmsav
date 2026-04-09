import os
import base64
import asyncio
import uuid
from datetime import datetime
from sqlalchemy.orm import Session
from google.auth.transport.requests import Request
from google.oauth2.credentials import Credentials
from google_auth_oauthlib.flow import InstalledAppFlow
from googleapiclient.discovery import build

# IMPORTANT: Adjust these imports to match your actual database and model paths
from app.db.session import SessionLocal
from app.models.ticket import TicketTrace
from app.agents.agent1_reception import Agent1Request, parse_email
from app.api.endpoints import ws_manager, latest_email_store
from app.agents.agent2_vision import run_agent2, VisionOutput
from bs4 import BeautifulSoup
import tempfile
import logging
from email.utils import parseaddr
from email.header import decode_header, make_header

import re

# We only need permission to read and modify (to mark as read) emails
SCOPES = ['https://www.googleapis.com/auth/gmail.modify']
logger = logging.getLogger(__name__)

def strip_quoted_text(text: str) -> str:
    """Removes standard email reply quotes (e.g., On ... wrote:, Le ... a écrit :)"""
    lines = text.split('\n')
    cleaned = []
    
    quote_patterns = [
        re.compile(r'^On\s+.*wrote:\s*$', re.IGNORECASE),
        re.compile(r'^Le\s+.*a\s+écrit\s*:\s*$', re.IGNORECASE),
        re.compile(r'^\s*>'),
        re.compile(r'^_{3,}$'), # Outlook separator ________
        re.compile(r'^From:\s*.*$', re.IGNORECASE)
    ]
    
    for line in lines:
        if any(p.match(line) for p in quote_patterns):
            break
        cleaned.append(line)
        
    result = '\n'.join(cleaned).strip()
    return result if result else text.strip()

def decode_mime_words(s: str) -> str:
    """Decodes MIME-encoded header strings like =?UTF-8?Q?...?="""
    if not s:
        return s
    try:
        # Use make_header(decode_header(...)) to robustly handle RFC compliance
        return str(make_header(decode_header(s)))
    except Exception:
        # Fallback to manual join if it fails (rare)
        try:
            decoded_fragments = decode_header(s)
            result = []
            for frag, encoding in decoded_fragments:
                if isinstance(frag, bytes):
                    result.append(frag.decode(encoding or 'utf-8', errors='replace'))
                else:
                    result.append(frag)
            return ''.join(result)
        except Exception:
            return s



def get_gmail_service():
    creds = None
    if os.path.exists('token.json'):
        creds = Credentials.from_authorized_user_file('token.json', SCOPES)
    
    if not creds or not creds.valid:
        if creds and creds.expired and creds.refresh_token:
            creds.refresh(Request())
        else:
            # Ensure credentials.json is in your backend root folder
            flow = InstalledAppFlow.from_client_secrets_file('credentials.json', SCOPES)
            creds = flow.run_local_server(port=0)
        with open('token.json', 'w') as token:
            token.write(creds.to_json())
            
    return build('gmail', 'v1', credentials=creds)

def parse_email_payload(service, user_id, message_id, payload):
    """Recursively parses the email payload to extract the plain text body and attachments."""
    body = ""
    attachments = []
    if 'parts' in payload:
        for part in payload['parts']:
            mime_type = part.get('mimeType')
            if mime_type in ['text/plain', 'text/html'] and 'data' in part.get('body', {}):
                text_data = base64.urlsafe_b64decode(part['body']['data']).decode('utf-8')
                if mime_type == 'text/html':
                    text_data = BeautifulSoup(text_data, "html.parser").get_text(separator="\n")
                body += text_data + "\n"
            elif mime_type in ['multipart/alternative', 'multipart/mixed']:
                b, a = parse_email_payload(service, user_id, message_id, part)
                body += b
                attachments.extend(a)
            elif part.get('filename'):
                filename = part.get('filename')
                attachment_data = None
                if 'data' in part.get('body', {}):
                    attachment_data = part['body']['data']
                elif 'attachmentId' in part.get('body', {}):
                    try:
                        att = service.users().messages().attachments().get(
                            userId=user_id, messageId=message_id, id=part['body']['attachmentId']
                        ).execute()
                        attachment_data = att.get('data')
                    except Exception as e:
                        print(f"Gmail attachment fetch error: {e}")
                
                minio_path = None
                b64_data = None
                agent2_vision_output = None
                if attachment_data:
                    file_bytes = base64.urlsafe_b64decode(attachment_data)
                    b64_data = base64.b64encode(file_bytes).decode('utf-8')
                    if mime_type.startswith("image/") and file_bytes:
                        try:
                            # Save image to a temporary file for Agent 2 processing
                            temp_file_path = None
                            ext = os.path.splitext(filename)[1] if os.path.splitext(filename)[1] else ".jpg"
                            with tempfile.NamedTemporaryFile(delete=False, suffix=ext) as tmp:
                                tmp.write(file_bytes)
                                temp_file_path = tmp.name
                            
                            logger.info(f"Processing image with Agent 2: {filename} (temp: {temp_file_path})")
                            vision_result: VisionOutput = run_agent2(temp_file_path)
                            agent2_vision_output = vision_result.model_dump() # Convert Pydantic model to dict
                            logger.info(f"Agent 2 extracted data for {filename}: VIN={agent2_vision_output.get('vin')}, Model={agent2_vision_output.get('make_model')}")
                        except Exception as e:
                            logger.error(f"Agent 2 processing error for {filename}: {e}")
                        finally:
                            if temp_file_path and os.path.exists(temp_file_path):
                                os.unlink(temp_file_path) # Clean up temp file
                            
                attachments.append({
                    "filename": filename,
                    "mime_type": mime_type,
                    "size": part['body'].get('size', 0),
                    "data": f"data:{mime_type};base64,{b64_data}" if b64_data else None,
                    "agent2_result": agent2_vision_output # Add Agent 2 output here
                })
    elif 'body' in payload and 'data' in payload['body']:
        body = base64.urlsafe_b64decode(payload['body']['data']).decode('utf-8')
        if payload.get('mimeType') == 'text/html':
            body = BeautifulSoup(body, "html.parser").get_text(separator="\n")
    return body, attachments

def fetch_and_store_emails(db: Session, main_loop=None):
    try:
        service = get_gmail_service()
        
        target_email = os.getenv("GMAIL_TARGET_ADDRESS")
        query = f"is:unread in:inbox to:{target_email}" if target_email else "is:unread in:inbox"
        results = service.users().messages().list(userId='me', q=query).execute()
        messages = results.get('messages', [])

        for msg in messages:
            msg_data = service.users().messages().get(userId='me', id=msg['id'], format='full').execute()
            payload = msg_data.get('payload', {})
            headers = payload.get('headers', [])
            
            subject = next((h['value'] for h in headers if h['name'].lower() == 'subject'), '(No Subject)')
            subject = decode_mime_words(subject)
            raw_sender = next((h['value'] for h in headers if h['name'].lower() == 'from'), 'Customer')
            parsed_name, parsed_email = parseaddr(raw_sender)
            parsed_name = decode_mime_words(parsed_name)
            sender_name = parsed_name if parsed_name else (parsed_email if parsed_email else raw_sender)
            sender_email = parsed_email if parsed_email else ""
            
            message_id = next((h['value'] for h in headers if h['name'].lower() == 'message-id'), msg['id'])
            
            body, attachments = parse_email_payload(service, 'me', msg['id'], payload)

            # Initialize extracted data with Agent 1's findings
            extracted_vin = agent1_data.get("vin", "")
            extracted_mileage = agent1_data.get("mileage", "")
            extracted_language = agent1_data.get("language", "")
            extracted_model = agent1_data.get("vehicle_model", "")
            image_descriptions_from_agent2 = []

            # Merge Agent 2's findings from attachments
            for att in attachments:
                if att.get("agent2_result"):
                    agent2_res = att["agent2_result"]
                    if agent2_res.get("vin") and agent2_res["vin"] != "UNKNOWNVIN0" and not extracted_vin:
                        extracted_vin = agent2_res["vin"]
                    if agent2_res.get("make_model") and not extracted_model:
                        extracted_model = agent2_res["make_model"]
                    if agent2_res.get("mileage") and not extracted_mileage:
                        extracted_mileage = agent2_res["mileage"]
                    if agent2_res.get("language") and not extracted_language:
                        extracted_language = agent2_res["language"]
                    if agent2_res.get("image_description"):
                        image_descriptions_from_agent2.append(f"Image ({att['filename']}) description: {agent2_res['image_description']}")

            # Run Agent 1 Analysis on the incoming email body
            agent1_data = {}
            try:
                req = Agent1Request(text=body.strip() or subject)
                res = parse_email(req)
                agent1_data = res.model_dump() if hasattr(res, 'model_dump') else res.dict()
            except Exception as e:
                print(f"Agent 1 Parsing Error: {e}")
            
            # Combine original body with Agent 2 image descriptions
            base_msg = body.strip() or subject or "(No Message Content)"
            
            # --- Threading Logic check before parsing ---
            tkt_match = re.search(r'TKT-([A-Za-z0-9\-_\.]+)', base_msg)
            target_ticket_id = tkt_match.group(1) if tkt_match else None
            
            # Also check headers for reply linking
            if not target_ticket_id:
                reply_to = next((h['value'] for h in headers if h['name'].lower() == 'in-reply-to'), "")
                if reply_to:
                    target_ticket_id = reply_to.strip().replace("<", "").replace(">", "")
                    
            clean_body = strip_quoted_text(base_msg)
            
            final_customer_message = clean_body
            if image_descriptions_from_agent2:
                final_customer_message += "\n\n" + "\n".join(image_descriptions_from_agent2)

            threaded = False
            original_ticket = None
            
            # 1. Match by explicit reference ID
            if target_ticket_id:
                original_ticket = db.query(TicketTrace).filter(TicketTrace.email_id.contains(target_ticket_id)).first()
            
            # 2. Match by Subject Fallback
            if not original_ticket:
                clean_subject = re.sub(r'^(?:re|fwd|fw|aw)\s*:\s*', '', subject, flags=re.IGNORECASE).strip()
                recent_tickets = db.query(TicketTrace).order_by(TicketTrace.created_at.desc()).limit(20).all()
                for t in recent_tickets:
                    t_ents = t.extracted_entities or {}
                    t_sub = t_ents.get("subject", "").strip()
                    t_clean_sub = re.sub(r'^(?:re|fwd|fw|aw)\s*:\s*', '', t_sub, flags=re.IGNORECASE).strip()
                    if t_clean_sub and t_clean_sub == clean_subject:
                        original_ticket = t
                        break

            if original_ticket:
                entities = dict(original_ticket.extracted_entities or {})
                replies = entities.get("replies", [])
                replies.append({
                    "from": sender_name,
                    "text": final_customer_message,
                    "timestamp": datetime.utcnow().isoformat()
                })
                entities["replies"] = replies
                original_ticket.extracted_entities = entities
                original_ticket.status = "pending" # Bring back to inbox
                db.commit()
                print(f"🧵 Appended reply to existing ticket {original_ticket.email_id}")
                threaded = True
            
            if not threaded:
                existing_ticket = db.query(TicketTrace).filter(TicketTrace.email_id == message_id).first()
                if not existing_ticket:
                    # Create the payload expected by the frontend
                    email_data = {
                        "id": message_id,
                        "type": "new_email",
                        "customerName": sender_name,
                        "customerEmail": sender_email,
                        "subject": subject,
                        "customer_message": final_customer_message,
                        "vin": extracted_vin,
                        "model": extracted_model,
                        "mileage": extracted_mileage,
                        "language": extracted_language,
                        "category": agent1_data.get("category", ""),
                        "attachments": attachments,
                        "submittedAt": datetime.utcnow().isoformat(),
                        "status": "pending_approval"
                    }
                    latest_email_store["data"] = email_data
                    
                    new_ticket = TicketTrace(
                        email_id=message_id,
                        status="pending",
                        created_at=datetime.utcnow(),
                        extracted_entities={
                            "raw_message": final_customer_message,
                            "from": sender_name,
                            "customerEmail": sender_email,
                            "subject": subject,
                            "attachments": attachments,
                            "vin": extracted_vin,
                            "model": extracted_model,
                            "mileage": extracted_mileage,
                            "language": extracted_language,
                            "category": agent1_data.get("category", "")
                        }
                    )
                    db.add(new_ticket)
                    db.commit()
                    print(f"Stored new ticket from {sender}")
                    
                    try:
                        if main_loop:
                            asyncio.run_coroutine_threadsafe(ws_manager.broadcast({"type": "refresh_tickets"}), main_loop)
                        else:
                            loop = asyncio.get_running_loop()
                            asyncio.run_coroutine_threadsafe(ws_manager.broadcast({"type": "refresh_tickets"}), loop)
                    except RuntimeError:
                        pass
            else:
                try:
                    if main_loop:
                        asyncio.run_coroutine_threadsafe(ws_manager.broadcast({"type": "refresh_tickets"}), main_loop)
                    else:
                        loop = asyncio.get_running_loop()
                        asyncio.run_coroutine_threadsafe(ws_manager.broadcast({"type": "refresh_tickets"}), loop)
                except RuntimeError:
                    pass

            # Mark the email as read so it isn't processed again
            service.users().messages().modify(
                userId='me', id=msg['id'], body={'removeLabelIds': ['UNREAD']}
            ).execute()
            
    except Exception as e:
        print(f"Gmail Polling Error: {e}")

async def start_gmail_polling_loop():
    """Background task to poll Gmail every 60 seconds."""
    loop = asyncio.get_running_loop()
    while True:
        db = SessionLocal()
        try:
            # Run blocking Gmail API calls in a background thread to prevent dropping WebSocket connections
            await loop.run_in_executor(None, fetch_and_store_emails, db, loop)
        finally:
            db.close()
        # Wait for 10 seconds before polling again so emails appear instantly
        await asyncio.sleep(10)