from app.schemas.domain import MatchResult, ExtractedCaseContext

class Safeguards:
    @staticmethod
    def determine_response_mode(match_result: MatchResult, context: ExtractedCaseContext) -> str:
        """
        Deterministic safeguard logic to decide if we can answer fully.
        """
        # If critical context is missing:
        if not context.issue_summary or len(context.issue_summary) < 5:
            return "follow_up_request"
            
        # Match evaluations
        if match_result.match_status == "strong_match":
            return "complete_response"
            
        if match_result.match_status == "weak_match":
            # Check if we have enough entities to still risk a response or if we should ask for more info
            if context.key_entities.get("vin") or context.key_entities.get("model"):
                return "complete_response"
            return "follow_up_request"
            
        return "escalation"
