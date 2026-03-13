from app.services.vectorstore.chroma_store import get_vector_store
from app.schemas.domain import MatchResult, ExtractedCaseContext
from app.core.config import get_settings

class Agent5Retrieval:
    def __init__(self):
        self.vector_store = get_vector_store()
        self.settings = get_settings()

    def process_matching(self, context: ExtractedCaseContext, customer_message: str) -> MatchResult:
        """
        Agent 5 Core Logic:
        1. Formulate search query from context
        2. Retrieve from vector DB
        3. Apply configurable thresholds to determine match status
        """
        
        # Build a robust query from the structured context and raw message
        search_query = f"{context.issue_summary}. {customer_message}"
        
        # Execute search
        results = self.vector_store.search(search_query, top_k=self.settings.top_k_retrieval)
        
        if not results:
            return MatchResult(
                match_status="no_match",
                confidence_score=0.0,
                top_matches=[],
                reasoning="No similar cases or knowledge base articles found."
            )
            
        # Evaluation based on top score
        top_score = results[0].score
        
        status = "no_match"
        reasoning = "Retrieved evidence confidence is below acceptable threshold."
        
        if top_score >= self.settings.strong_match_threshold:
            status = "strong_match"
            reasoning = "High confidence match found with historical cases or KB."
        elif top_score >= self.settings.weak_match_threshold:
            status = "weak_match"
            reasoning = "Partial match found. Proceed with caution."
            
        return MatchResult(
            match_status=status,
            confidence_score=top_score,
            top_matches=results,
            reasoning=reasoning
        )

_agent5 = Agent5Retrieval()
def get_agent5_retrieval() -> Agent5Retrieval:
    return _agent5
