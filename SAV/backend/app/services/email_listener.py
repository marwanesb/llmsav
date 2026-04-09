import os
import imaplib
import email
from email.policy import default
import asyncio
import logging
import uuid
from datetime import datetime
import base64
from email.utils import parseaddr
from email.header import decode_header, make_header

import re
from app.agents.agent1_reception import Agent1Request, parse_email
from app.api.endpoints import ws_manager, latest_email_store
from app.core.database import SessionLocal
from app.models import TicketTrace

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
        return str(make_header(decode_header(s)))
    except Exception:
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


def fetch_and_process_emails(loop):
    """Connects to IMAP, fetches unread emails, and sends them via WS."""
    EMAIL_ADDRESS = os.getenv("EMAIL_ADDRESS")
    EMAIL_PASSWORD = os.getenv("EMAIL_PASSWORD")
    IMAP_SERVER = os.getenv("IMAP_HOST", "imap.zoho.com")
    IMAP_PORT = int(os.getenv("IMAP_PORT", 993))

    if not EMAIL_ADDRESS or not EMAIL_PASSWORD:
        logger.warning("Email credentials not set in .env. Skipping IMAP fetch.")
        return

    try:
        # Connect to the IMAP server
        mail = imaplib.IMAP4_SSL(IMAP_SERVER, IMAP_PORT)
        mail.login(EMAIL_ADDRESS, EMAIL_PASSWORD)
        mail.select("inbox")

        # Search for unread emails
        status, messages = mail.search(None, "UNSEEN")
        if status != "OK":
            logger.error("Failed to search emails.")
            return

        email_ids = messages[0].split()
        if not email_ids:
            return

        for e_id in email_ids:
            # Fetch the email content
            res, msg_data = mail.fetch(e_id, "(RFC822)")
            if res != "OK":
                continue

            raw_email = msg_data[0][1]
            msg = email.message_from_bytes(raw_email, policy=default)

            body = ""
            attachments = []
            if msg.is_multipart():
                for part in msg.walk():
                    content_type = part.get_content_type()
                    if content_type == "text/plain":
                        body += part.get_payload(decode=True).decode(part.get_content_charset() or 'utf-8', errors='replace')
                    elif content_type.startswith("image/"):
                        filename = part.get_filename() or "image.png"
                        img_data = part.get_payload(decode=True)
                        b64 = base64.b64encode(img_data).decode('utf-8')
                        attachments.append({
                            "filename": filename,
                            "mime_type": content_type,
                            "data": f"data:{content_type};base64,{b64}"
                        })
            else:
                body = msg.get_payload(decode=True).decode(msg.get_content_charset() or 'utf-8', errors='replace')

            if not body.strip():
                body = decode_mime_words(msg.get("Subject", "(No Subject)"))

            subject = decode_mime_words(msg.get("Subject", "(No Subject)"))
            raw_sender = msg.get("From", "Unknown Sender")
            parsed_name, parsed_email = parseaddr(raw_sender)
            parsed_name = decode_mime_words(parsed_name)
            sender_name = parsed_name if parsed_name else (parsed_email if parsed_email else raw_sender)
            sender_email = parsed_email if parsed_email else ""
            message_id = msg.get("Message-ID", str(uuid.uuid4())).strip()

            agent1_data = {}
            # Check for thread ID in the raw body before stripping
            tkt_match = re.search(r'TKT-([A-Za-z0-9\-_\.]+)', body)
            target_ticket_id = tkt_match.group(1) if tkt_match else None
            
            # Also check headers for reply linking
            if not target_ticket_id:
                reply_to = msg.get("In-Reply-To", "")
                if reply_to:
                    target_ticket_id = reply_to.strip().replace("<", "").replace(">", "")
                    
            clean_body = strip_quoted_text(body.strip() or subject)

            try:
                req = Agent1Request(text=clean_body)
                res = parse_email(req)
                agent1_data = res.model_dump() if hasattr(res, 'model_dump') else res.dict()
            except Exception as e:
                logger.error(f"Agent 1 Parsing Error: {e}")

            email_data = {
                "id": message_id,
                "type": "new_email",
                "customerName": sender_name,
                "customerEmail": sender_email,
                "subject": subject,
                "customer_message": clean_body,
                "vin": agent1_data.get("vin", ""),
                "model": agent1_data.get("vehicle_model", ""),
                "mileage": agent1_data.get("mileage", ""),
                "language": agent1_data.get("language", ""),
                "category": agent1_data.get("category", ""),
                "attachments": attachments,
                "submittedAt": datetime.utcnow().isoformat(),
                "status": "pending_approval"
            }
                
            # Store it for the User Portal to poll
            latest_email_store["data"] = email_data

            try:
                db = SessionLocal()
                
                # --- Threading Logic ---
                threaded = False
                original_ticket = None
                
                # 1. Match by explicit reference ID
                if target_ticket_id:
                    # Allow partial match since we might have stripped < > brackets
                    original_ticket = db.query(TicketTrace).filter(TicketTrace.email_id.contains(target_ticket_id)).first()
                
                # 2. Match by Subject Fallback
                if not original_ticket:
                    # Clean subject (remove RE:, FWD:, etc.)
                    clean_subject = re.sub(r'^(?:re|fwd|fw|aw)\s*:\s*', '', subject, flags=re.IGNORECASE).strip()
                    # Find a ticket whose subject (in extracted_entities) matches the clean subject
                    # (This is a simplified approach, relying on Python filtering since JSON querying varies by DB)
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
                        "text": clean_body,
                        "timestamp": datetime.utcnow().isoformat()
                    })
                    entities["replies"] = replies
                    original_ticket.extracted_entities = entities
                    original_ticket.status = "pending" # Bring back to inbox
                    db.commit()
                    logger.info(f"🧵 Appended reply to existing ticket {original_ticket.email_id}")
                    threaded = True
                
                if not threaded:
                    existing = db.query(TicketTrace).filter(TicketTrace.email_id == message_id).first()
                    if not existing:
                        new_ticket = TicketTrace(
                            email_id=message_id,
                            status="pending",
                            created_at=datetime.utcnow(),
                            vin=agent1_data.get("vin", ""),
                            language=agent1_data.get("language", ""),
                            classification=agent1_data.get("category", ""),
                            extracted_entities={
                                **email_data,
                                "from": sender_name,
                                "customerEmail": sender_email
                            }
                        )
                        db.add(new_ticket)
                        db.commit()
                        logger.info(f"📧 Directly inserted email {message_id} as a pending ticket to the Admin Panel.")
                
                db.close()
                asyncio.run_coroutine_threadsafe(ws_manager.broadcast({"type": "refresh_tickets"}), loop)
            except Exception as dbe:
                logger.error(f"DB Insert Error: {dbe}")

            asyncio.run_coroutine_threadsafe(ws_manager.broadcast(email_data), loop)
            mail.store(e_id, "+FLAGS", "\\Seen")

        mail.logout()
    except Exception as e:
        logger.error(f"IMAP Listener Error: {e}")

async def start_imap_listener_loop():
    """Background task to poll the IMAP inbox every 60 seconds."""
    loop = asyncio.get_running_loop()
    while True:
        await asyncio.to_thread(fetch_and_process_emails, loop)
        await asyncio.sleep(60)