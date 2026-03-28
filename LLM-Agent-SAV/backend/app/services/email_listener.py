import os
import imaplib
import email
from email.policy import default
import asyncio
import logging
import uuid
from datetime import datetime
import base64

from app.agents.agent1_reception import Agent1Request, parse_email
from app.api.endpoints import ws_manager, latest_email_store

logger = logging.getLogger(__name__)

def fetch_and_process_emails(loop):
    """Connects to IMAP, fetches unread emails, and sends them via WS."""
    EMAIL_ADDRESS = os.getenv("EMAIL_ADDRESS")
    EMAIL_PASSWORD = os.getenv("EMAIL_PASSWORD")
    IMAP_SERVER = os.getenv("IMAP_SERVER", "imap.gmail.com")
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
        status, messages = mail.search(None, "UNREAD")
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
                body = msg.get("Subject", "(No Subject)")

            subject = msg.get("Subject", "(No Subject)")
            sender = msg.get("From", "Unknown Sender")
            message_id = msg.get("Message-ID", str(uuid.uuid4())).strip()

            agent1_data = {}
            try:
                req = Agent1Request(text=body.strip() or subject)
                res = parse_email(req)
                agent1_data = res.model_dump() if hasattr(res, 'model_dump') else res.dict()
            except Exception as e:
                logger.error(f"Agent 1 Parsing Error: {e}")

            email_data = {
                "id": message_id,
                "type": "new_email",
                "customerName": sender,
                "subject": subject,
                "customer_message": body.strip(),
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

            asyncio.run_coroutine_threadsafe(ws_manager.broadcast(email_data), loop)
            mail.store(e_id, "+FLAGS", "\\Seen")
            logger.info(f"📧 Sent email {message_id} to frontend for approval")

        mail.logout()
    except Exception as e:
        logger.error(f"IMAP Listener Error: {e}")

async def start_imap_listener_loop():
    """Background task to poll the IMAP inbox every 60 seconds."""
    loop = asyncio.get_running_loop()
    while True:
        await asyncio.to_thread(fetch_and_process_emails, loop)
        await asyncio.sleep(60)