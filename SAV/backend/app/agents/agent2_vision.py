from __future__ import annotations

"""
AGENT 2 — Vision & OCR (Multimodal)

Processes vehicle/document images through:
  1. Preprocessing (OpenCV): Grayscale, contrast enhancement, deskew
  2. OCR (Gemini Vision): Structured data extraction (VIN, license plate, document type)
  3. Embeddings (CLIP): Visual vector generation for similarity search

Author: SAV Agent Team
Latest revision: 2026-03
"""

import os
import time
import json
import re
import logging
import pathlib
import tempfile
import threading
import certifi
from typing import Any, Optional
from enum import Enum

import cv2
import numpy as np
from pydantic import BaseModel, Field, ValidationError
from google import genai
from google.genai import types
from dotenv import load_dotenv

# Optional imports (with graceful degradation)
try:
    import torch
    import open_clip
    from PIL import Image
    CLIP_AVAILABLE = True
except ImportError:
    torch = None
    open_clip = None  # type: ignore
    Image = None
    CLIP_AVAILABLE = False

# ─────────────────────────────────────────────────────────────────────────────
# CONFIGURATION & CONSTANTS
# ─────────────────────────────────────────────────────────────────────────────

# Environment setup
load_dotenv()
os.environ.setdefault("SSL_CERT_FILE", certifi.where())

# Logging configuration
logger = logging.getLogger(__name__)

# Image preprocessing constants
CLAHE_CLIP_LIMIT: float = 2.0
CLAHE_TILE_SIZE: int = 8
CANNY_THRESHOLD_LOW: int = 50
CANNY_THRESHOLD_HIGH: int = 150
HOUGH_THRESHOLD: int = 100
HOUGH_MIN_LINE_LENGTH: int = 100
HOUGH_MAX_LINE_GAP: int = 10
MAX_ROTATION_ANGLE: float = 0.5
ROTATION_DETECT_THRESHOLD: float = 45.0

# Gemini API constants
DEFAULT_GEMINI_MODEL: str = "gemini-2.5-flash"
DEFAULT_FALLBACK_MODEL: str = "gemini-2.5-flash-lite"
GEMINI_TIMEOUT: int = 30
MAX_GEMINI_RETRIES: int = 3
GEMINI_RETRY_DELAY: int = 3

# CLIP model constants
DEFAULT_CLIP_MODEL: str = "ViT-B-32"
DEFAULT_CLIP_PRETRAINED: str = "laion2b_s34b_b79k"
CLIP_EMBEDDING_METRIC: str = "cosine"
CLIP_EMBEDDING_NORMALIZED: bool = True

# VIN validation constants
MIN_VIN_LENGTH: int = 10
MAX_VIN_LENGTH: int = 20
STANDARD_VIN_LENGTH: int = 17
DEFAULT_UNKNOWN_VIN: str = "UNKNOWNVIN0"

# OCR output constants
OUTPUT_FILENAME: str = "agent2_output.json"
MULTIMODAL_OUTPUT_FILENAME: str = "agent2_multimodal_output.json"
EMBEDDING_PREVIEW_SIZE: int = 12
OUTPUT_DIR_ENV_KEY: str = "AGENT2_OUTPUT_DIR"

# ─────────────────────────────────────────────────────────────────────────────
# CUSTOM EXCEPTIONS
# ─────────────────────────────────────────────────────────────────────────────

class Agent2Exception(Exception):
    """Base exception for Agent 2 errors."""
    pass


class ImageProcessingError(Agent2Exception):
    """Raised when image preprocessing fails."""
    pass


class VisionExtractionError(Agent2Exception):
    """Raised when Gemini Vision API extraction fails."""
    pass


class CLIPEmbeddingError(Agent2Exception):
    """Raised when CLIP embedding generation fails."""
    pass


class CLIPUnavailableError(Agent2Exception):
    """Raised when CLIP is not installed but required."""
    pass


def _compact_multimodal_dump(result: "Agent2MultimodalOutput") -> dict[str, Any]:
    """Return a compact payload for file output without the full embedding vector."""
    payload = result.model_dump()
    clip = payload.get("clip_embedding")
    if clip and isinstance(clip, dict):
        vector = clip.get("embedding_vector") or []
        clip["embedding_vector_preview"] = vector[:EMBEDDING_PREVIEW_SIZE]
        clip["embedding_vector_length"] = len(vector)
        clip["embedding_vector"] = []
    return payload


def _get_output_dir() -> pathlib.Path:
    """Resolve output directory with env override and safe fallback."""
    env_dir = os.getenv(OUTPUT_DIR_ENV_KEY)
    if env_dir:
        output_dir = pathlib.Path(env_dir)
    else:
        output_dir = pathlib.Path(__file__).parent

    try:
        output_dir.mkdir(parents=True, exist_ok=True)
        return output_dir
    except OSError:
        fallback = pathlib.Path(tempfile.gettempdir()) / "sav_agent2_outputs"
        fallback.mkdir(parents=True, exist_ok=True)
        logger.warning("⚠️ Output dir unavailable, using fallback: %s", fallback)
        return fallback

# ─────────────────────────────────────────────────────────────────────────────
# PYDANTIC MODELS
# ─────────────────────────────────────────────────────────────────────────────

class DocumentType(str, Enum):
    """Enumeration of document types recognized by Agent 2."""
    REGISTRATION = "registration"
    INVOICE = "invoice"
    DASHBOARD = "dashboard"
    UNKNOWN = "unknown"


class VisionOutput(BaseModel):
    """
    OCR extraction result from Gemini Vision API.
    
    Attributes:
        document_type: Type of document identified (registration, invoice, etc.)
        vin: Vehicle Identification Number (10-20 characters after normalization)
        license_plate: Vehicle registration/license plate number
        make_model: Vehicle make and model (e.g., "Renault Clio")
        image_description: Detailed description of document content in French
        confidence_score: AI confidence in extraction accuracy (0.0-1.0)
    """
    document_type: DocumentType = Field(
        ..., 
        description="Type de document identifié"
    )
    vin: str = Field(
        ..., 
        description="Numéro d'identification du véhicule",
        min_length=MIN_VIN_LENGTH,
        max_length=MAX_VIN_LENGTH
    )
    license_plate: str = Field(
        ..., 
        description="Plaque d'immatriculation du véhicule"
    )
    make_model: str = Field(
        ..., 
        description="Marque et modèle du véhicule"
    )
    image_description: str = Field(
        ..., 
        description="Description détaillée du contenu du document en français"
    )
    confidence_score: float = Field(
        ..., 
        ge=0.0, 
        le=1.0, 
        description="Score de confiance dans l'extraction (0.0-1.0)"
    )
    mileage: Optional[int] = Field(
        None,
        description="Kilométrage du véhicule (nombre entier)"
    )
    language: Optional[str] = Field(
        None,
        description="Langue détectée dans le document (code ISO 639-1, ex: 'fr', 'en')"
    )


class ClipEmbeddingPayload(BaseModel):
    """
    Vector embedding generated by CLIP vision model.
    
    Ready for storage in PostgreSQL with pgvector extension.
    
    Attributes:
        embedding_model: Full model identifier (e.g., "open_clip:ViT-B-32:laion2b_s34b_b79k")
        embedding_dim: Vector dimension (typically 512 for ViT-B-32)
        embedding_vector: L2-normalized float vector for cosine similarity search
        metric: Distance metric expected by vector DB (default: cosine)
        normalized: Whether vector is L2-normalized (default: True)
        metadata: Associated OCR data and image information
    """
    embedding_model: str = Field(
        ..., 
        description="Identifiant complet du modèle CLIP utilisé"
    )
    embedding_dim: int = Field(
        ..., 
        ge=1, 
        description="Dimension du vecteur d'embedding"
    )
    embedding_vector: list[float] = Field(
        ..., 
        description="Vecteur CLIP normalisé (L2) prêt pour stockage pgvector"
    )
    metric: str = Field(
        default=CLIP_EMBEDDING_METRIC, 
        description="Métrique de distance attendue côté DB (cosine)"
    )
    normalized: bool = Field(
        default=CLIP_EMBEDDING_NORMALIZED, 
        description="Indique si le vecteur est L2-normalisé"
    )
    metadata: dict[str, Any] = Field(
        default_factory=dict, 
        description="Métadonnées OCR associées au vecteur"
    )


class Agent2MultimodalOutput(BaseModel):
    """
    Complete multimodal output from Agent 2.
    
    Combines OCR extraction with optional CLIP embeddings.
    CLIP is optional and degrades gracefully if unavailable.
    
    Attributes:
        ocr_result: VisionOutput with extracted structured data
        clip_embedding: Optional CLIP embedding payload for vector search
    """
    ocr_result: VisionOutput
    clip_embedding: ClipEmbeddingPayload | None = None

# ─────────────────────────────────────────────────────────────────────────────
# IMAGE PREPROCESSING (OpenCV)
# ─────────────────────────────────────────────────────────────────────────────

def preprocess_image(image_path: str) -> np.ndarray:
    """
    Optimize image for AI processing through grayscale, contrast enhancement, and deskewing.
    
    Pipeline:
      1. Load image and validate
      2. Convert to grayscale
      3. Apply CLAHE (Contrast Limited Adaptive Histogram Equalization)
      4. Detect and correct rotation via Hough lines
    
    Args:
        image_path: Absolute path to image file
        
    Returns:
        Preprocessed image as np.ndarray (grayscale, uint8)
        
    Raises:
        ImageProcessingError: If file not found, corrupted, or processing fails
    """
    logger.info(f"🛠️ Optimisation de l'image : {image_path}")
    
    if not os.path.exists(image_path):
        raise ImageProcessingError(f"Image introuvable : {image_path}")
        
    image = cv2.imread(image_path)
    if image is None:
        raise ImageProcessingError(f"Image corrompue ou format non supporté : {image_path}")

    # Convert to grayscale and enhance contrast
    gray = cv2.cvtColor(image, cv2.COLOR_BGR2GRAY)
    clahe = cv2.createCLAHE(clipLimit=CLAHE_CLIP_LIMIT, tileGridSize=(CLAHE_TILE_SIZE, CLAHE_TILE_SIZE))
    enhanced = clahe.apply(gray)
    
    # Detect and correct rotation angle
    enhanced = _apply_deskew(enhanced)
    
    return enhanced


def _apply_deskew(image: np.ndarray) -> np.ndarray:
    """
    Correct document rotation using Hough line detection.
    
    Args:
        image: Grayscale image (uint8)
        
    Returns:
        Deskewed image
    """
    try:
        edges = cv2.Canny(image, CANNY_THRESHOLD_LOW, CANNY_THRESHOLD_HIGH)
        lines = cv2.HoughLinesP(
            edges,
            rho=1,
            theta=np.pi / 180,
            threshold=HOUGH_THRESHOLD,
            minLineLength=HOUGH_MIN_LINE_LENGTH,
            maxLineGap=HOUGH_MAX_LINE_GAP
        )
        
        angle = 0.0
        if lines is not None and len(lines) > 0:
            angles = []
            for line in lines:
                x1, y1, x2, y2 = line[0]
                line_angle = np.degrees(np.arctan2(y2 - y1, x2 - x1))
                if abs(line_angle) < ROTATION_DETECT_THRESHOLD:
                    angles.append(line_angle)
            
            if angles:
                angle = np.median(angles)
        
        # Apply rotation if angle is significant
        if abs(angle) > MAX_ROTATION_ANGLE:
            h, w = image.shape[:2]
            center = (w // 2, h // 2)
            rotation_matrix = cv2.getRotationMatrix2D(center, angle, 1.0)
            rotated = cv2.warpAffine(
                image,
                rotation_matrix,
                (w, h),
                flags=cv2.INTER_CUBIC,
                borderValue=255
            )
            return rotated
        
        return image
    except Exception as e:
        logger.warning(f"⚠️ Deskewing failed, continuing with original: {e}")
        return image

# ─────────────────────────────────────────────────────────────────────────────
# VISION ENGINE (Gemini Vision API)
# ─────────────────────────────────────────────────────────────────────────────

def get_gemini_client() -> genai.Client:
    """
    Initialize and return Gemini API client.
    
    Returns:
        genai.Client configured with API key from environment
        
    Raises:
        VisionExtractionError: If GEMINI_API_KEY is not set
    """
    api_key = os.getenv("GEMINI_API_KEY")
    if not api_key:
        raise VisionExtractionError("GEMINI_API_KEY not found in environment (.env)")
    return genai.Client(api_key=api_key)


def _normalize_vin(raw_vin: Any) -> str:
    """
    Normalize VIN to comply with VisionOutput schema constraints.
    
    Rules:
      1. Try to extract standard 17-character VIN
      2. If not found, truncate to max 20 characters
      3. Return placeholder if input is invalid
    
    Args:
        raw_vin: Raw VIN from Gemini API (may be oversized or malformed)
        
    Returns:
        Normalized VIN string (10-20 chars)
    """
    if raw_vin is None:
        return DEFAULT_UNKNOWN_VIN

    raw_str = str(raw_vin).upper()

    # Priority: Extract standard 17-char VIN
    match_17 = re.search(r"\b[A-Z0-9]{17}\b", raw_str)
    if match_17:
        return match_17.group(0)

    # Fallback: Extract alphanumeric characters
    cleaned = "".join(ch for ch in raw_str if ch.isalnum())
    if not cleaned:
        return DEFAULT_UNKNOWN_VIN

    # Fallback: Truncate or validate length
    if len(cleaned) > MAX_VIN_LENGTH:
        return cleaned[:MAX_VIN_LENGTH]
    if len(cleaned) < MIN_VIN_LENGTH:
        return DEFAULT_UNKNOWN_VIN
    return cleaned


def _sanitize_vision_payload(raw_payload: dict[str, Any]) -> dict[str, Any]:
    """
    Clean Gemini Vision API JSON response before Pydantic validation.
    
    Handles:
      - Oversized VIN strings
      - Invalid confidence scores
      - Missing or unknown document types
      - Non-string fields
    
    Args:
        raw_payload: Raw JSON from Gemini API
        
    Returns:
        Validated and cleaned payload dict ready for VisionOutput()
    """
    payload = dict(raw_payload or {})

    # Normalize text fields
    payload["document_type"] = str(payload.get("document_type") or "unknown").lower()
    payload["vin"] = _normalize_vin(payload.get("vin"))
    payload["license_plate"] = str(payload.get("license_plate") or "unknown")
    payload["make_model"] = str(payload.get("make_model") or "unknown")
    payload["image_description"] = str(payload.get("image_description") or "")

    # Ensure confidence score is in valid range [0.0, 1.0]
    try:
        confidence = float(payload.get("confidence_score", 0.5))
    except (TypeError, ValueError):
        confidence = 0.5
    payload["confidence_score"] = max(0.0, min(1.0, confidence))

    # Sanitize mileage
    try:
        mileage_raw = payload.get("mileage")
        payload["mileage"] = int(re.sub(r'\D', '', str(mileage_raw))) if mileage_raw else None
    except (TypeError, ValueError):
        payload["mileage"] = None

    # Sanitize language
    lang_raw = str(payload.get("language") or "").strip().lower()
    if re.match(r"^[a-z]{2}$", lang_raw): # Basic 2-letter ISO code validation
        payload["language"] = lang_raw
    else:
        payload["language"] = None

    return payload


def extract_data_from_image(image_array: np.ndarray) -> VisionOutput:
    """
    Call Gemini Vision API to extract structured data from image.
    
    Features:
      - Automatic model fallback (tries primary, then fallback)
      - Retry logic for transient 503 errors
      - Validation error recovery with sanitization
    
    Args:
        image_array: Preprocessed image as np.ndarray (grayscale, uint8)
        
    Returns:
        VisionOutput with extracted document metadata
        
    Raises:
        VisionExtractionError: If all model attempts fail
    """
    # Encode image to JPEG bytes
    success, buffer = cv2.imencode('.jpg', image_array)
    if not success:
        raise ImageProcessingError("Failed to encode image to JPEG")
    image_bytes = buffer.tobytes()
    
    client = get_gemini_client()
    model_name = os.getenv("GEMINI_MODEL", DEFAULT_GEMINI_MODEL)
    fallback_model = os.getenv("GEMINI_FALLBACK_MODEL", DEFAULT_FALLBACK_MODEL)
    candidate_models = [m for m in [model_name, fallback_model] if m]
    
    system_prompt = (
        "Tu es un expert en vision automobile. Extrais précisément le type de document, le VIN, "
        "la plaque d'immatriculation, le modèle du véhicule, le kilométrage (en nombre entier) "
        "et la langue principale du document (code ISO 639-1, ex: 'fr', 'en'). Fournis aussi une description "
        "détaillée et professionnelle du contenu du document en français."
    )
    
    last_error: Exception | None = None

    # Try each model with retry logic
    for current_model in candidate_models:
        for attempt in range(MAX_GEMINI_RETRIES):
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
                
                # Try direct validation first, then with sanitization
                try:
                    return VisionOutput.model_validate_json(response.text)
                except ValidationError:
                    logger.debug(f"Validation error on {current_model}, attempting sanitization...")
                    parsed = json.loads(response.text)
                    sanitized = _sanitize_vision_payload(parsed)
                    return VisionOutput.model_validate(sanitized)
                    
            except Exception as e:
                last_error = e
                err_str = str(e)
                
                # Handle transient 503 errors (service overloaded)
                if "503" in err_str and attempt < MAX_GEMINI_RETRIES - 1:
                    logger.warning(f"⚠️ Service saturé (503) sur {current_model}. Retry {attempt+1}/{MAX_GEMINI_RETRIES}...")
                    time.sleep(GEMINI_RETRY_DELAY)
                    continue
                
                # Handle 404 errors (model not available)
                if "404" in err_str and current_model != fallback_model:
                    logger.warning(f"⚠️ Modèle {current_model} indisponible. Passage au fallback {fallback_model}...")
                    break
                
                raise VisionExtractionError(f"Gemini API error on {current_model}: {err_str}") from e

    # All models exhausted
    if last_error:
        raise VisionExtractionError(f"All Gemini models exhausted. Last error: {last_error}") from last_error
    raise VisionExtractionError("No Gemini models available for Agent 2")


# ─────────────────────────────────────────────────────────────────────────────
# CLIP EMBEDDINGS (OpenAI CLIP Vision Model)
# ─────────────────────────────────────────────────────────────────────────────

class CLIPRuntime:
    """Singleton wrapper for CLIP model with lazy initialization."""
    
    _instance: "CLIPRuntime | None" = None
    _model: Any = None
    _preprocess: Any = None
    _model_name: str = ""
    _dim: int = 0
    _device: str = "cpu"
    _instance_lock = threading.Lock()
    _init_lock = threading.Lock()
    
    @classmethod
    def get_instance(cls) -> "CLIPRuntime":
        """Get or create singleton CLIP runtime."""
        if cls._instance is None:
            with cls._instance_lock:
                if cls._instance is None:
                    cls._instance = cls()
        return cls._instance
    
    def initialize(self) -> None:
        """
        Load CLIP model on first access (lazy initialization).
        
        Raises:
            CLIPUnavailableError: If torch/open_clip not installed
        """
        if self._model is not None:
            return

        with self._init_lock:
            if self._model is not None:
                return
        
            if not CLIP_AVAILABLE:
                raise CLIPUnavailableError(
                    "CLIP dependencies not available. Install: pip install open-clip-torch torch pillow"
                )
        
            model_name = os.getenv("CLIP_MODEL_NAME", DEFAULT_CLIP_MODEL)
            pretrained = os.getenv("CLIP_PRETRAINED", DEFAULT_CLIP_PRETRAINED)
            self._device = "cuda" if torch.cuda.is_available() else "cpu"
        
            logger.info(f"📦 Loading CLIP model {model_name} ({pretrained}) on {self._device}...")
        
            model, _, preprocess = open_clip.create_model_and_transforms(
                model_name,
                pretrained=pretrained,
            )
            model = model.to(self._device)
            model.eval()
        
            self._model = model
            self._preprocess = preprocess
            self._model_name = f"open_clip:{model_name}:{pretrained}"
            # Get embedding dimension from model
            self._dim = int(getattr(model, "text_projection").shape[1])
        
            logger.info(f"✅ CLIP loaded. Dimension: {self._dim}, Device: {self._device}")
    
    @property
    def model(self) -> Any:
        """Get CLIP model (initializes on first access)."""
        if self._model is None:
            self.initialize()
        return self._model
    
    @property
    def preprocess(self) -> Any:
        """Get image preprocessing function."""
        if self._preprocess is None:
            self.initialize()
        return self._preprocess
    
    @property
    def model_name(self) -> str:
        """Get full model identifier."""
        if not self._model_name:
            self.initialize()
        return self._model_name
    
    @property
    def dimension(self) -> int:
        """Get embedding vector dimension."""
        if self._dim == 0:
            self.initialize()
        return self._dim
    
    @property
    def device(self) -> str:
        """Get computing device (cuda or cpu)."""
        if not self._device:
            self.initialize()
        return self._device


def build_clip_embedding_payload(image_path: str, ocr_result: VisionOutput) -> ClipEmbeddingPayload:
    """
    Generate CLIP embedding from image and OCR metadata.
    
    Process:
      1. Load CLIP runtime (lazy initialization)
      2. Read and preprocess image
      3. Generate 512-dim embedding
      4. L2-normalize for cosine similarity
      5. Validate dimension and NaN values
    
    Args:
        image_path: Absolute path to image file
        ocr_result: VisionOutput from Gemini extraction
        
    Returns:
        ClipEmbeddingPayload ready for pgvector storage
        
    Raises:
        CLIPEmbeddingError: If embedding generation fails
        CLIPUnavailableError: If CLIP is not installed
    """
    try:
        runtime = CLIPRuntime.get_instance()
        runtime.initialize()
        
        model = runtime.model
        preprocess = runtime.preprocess
        device = runtime.device
        expected_dim = runtime.dimension
        
        # Load and preprocess image
        image = Image.open(image_path).convert("RGB")
        image_tensor = preprocess(image).unsqueeze(0).to(device)
        
        # Generate embedding
        with torch.no_grad():
            embedding = model.encode_image(image_tensor)
            # L2 normalization for cosine similarity
            embedding = embedding / embedding.norm(dim=-1, keepdim=True)
        
        # Convert to list and validate
        vector = embedding[0].detach().cpu().numpy().astype(float).tolist()
        actual_dim = len(vector)
        
        if actual_dim != expected_dim:
            raise CLIPEmbeddingError(
                f"Dimension mismatch: expected {expected_dim}, got {actual_dim}"
            )
        
        if not all(np.isfinite(vector)):
            raise CLIPEmbeddingError("Embedding contains NaN or Inf values")
        
        return ClipEmbeddingPayload(
            embedding_model=runtime.model_name,
            embedding_dim=actual_dim,
            embedding_vector=vector,
            metric=CLIP_EMBEDDING_METRIC,
            normalized=CLIP_EMBEDDING_NORMALIZED,
            metadata={
                "document_type": ocr_result.document_type.value,
                "vin": ocr_result.vin,
                "license_plate": ocr_result.license_plate,
                "make_model": ocr_result.make_model,
                "ocr_confidence_score": ocr_result.confidence_score,
                "source_image_path": image_path,
            },
        )
    except CLIPUnavailableError:
        raise
    except Exception as e:
        raise CLIPEmbeddingError(f"CLIP embedding generation failed: {e}") from e

# ─────────────────────────────────────────────────────────────────────────────
# MAIN PROCESSING PIPELINE
# ─────────────────────────────────────────────────────────────────────────────

def run_agent2(image_path: str) -> VisionOutput:
    """
    Run Agent 2 pipeline: preprocess → OCR extraction → save output.
    
    Pipeline:
      1. Optimize image (grayscale, contrast, deskew)
      2. Extract structured data via Gemini Vision API
      3. Save result to agent2_output.json
    
    Args:
        image_path: Absolute path to image file
        
    Returns:
        VisionOutput with extracted document metadata
        
    Raises:
        ImageProcessingError: If preprocessing fails
        VisionExtractionError: If Gemini API fails
    """
    try:
        logger.info(f"🚀 Starting Agent 2 pipeline: {image_path}")
        
        # Step 1: Preprocess image
        optimized_img = preprocess_image(image_path)
        
        # Step 2: Extract data via Gemini
        result = extract_data_from_image(optimized_img)
        
        # Step 3: Save output
        output_path = _get_output_dir() / OUTPUT_FILENAME
        with open(output_path, "w", encoding="utf-8") as f:
            json.dump(result.model_dump(), f, indent=2, ensure_ascii=False)
        
        logger.info(f"✅ Agent 2 completed. Output: {output_path}")
        return result

    except (ImageProcessingError, VisionExtractionError, Agent2Exception):
        raise

    except Exception as e:
        logger.error(f"❌ Agent 2 pipeline failed: {e}", exc_info=True)
        raise Agent2Exception(f"Agent 2 processing failed: {e}") from e


def run_agent2_with_embedding(image_path: str) -> Agent2MultimodalOutput:
    """
    Run Agent 2 with optional CLIP embeddings (multimodal mode).
    
    Features:
      - OCR always runs (required)
      - CLIP optional (graceful fallback if unavailable)
      - Suitable for hybrid text + vector search applications
    
    Args:
        image_path: Absolute path to image file
        
    Returns:
        Agent2MultimodalOutput with OCR result and optional CLIP embedding
        
    Raises:
        Subclasses of Agent2Exception
        Note: Does NOT raise for CLIP failures (logged as warning instead)
    """
    logger.info(f"🚀 Starting Agent 2 multimodal pipeline: {image_path}")
    
    # Run OCR (required)
    ocr_result = run_agent2(image_path)
    clip_payload = None

    # Attempt CLIP embedding (optional)
    try:
        clip_payload = build_clip_embedding_payload(image_path, ocr_result)
        logger.info(f"✅ CLIP embedding generated (dim={clip_payload.embedding_dim})")
    except CLIPUnavailableError as e:
        logger.warning(f"⚠️ CLIP not available: {e}")
    except CLIPEmbeddingError as e:
        logger.warning(f"⚠️ CLIP embedding failed (continuing without): {e}")

    result = Agent2MultimodalOutput(
        ocr_result=ocr_result,
        clip_embedding=clip_payload,
    )

    output_path = _get_output_dir() / MULTIMODAL_OUTPUT_FILENAME
    with open(output_path, "w", encoding="utf-8") as f:
        json.dump(_compact_multimodal_dump(result), f, indent=2, ensure_ascii=False)
    logger.info(f"✅ Agent 2 multimodal output saved: {output_path}")

    return result


# ─────────────────────────────────────────────────────────────────────────────
# CLI INTERFACE
# ─────────────────────────────────────────────────────────────────────────────

if __name__ == "__main__":
    import sys
    
    if len(sys.argv) > 1:
        image_file = sys.argv[1]
        try:
            result = run_agent2(image_file)
            print(f"\n✅ Success: {result.model_dump_json(indent=2)}")
        except Agent2Exception as e:
            print(f"\n❌ Error: {e}")
            sys.exit(1)
    else:
        print("Agent 2 — Vision & OCR Processing")
        print("=" * 50)
        print("\nUsage: python agent2_vision.py <image_path>")
        print("\nExamples:")
        print("  python agent2_vision.py /path/to/invoice.jpg")
        print("  python agent2_vision.py /path/to/registration.png")
        print("\nSupported formats: JPG, PNG, BMP, TIFF")
        print("\nOutput: Generates agent2_output.json in the same directory")
