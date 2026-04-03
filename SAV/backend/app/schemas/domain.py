from pydantic import BaseModel, Field
from typing import List, Dict, Any, Optional

class ProcessRequest(BaseModel):
    customer_message: str = Field(..., min_length=10, description="The incoming customer message")
    vin: Optional[str] = Field(None, description="Vehicle Identification Number")
    model: Optional[str] = Field(None, description="Vehicle Model")
    mileage: Optional[int] = Field(None, description="Vehicle mileage")
    language_override: Optional[str] = Field(None, description="Force a specific response language")
    category: Optional[str] = Field(None, description="Optional ticket category")

class TicketInput(ProcessRequest):
    pass

class ExtractedCaseContext(BaseModel):
    detected_language: str
    issue_summary: str
    urgency: str
    key_entities: Dict[str, Any]

class RetrievalResult(BaseModel):
    source_id: str
    content: str
    score: float
    metadata: Dict[str, Any]

class MatchResult(BaseModel):
    match_status: str = Field(..., description="strong_match, weak_match, or no_match")
    confidence_score: float
    top_matches: List[RetrievalResult] = []
    reasoning: str

class GeneratedReply(BaseModel):
    response_text: str
    mode: str = Field(..., description="complete_response, follow_up_request, escalation")
    evidence_summary: Optional[str] = None

class ProcessResponse(BaseModel):
    detected_language: str
    normalized_context: ExtractedCaseContext
    match_result: MatchResult
    response_draft: GeneratedReply
    status_path_taken: str
    agent7_result: Optional[Dict[str, Any]] = None

class IngestDocumentRequest(BaseModel):
    file_path: str
    metadata: Optional[Dict[str, Any]] = None

class IngestDocumentResponse(BaseModel):
    success: bool
    chunks_indexed: int
    source_id: str
    errors: Optional[str] = None
