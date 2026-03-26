"""
Gmail IMAP Polling Service
Polls the configured Gmail account for new unread emails
and injects them into the webhook pipeline.
"""

import imaplib
import email
from email.header import decode_header
import asyncio
import logging
import re

logger = logging.getLogger(__name__)

def _decode_header(raw):
    """Safely decode an email header value."""
    if not raw:
        return ""
    parts = decode_header(raw)
    decoded = []
    for part, charset in parts:
        if isinstance(part, bytes):
            try:
                decoded.append(part.decode(charset or "utf-8", errors="replace"))
            except Exception:
                decoded.append(part.decode("utf-8", errors="replace"))
        else:
            decoded.append(str(part))
    return " ".join(decoded)


def _get_body(msg) -> str:
    """Extract plain-text body from an email.Message."""
    body = ""
    if msg.is_multipart():
        for part in msg.walk():
            ctype = part.get_content_type()
            disp  = str(part.get("Content-Disposition", ""))
            if ctype == "text/plain" and "attachment" not in disp:
                charset = part.get_content_charset() or "utf-8"
                try:
                    body = part.get_payload(decode=True).decode(charset, errors="replace")
                except Exception:
                    body = str(part.get_payload())
                break
    else:
        charset = msg.get_content_charset() or "utf-8"
        try:
            body = msg.get_payload(decode=True).decode(charset, errors="replace")
        except Exception:
            body = str(msg.get_payload())
    return body.strip()


async def poll_gmail_inbox(gmail_email: str, gmail_app_password: str, interval: int = 30):
    """
    Continuously polls Gmail INBOX for unread emails.
    Each new email is forwarded to /api/v1/webhook/email via the internal
    ticket store (no HTTP round-trip needed — we call the store directly).
    """
    import httpx

    WEBHOOK_URL = "http://localhost:8000/api/v1/webhook/email"
    logger.info(f"[GmailPoller] Starting — account={gmail_email}, interval={interval}s")

    while True:
        try:
            with imaplib.IMAP4_SSL("imap.gmail.com") as imap:
                imap.login(gmail_email, gmail_app_password)
                imap.select("INBOX")

                # Search for UNSEEN emails
                status, messages = imap.search(None, "UNSEEN")
                if status == "OK" and messages[0]:
                    ids = messages[0].split()
                    logger.info(f"[GmailPoller] Found {len(ids)} new email(s)")

                    for uid in ids:
                        try:
                            _, data = imap.fetch(uid, "(RFC822)")
                            raw = data[0][1]
                            msg = email.message_from_bytes(raw)

                            sender  = _decode_header(msg.get("From", ""))
                            subject = _decode_header(msg.get("Subject", ""))
                            body    = _get_body(msg)

                            # Mark as seen
                            imap.store(uid, "+FLAGS", "\\Seen")

                            if not body:
                                logger.debug(f"[GmailPoller] Skipping email with empty body (UID={uid})")
                                continue

                            # Forward to webhook
                            payload = {"sender": sender, "subject": subject, "body": body}
                            async with httpx.AsyncClient(timeout=30) as client:
                                resp = await client.post(WEBHOOK_URL, json=payload)
                                if resp.status_code == 200:
                                    logger.info(f"[GmailPoller] Injected email from {sender} → ticket created")
                                else:
                                    logger.warning(f"[GmailPoller] Webhook returned {resp.status_code}: {resp.text}")

                        except Exception as e:
                            logger.error(f"[GmailPoller] Error processing UID={uid}: {e}")

        except imaplib.IMAP4.error as e:
            logger.error(f"[GmailPoller] IMAP error: {e}")
        except Exception as e:
            logger.error(f"[GmailPoller] Unexpected error: {e}")

        await asyncio.sleep(interval)
