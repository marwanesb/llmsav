import email
import re
import logging
from bs4 import BeautifulSoup
from pydantic import BaseModel
from typing import Dict, Any
import langdetect

# Import your existing LLM provider for the multilingual fallback
from app.services.llm.provider import get_llm_provider

logger = logging.getLogger(__name__)

class Agent1Request(BaseModel):
    text: str

class Agent1Response(BaseModel):
    vin: str
    vehicle_model: str
    mileage: str
    language: str
    category: str
    text: str
    images: bool
    metadata: Dict[str, Any]

def parse_email(request: Agent1Request) -> Agent1Response:
    raw = request.text
    
    # 1. Parse MIME/EML using Python's built-in email module
    msg = email.message_from_string(raw)
    
    # Detect Metadata: Sender, Date, Subject
    metadata = {
        "from": msg.get("From") or "",
        "subject": msg.get("Subject") or "",
        "date": msg.get("Date") or ""
    }
    
    body_content = ""
    has_images = False
    
    # 2. Separate text and images
    if msg.is_multipart():
        for part in msg.walk():
            content_type = part.get_content_type()
            disposition = str(part.get("Content-Disposition"))
            
            # Check for images or visual attachments
            if content_type.startswith("image/") or "attachment" in disposition:
                has_images = True
            
            # Extract text or HTML body
            if content_type in ["text/plain", "text/html"] and "attachment" not in disposition:
                payload = part.get_payload(decode=True)
                if payload:
                    body_content += payload.decode('utf-8', errors='ignore') + "\n"
    else:
        # If not multipart, just get the payload directly
        payload = msg.get_payload(decode=True)
        if payload:
            body_content = payload.decode('utf-8', errors='ignore')
        else:
            body_content = raw
            
    # Fallback if no valid MIME structure was found (e.g., user pasted plain text)
    if not body_content.strip():
        body_content = raw

    # 3. Normalize Content & Clean HTML
    soup = BeautifulSoup(body_content, "html.parser")
    clean_text = soup.get_text(separator="\n").strip()
    clean_text = re.sub(r'\n\s*\n', '\n\n', clean_text) # Remove excessive blank lines
    
    # 4. Automatic Language Detection (FR/EN/AR)
    language = "unknown"
    if clean_text:
        try:
            language = langdetect.detect(clean_text)
        except Exception as e:
            logger.debug(f"langdetect failed: {e}")
            
    # 5. LLM Fallback for ambiguous/multilingual content
    if language not in ["fr", "en", "ar", "es", "de", "it"] or len(clean_text) < 20:
        llm = get_llm_provider()
        prompt = f"Detect the language of the following text. Reply ONLY with the 2-letter ISO 639-1 code (e.g., fr, en, ar, es, de, it).\n\nText: {clean_text}"
        fallback_lang = llm.generate_draft(prompt).strip().lower()
        if len(fallback_lang) == 2:
            language = fallback_lang
            
    # 6. Extract Entities via Regex
    vin_match = re.search(r'\b[A-HJ-NPR-Z0-9]{17}\b', clean_text, re.IGNORECASE)
    vin = vin_match.group(0).upper() if vin_match else ""
    
    mileage_match = re.search(r'\b(\d{1,3}(?:[.,]\d{3})*|\d+)\s*(?:km|kilom|miles|mi)\b', clean_text, re.IGNORECASE)
    mileage = re.sub(r'[.,]', '', mileage_match.group(1)) if mileage_match else ""
    
    model_match = re.search(r'\b(Peugeot|Jeep|Fiat|Citroen|BMW|Audi|Mercedes|Renault|Ford|Toyota|Honda|Volkswagen|Volvo)\s+([A-Za-z0-9]+(?:\s+(?!vin\b|mileage\b|km\b|is\b|has\b|with\b|and\b|in\b|for\b)[A-Za-z0-9]+)?)\b', clean_text, re.IGNORECASE)
    vehicle_model = f"{model_match.group(1).title()} {model_match.group(2).title()}" if model_match else ""
    
    # 7. Category Keyword Detection (to match frontend dropdown)
    category = "other"
    lower_text = clean_text.lower()
    if any(w in lower_text for w in ["warranty", "garantie", "warrant"]):
        category = "warranty"
    elif any(w in lower_text for w in ["service", "maintenance", "oil", "revision", "entretien"]):
        category = "maintenance"
    elif any(w in lower_text for w in ["recall", "rappel", "safety"]):
        category = "recall"
    elif any(w in lower_text for w in ["bill", "invoice", "payment", "facture"]):
        category = "billing"
    elif any(w in lower_text for w in ["software", "app", "connect", "bluetooth", "logiciel"]):
        category = "software"
    elif any(w in lower_text for w in ["start", "battery", "engine", "moteur", "voyant", "breakdown", "error", "drivable", "issue", "problem", "panne", "demarre", "tire"]):
        category = "breakdown"

    return Agent1Response(
        vin=vin,
        vehicle_model=vehicle_model,
        mileage=mileage,
        language=language,
        category=category,
        text=clean_text,
        images=has_images,
        metadata=metadata
    )