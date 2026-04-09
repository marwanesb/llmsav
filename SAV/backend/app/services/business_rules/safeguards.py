from app.schemas.domain import MatchResult, ExtractedCaseContext

class Safeguards:
    @staticmethod
    def determine_response_mode(match_result: MatchResult, context: ExtractedCaseContext) -> str:
        """
        Deterministic safeguard logic to decide if we can answer fully.
        """
        # 1. Critical context check (Issue must be described)
        if not context.issue_summary or len(context.issue_summary) < 5:
            return "follow_up_request"
            
        # 2. Mandatory entities check (VIN)
        # If VIN is missing (None, empty, or just whitespace), we ALWAYS trigger a follow-up request
        vin = context.key_entities.get("vin")
        if not vin or str(vin).strip().lower() in ["", "none", "null", "undefined"]:
            return "follow_up_request"

        # 3. Match evaluations
        if match_result.match_status == "strong_match":
            return "complete_response"
            
        if match_result.match_status == "weak_match":
            # If it's a weak match, we only proceed if we have a VIN (already checked above) and a model
            if context.key_entities.get("model"):
                return "complete_response"
            return "follow_up_request"
            
        return "escalation"
