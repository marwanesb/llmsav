import logging
import re

logger = logging.getLogger(__name__)

def detect_language(text: str) -> str:
    """
    Detect the primary language of the given text using keyword scoring, 
    falling back to langdetect.
    """
    text_lower = text.lower()
    scores = {
        'fr': len(re.findall(r'\b(bonjour|merci|problème|panne|voiture|moteur|batterie|garantie)\b', text_lower)),
        'es': len(re.findall(r'\b(hola|gracias|problema|avería|coche|motor|batería)\b', text_lower)),
        'it': len(re.findall(r'\b(ciao|grazie|guasto|macchina|motore|batteria)\b', text_lower)),
        'de': len(re.findall(r'\b(hallo|danke|problem|fehler|auto|motor|batterie)\b', text_lower)),
        'en': len(re.findall(r'\b(hello|hi|thanks|issue|car|engine|battery|started|help)\b', text_lower))
    }
    
    max_score = max(scores.values())
    if max_score > 0:
        return max(scores, key=scores.get)
        
    try:
        import langdetect
        lang = langdetect.detect(text)
        return lang
    except Exception as e:
        logger.warning(f"Language detection failed, defaulting to 'fr'. Error: {e}")
        return "fr"
