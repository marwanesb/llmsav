import json
from app.services.llm.provider import get_llm_provider
from app.schemas.domain import ExtractedCaseContext, MatchResult, GeneratedReply
from app.services.lang.detector import detect_language

# A simple system prompt wrapper for the generation
PROMPT_TEMPLATE = """You are a professional SAV (Service Après-Vente / Customer Service) Automobile Agent.
Your task is to draft a comprehensive, multi-paragraph customer response based on the provided context, matching historical cases, and rules.

Customer Language: {language}
Customer Issue Summary: {issue_summary}
Urgency: {urgency}
Key Entities: {entities}

Matching Historical Data (Evidence):
{evidence}

Action Mode: {mode}

Rules:
1. Provide the response strictly in the customer's language ({language}).
2. Maintain a professional, empathetic, and clear tone.
3. Your response MUST be a complete email with at least 3-4 paragraphs. Do not stop mid-sentence.
4. Always acknowledge the specific issue and vehicle details (e.g. Model, VIN, Mileage) in the first or second paragraph.
5. If mode is 'follow_up_request', ask politely for the missing information to proceed.
6. If mode is 'complete_response', draft a detailed helpful reply based ONLY on the evidence provided. 
7. If mode is 'escalation', clearly explain that the case is being escalated to the advanced support team and that they will be contacted shortly for next steps. Do not invent troubleshooting steps if escalating.
8. Always end the email with the signature:
"Sincerely,
Your SAV Automobile Team"

Output your response starting with the appropriate greeting (e.g., "Dear Customer," or "Chère/Cher Client,").
"""

class ResponseGenerator:
    def __init__(self):
        self.llm_provider = get_llm_provider()

    def generate(self, customer_message: str, context: ExtractedCaseContext,
                 match_result: MatchResult, response_mode: str, language_override: str = None) -> GeneratedReply:
        
        # 1. Determine Output Language
        target_lang = language_override
        if not target_lang:
            # Fallback to detected language from context or message itself
            target_lang = context.detected_language or detect_language(customer_message)
            
        # 2. Format Evidence
        evidence_texts = []
        for i, match in enumerate(match_result.top_matches):
            evidence_texts.append(f"Case {i+1} (Score: {match.score:.2f}): {match.content}")
        evidence_str = "\n".join(evidence_texts) if evidence_texts else "None"
        
        # 3. Build Prompt
        prompt = PROMPT_TEMPLATE.format(
            language=target_lang,
            issue_summary=context.issue_summary,
            urgency=context.urgency,
            entities=json.dumps(context.key_entities),
            evidence=evidence_str,
            mode=response_mode
        )
        
        # 4. Invoke LLM
        response_text = self.llm_provider.generate_draft(prompt)
        
        # 5. Compile Result
        return GeneratedReply(
            response_text=response_text,
            mode=response_mode,
            evidence_summary=f"Used {len(match_result.top_matches)} retrieved cases to inform the response."
        )

_generator = ResponseGenerator()
def get_response_generator() -> ResponseGenerator:
    return _generator
