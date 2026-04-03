from app.services.response.generator import get_response_generator
from app.schemas.domain import ExtractedCaseContext, MatchResult

context = ExtractedCaseContext(
    detected_language="English",
    issue_summary="The air conditioning stopped working last week, with the fan blowing only warm air, after a recent service.",
    urgency="Medium",
    key_entities={"vin": "ZFA3120000J123477", "model": "Fiat 500", "mileage": "28000"}
)
match = MatchResult(match_status="no_match", confidence_score=0.0, top_matches=[], reasoning="")

generator = get_response_generator()
reply = generator.generate(
    customer_message="Good morning, my name is Jean sacher I have a 2019 Fiat 500... air conditioning stopped",
    context=context,
    match_result=match,
    response_mode="escalation",
    language_override="English"
)

print("--- GENERATED REPLY ---")
print(reply.response_text)
print("-----------------------")
