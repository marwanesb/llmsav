import langdetect
import logging

logger = logging.getLogger(__name__)

def detect_language(text: str) -> str:
    """
    Detect the primary language of the given text using langdetect.
    Returns ISO 639-1 language codes (e.g., 'en', 'fr', 'es').
    Falls back to 'fr' (French) if detection fails, as SAV Automobile context is heavily FR.
    """
    try:
        lang = langdetect.detect(text)
        return lang
    except Exception as e:
        logger.warning(f"Language detection failed, defaulting to 'fr'. Error: {e}")
        return "fr"
