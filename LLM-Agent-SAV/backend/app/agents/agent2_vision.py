"""
AGENT 2 — Vision & OCR (Multimodal)
Logic consolidated into a single file for Agent 2.
Output: agent2_output.json
"""

import os
import time
import json
import logging
import pathlib
import cv2
import numpy as np
from enum import Enum
from pydantic import BaseModel, Field
from google import genai
from google.genai import types
from dotenv import load_dotenv

# Charge les variables d'environnement
load_dotenv()

# Fix SSL certificate issues on Windows
import certifi
os.environ['SSL_CERT_FILE'] = certifi.where()

# Configuration du logging
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

# ─────────────────────────────────────────────────────────────────────────────
# MODULE 1: MODELS
# ─────────────────────────────────────────────────────────────────────────────

class DocumentType(str, Enum):
    REGISTRATION = "registration"
    INVOICE = "invoice"
    DASHBOARD = "dashboard"
    UNKNOWN = "unknown"

class VisionOutput(BaseModel):
    document_type: DocumentType = Field(..., description="Type de document identifié")
    vin: str = Field(..., description="VIN (17 caractères)", min_length=10, max_length=20)
    license_plate: str = Field(..., description="Plaque d'immatriculation")
    make_model: str = Field(..., description="Marque et modèle")
    image_description: str = Field(..., description="Description détaillée en français")
    confidence_score: float = Field(..., ge=0.0, le=1.0, description="Score de confiance (0-1)")

# ─────────────────────────────────────────────────────────────────────────────
# MODULE 2: PREPROCESSING (OpenCV)
# ─────────────────────────────────────────────────────────────────────────────

def preprocess_image(image_path: str) -> np.ndarray:
    """Optimise l'image pour la lecture par l'IA (niveaux de gris, contraste, redressement)."""
    logger.info(f"🛠️ Optimisation de l'image : {image_path}")
    
    if not os.path.exists(image_path):
        raise FileNotFoundError(f"❌ Image introuvable : {image_path}")
        
    image = cv2.imread(image_path)
    if image is None:
        raise ValueError(f"❌ Image corrompue : {image_path}")

    # Passage en niveaux de gris et amélioration contraste
    gray = cv2.cvtColor(image, cv2.COLOR_BGR2GRAY)
    clahe = cv2.createCLAHE(clipLimit=2.0, tileGridSize=(8, 8))
    enhanced = clahe.apply(gray)
    
    # Redressement (Deskew) basique
    edges = cv2.Canny(enhanced, 50, 150)
    lines = cv2.HoughLinesP(edges, 1, np.pi/180, 100, minLineLength=100, maxLineGap=10)
    
    angle = 0.0
    if lines is not None:
        angles = [np.degrees(np.arctan2(y2-y1, x2-x1)) for line in lines for x1,y1,x2,y2 in line if abs(np.degrees(np.arctan2(y2-y1, x2-x1))) < 45]
        if angles: angle = np.median(angles)
            
    if abs(angle) > 0.5:
        (h, w) = enhanced.shape[:2]
        M = cv2.getRotationMatrix2D((w//2, h//2), angle, 1.0)
        enhanced = cv2.warpAffine(enhanced, M, (w, h), flags=cv2.INTER_CUBIC, borderValue=(255, 255, 255))
    
    return enhanced

# ─────────────────────────────────────────────────────────────────────────────
# MODULE 3: VISION ENGINE (Gemini)
# ─────────────────────────────────────────────────────────────────────────────

def get_gemini_client():
    api_key = os.getenv("GEMINI_API_KEY")
    if not api_key:
        raise ValueError("❌ GEMINI_API_KEY manquante dans le .env")
    return genai.Client(api_key=api_key)

def extract_data_from_image(image_array: np.ndarray) -> VisionOutput:
    """Appel à Gemini avec gestion des erreurs 503 et retries."""
    success, buffer = cv2.imencode('.jpg', image_array)
    if not success: raise ValueError("❌ Échec encodage image")
    image_bytes = buffer.tobytes()
    
    client = get_gemini_client()
    model_name = os.getenv("GEMINI_MODEL", "gemini-2.5-flash")
    fallback_model = os.getenv("GEMINI_FALLBACK_MODEL", "gemini-2.5-flash-lite")
    candidate_models = [m for m in [model_name, fallback_model] if m]
    system_prompt = (
        "Tu es un expert en vision automobile. Extrais précisément le type de document, le VIN, "
        "la plaque et le modèle. Fournis aussi une description détaillée en français."
    )
    
    max_retries = 3
    last_error = None

    for current_model in candidate_models:
        for attempt in range(max_retries):
            try:
                response = client.models.generate_content(
                    model=current_model,
                    contents=[
                        types.Part.from_bytes(data=image_bytes, mime_type='image/jpeg'),
                        system_prompt
                    ],
                    config=types.GenerateContentConfig(
                        response_mime_type="application/json",
                        response_schema=VisionOutput,
                    ),
                )
                return VisionOutput.model_validate_json(response.text)
            except Exception as e:
                last_error = e
                err = str(e)
                if "503" in err and attempt < max_retries - 1:
                    logger.warning(f"⚠️ Service saturé (503) sur {current_model}. Retry {attempt+1}/{max_retries}...")
                    time.sleep(3)
                    continue
                if "404" in err and current_model != fallback_model:
                    logger.warning(f"⚠️ Modèle {current_model} indisponible, tentative fallback {fallback_model}.")
                    break
                raise

    if last_error:
        raise last_error
    raise RuntimeError("Aucun modèle Gemini disponible pour Agent 2")

# ─────────────────────────────────────────────────────────────────────────────
# MODULE 4: MAIN PROCESS
# ─────────────────────────────────────────────────────────────────────────────

def run_agent2(image_path: str):
    """Fonction principale pour traiter une image et générer agent2_output.json."""
    try:
        # 1. Prétraitement
        optimized_img = preprocess_image(image_path)
        
        # 2. Analyse IA
        result = extract_data_from_image(optimized_img)
        
        # 3. Sauvegarde Résultat
        output_path = pathlib.Path(__file__).parent / "agent2_output.json"
        with open(output_path, "w", encoding="utf-8") as f:
            json.dump(result.model_dump(), f, indent=2, ensure_ascii=False)
            
        logger.info(f"✅ Agent 2 complété. Résultat sauvegardé dans {output_path}")
        return result
        
    except Exception as e:
        logger.error(f"❌ Erreur Agent 2 : {str(e)}", exc_info=True)
        raise

if __name__ == "__main__":
    import sys
    # Test autonome
    if len(sys.argv) > 1:
        test_image = sys.argv[1]
        run_agent2(test_image)
    else:
        print("Usage: python backend/app/agents/agent2_vision.py <chemin_vers_image>")
        print("Exemple: python backend/app/agents/agent2_vision.py demo_assets/facture_demo.png")