import tempfile
import os
import logging
from typing import Any
from fastapi import APIRouter, HTTPException, UploadFile, File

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
from app.agents.agent7_relance import run_agent_followup
from app.services.ticket_store import get_ticket_store
from app.core.config import get_settings
import json
import uuid
import os

router = APIRouter()
logger = logging.getLogger(__name__)

@router.get("/health")
def health_check() -> Any:
    # A quick health check
    settings_ok = True
    try:
        from app.core.config import get_settings
        get_settings()
    except Exception:
        settings_ok = False
        
    return {
        "status": "online",
        "service": "agent-5-oussama",
        "ollama_configured": settings_ok
    }

@router.get("/tickets")
async def list_tickets():
    """List all tickets from the email store"""
    store = get_ticket_store()
    return store.get_all()

@router.delete("/tickets/{ticket_id}")
async def delete_ticket_endpoint(ticket_id: str):
    """Delete a ticket"""
    store = get_ticket_store()
    if store.delete(ticket_id):
        return {"success": True}
    raise HTTPException(status_code=404, detail="Ticket not found")

@router.post("/tickets/{ticket_id}")
async def update_ticket_endpoint(ticket_id: str, updates: dict):
    """Update a ticket"""
    store = get_ticket_store()
    updated = store.update(ticket_id, updates)
    if updated:
        return updated
    raise HTTPException(status_code=404, detail="Ticket not found")

@router.post("/tickets/clear")
async def clear_tickets_endpoint():
    """Clear all tickets"""
    store = get_ticket_store()
    store.clear()
    return {"success": True}

@router.get("/settings/email")
async def get_email_setting():
    """Get the current listening email"""
    settings = get_settings()
    return {"email": settings.listening_email}

@router.post("/settings/email")
async def update_email_setting(data: dict):
    """Update the listening email (in-memory for this demo)"""
    new_email = data.get("email")
    if not new_email:
         raise HTTPException(status_code=400, detail="Email is required")
    settings = get_settings()
    settings.listening_email = new_email
    return {"email": settings.listening_email}

@router.post("/webhook/email")
async def email_webhook(payload: dict):
    """
    Webhook endpoint to receive emails.
    Expected payload: {"sender": str, "subject": str, "body": str}
    """
    sender = payload.get("sender", "Unknown Sender")
    subject = payload.get("subject", "No Subject")
    body = payload.get("body", "")
    
    if not body:
         raise HTTPException(status_code=400, detail="Email body is required")

    # Reuse extraction logic from process_ticket but simplified for initial ingest
    llm = get_llm_provider()
    extraction_prompt = f"""Extract context from this SAV ticket email. Output pure JSON format (NO backticks).
    If an entity like 'vin' is not found, use null or an empty string.
    Message: '{body}'
    JSON SCHEMA:
    {{
        "issue_summary": "Short 1 sentence summary", 
        "urgency": "low/medium/high", 
        "key_entities": {{
            "vin": "17-char VIN if present", 
            "model": "vehicle model", 
            "mileage": "mileage as number if found",
            "year": "manufacturing year if found"
        }}
    }}"""
    
    try:
        context_str = llm.generate_draft(extraction_prompt)
        extracted_json = json.loads(context_str)
    except Exception as e:
        logger.warning(f"Initial extraction failed: {e}")
        extracted_json = {"issue_summary": body[:50], "urgency": "medium", "key_entities": {}}
    
    key_ents = extracted_json.get("key_entities", {})
    
    # Create the ticket in our store
    store = get_ticket_store()
    new_ticket = store.add({
        "customerName": sender,
        "customer_message": body,
        "subject": subject,
        "vin": key_ents.get("vin", ""),
        "model": key_ents.get("model", ""),
        "mileage": key_ents.get("mileage", ""),
        "status": "pending",
        "language": detect_language(body)
    })
    
    return {"success": True, "ticket": new_ticket}


@router.post("/ingest", response_model=IngestDocumentResponse)
async def ingest_document(file: UploadFile = File(...)):
    """Ingest a file into the knowledge base vector store"""
    pipe = get_ingestion_pipeline()
    tmp_path = None
    try:
        # Save temp file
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

@router.post("/process", response_model=ProcessResponse)
def process_ticket(request: ProcessRequest):
    """End-to-End Pipeline for Agent 5"""
    print(f"DEBUG: Processing ticket for message: {request.customer_message[:20]}...")
    try:
        # 1. Basic pre-processing + Extract context (using Gemini LLM for smart extraction MVP)
        llm = get_llm_provider()
        extraction_prompt = f"""Extract context from this SAV ticket. Output pure JSON format (NO backticks).
        If an entity like 'vin' is not found, use null or an empty string.
        Message: '{request.customer_message}'
        JSON SCHEMA:
        {{
            "issue_summary": "Short 1 sentence summary", 
            "urgency": "low/medium/high", 
            "key_entities": {{
                "vin": "17-char VIN if present", 
                "model": "vehicle model", 
                "mileage": "mileage as number if found",
                "year": "manufacturing year if found"
            }}
        }}"""
        
        context_str = llm.generate_draft(extraction_prompt)
        extracted_json: dict = {}
        try:
            # Response already cleaned by generate_draft/clean_response
            extracted_json = json.loads(context_str)
        except json.JSONDecodeError:
            extracted_json = {"issue_summary": request.customer_message[:50], "urgency": "medium", "key_entities": {}}
        
        key_ents = extracted_json.get("key_entities")
        if not isinstance(key_ents, dict):
            key_ents = {}
            
        # Prioritize manual input from form if provided
        if request.vin and request.vin.strip(): 
            key_ents["vin"] = request.vin.strip()
        if request.model and request.model.strip(): 
            key_ents["model"] = request.model.strip()
        
        extracted_json["key_entities"] = key_ents
        
        detected_lang = request.language_override or detect_language(request.customer_message)
        context = ExtractedCaseContext(
            detected_language=detected_lang,
            issue_summary=extracted_json.get("issue_summary", ""),
            urgency=extracted_json.get("urgency", "medium"),
            key_entities=extracted_json.get("key_entities", {})
        )

        # 2. Agent 5 Retrieval
        agent5 = get_agent5_retrieval()
        match_result = agent5.process_matching(context, request.customer_message)

        # 3. Safeguards Business Logic
        mode = Safeguards.determine_response_mode(match_result, context)

        # 4. Response Generation
        generator = get_response_generator()
        reply = generator.generate(request.customer_message, context, match_result, mode, request.language_override)

        # 5. Agent 7 Relance Integration (New)
        agent7_result = None
        if mode == "follow_up_request":
            missing_fields = []
            if not context.key_entities.get("vin"):
                missing_fields.append("vin")
            
            if missing_fields:
                try:
                    # Mocking agent outputs for agent7 compatibility
                    agent1_out = {"langue_detectee": context.detected_language}
                    agent2_out = {} # No image data yet
                    agent4_out = {"missing_fields": missing_fields, "validation_details": {f: "MISSING" for f in missing_fields}}
                    
                    gemini_key = os.getenv("GEMINI_API_KEY")
                    agent7_result = run_agent_followup(
                        api_key=gemini_key,
                        agent_1_output=agent1_out,
                        agent_2_output=agent2_out,
                        agent_4_output=agent4_out
                    )
                except Exception as e:
                    logger.warning(f"Agent 7 relance failed: {e}")

        response_payload = ProcessResponse(
            detected_language=context.detected_language,
            normalized_context=context,
            match_result=match_result,
            response_draft=reply,
            status_path_taken=mode,
            agent7_result=agent7_result
        )
        
        # Save trace to MinIO
        minio_client = get_minio_client()
        interaction_id = str(uuid.uuid4())
        trace_data = {
            "interaction_id": interaction_id,
            "request": request.model_dump(),
            "context": context.model_dump(),
            "match_result": match_result.model_dump(),
            "response_draft": reply,
            "mode": mode
        }
        minio_client.save_json(f"traces/{interaction_id}.json", trace_data)
        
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
    full AI reply.  Useful for testing / debugging the matching pipeline.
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

        # Run Agent5 matching only
        agent5 = get_agent5_matching()
        match_result = agent5.match(context, request.customer_message)

        return match_result
    except Exception as e:
        logger.error(f"Match error: {str(e)}", exc_info=True)
        raise HTTPException(status_code=500, detail=str(e))

