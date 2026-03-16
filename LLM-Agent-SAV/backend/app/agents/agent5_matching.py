"""
Agent 5 – Historical Ticket Matching
=====================================
Performs semantic similarity search against the ChromaDB vector store and
assigns a confidence tier (strong / weak / no_match) to each incoming ticket.

Key features
------------
* Builds an enriched query from the structured ExtractedCaseContext + raw message.
* Entity-aware re-ranking: boosts scores when VIN / model found in chunk metadata.
* Configurable thresholds pulled from app.core.config (no magic numbers here).
* Returns a rich MatchResult with per-hit scores, source IDs, and a human-readable
  reasoning string so the frontend can render everything without extra computation.
"""

from __future__ import annotations

import logging
from typing import List

from app.core.config import get_settings
from app.schemas.domain import ExtractedCaseContext, MatchResult, RetrievalResult
from app.services.vectorstore.chroma_store import get_vector_store

logger = logging.getLogger(__name__)

# --------------------------------------------------------------------------- #
# Constants                                                                   #
# --------------------------------------------------------------------------- #

ENTITY_BOOST = 0.08          # score bump when VIN / model found in chunk metadata
MAX_SCORE: float = 1.0


# --------------------------------------------------------------------------- #
# Agent class                                                                 #
# --------------------------------------------------------------------------- #

class Agent5Matching:
    def __init__(self) -> None:
        self.settings = get_settings()
        self.vector_store = get_vector_store()

    def match(
        self,
        context: ExtractedCaseContext,
        customer_message: str,
    ) -> MatchResult:
        """
        Run the full matching pipeline and return a MatchResult.

        Steps
        -----
        1. Build a rich search query.
        2. Retrieve top-K chunks from ChromaDB.
        3. Apply entity-aware re-ranking.
        4. Determine match tier from the top score.
        5. Build and return MatchResult.
        """
        query = self._build_query(context, customer_message)
        logger.info("Agent5: running similarity search | query_len=%d", len(query))

        raw_results: List[RetrievalResult] = self.vector_store.search(
            query, top_k=self.settings.top_k_retrieval
        )

        if not raw_results:
            return MatchResult(
                match_status="no_match",
                confidence_score=0.0,
                top_matches=[],
                reasoning=(
                    "No similar cases or knowledge-base articles were found. "
                    "The knowledge base may be empty — consider ingesting historical tickets."
                ),
            )

        # Entity-aware re-ranking
        reranked = self._rerank(raw_results, context)

        top_score = reranked[0].score
        match_status, reasoning = self._classify(top_score, reranked, context)

        return MatchResult(
            match_status=match_status,
            confidence_score=float(round(float(top_score), 4)),
            top_matches=reranked,
            reasoning=reasoning,
        )

    # Alias kept for backward-compat with agent5_retrieval.py
    def process_matching(
        self,
        context: ExtractedCaseContext,
        customer_message: str,
    ) -> MatchResult:
        return self.match(context, customer_message)

    # ------------------------------------------------------------------ #
    # Private helpers                                                      #
    # ------------------------------------------------------------------ #

    @staticmethod
    def _build_query(context: ExtractedCaseContext, customer_message: str) -> str:
        """
        Combine structured context fields with the raw message to form a rich
        query that maximises embedding recall for the relevant chunks.
        """
        parts: List[str] = []

        if context.issue_summary:
            parts.append(context.issue_summary)

        if context.urgency:
            parts.append(f"urgency:{context.urgency}")

        entities = context.key_entities or {}
        if entities.get("vin"):
            parts.append(f"VIN:{entities['vin']}")
        if entities.get("model"):
            parts.append(entities["model"])
        if entities.get("year"):
            parts.append(str(entities["year"]))
        if entities.get("mileage"):
            parts.append(f"{entities['mileage']} km")

        # Always include the raw customer message — most information lives here
        parts.append(customer_message)

        return " | ".join(parts)

    def _rerank(
        self,
        results: List[RetrievalResult],
        context: ExtractedCaseContext,
    ) -> List[RetrievalResult]:
        """
        Apply entity-aware score bonuses, re-sort, and return.

        A chunk's score is boosted if:
        * Its metadata contains a matching VIN (exact match, case-insensitive).
        * Its metadata contains a matching model string (substring match).
        """
        entities = context.key_entities or {}
        vin_lower = (entities.get("vin") or "").strip().lower()
        model_lower = (entities.get("model") or "").strip().lower()

        reranked: List[RetrievalResult] = []
        for r in results:
            boosted_score: float = float(r.score)
            meta = {k: str(v).lower() for k, v in (r.metadata or {}).items()}
            meta_text = r.content.lower()

            if vin_lower and (
                vin_lower in meta.get("vin", "")
                or vin_lower in meta_text
            ):
                boosted_score = min(MAX_SCORE, boosted_score + ENTITY_BOOST)
                logger.debug("Agent5 re-rank: VIN match boost on source '%s'", r.source_id)

            if model_lower and model_lower in meta_text:
                boosted_score = min(MAX_SCORE, boosted_score + ENTITY_BOOST)
                logger.debug("Agent5 re-rank: model match boost on source '%s'", r.source_id)

            # Create a new RetrievalResult with the adjusted score
            reranked.append(
                RetrievalResult(
                    source_id=r.source_id,
                    content=r.content,
                    score=float(round(boosted_score, 4)),
                    metadata=r.metadata,
                )
            )

        reranked.sort(key=lambda x: x.score, reverse=True)
        return reranked

    def _classify(
        self,
        top_score: float,
        results: List[RetrievalResult],
        context: ExtractedCaseContext,
    ) -> tuple[str, str]:
        """
        Map the top relevance score to a tier and build a human-readable
        reasoning string for use in the UI.
        """
        cfg = self.settings
        pct = float(round(float(top_score) * 100, 1))
        top_source = results[0].source_id if results else "unknown"
        n = len(results)

        if top_score >= cfg.strong_match_threshold:
            status = "strong_match"
            reasoning = (
                f"High-confidence match found ({pct}% similarity). "
                f"Top source: '{top_source}'. "
                f"{n} relevant chunk(s) retrieved. "
                "A complete AI response has been generated based on historical resolution data."
            )
        elif top_score >= cfg.weak_match_threshold:
            status = "weak_match"
            reasoning = (
                f"Partial match found ({pct}% similarity). "
                f"Top source: '{top_source}'. "
                f"{n} chunk(s) retrieved with moderate evidence. "
                "The AI response includes available context but may require agent follow-up."
            )
        else:
            status = "no_match"
            reasoning = (
                f"No sufficiently similar case found (best score: {pct}%). "
                "This appears to be a novel ticket type. "
                "The response is based purely on the customer's message without KB evidence."
            )

        return status, reasoning


# --------------------------------------------------------------------------- #
# Singleton accessor                                                          #
# --------------------------------------------------------------------------- #

_agent5_matching: Agent5Matching | None = None


def get_agent5_matching() -> Agent5Matching:
    """Lazy singleton — initialised once on first call."""
    global _agent5_matching
    if _agent5_matching is None:
        _agent5_matching = Agent5Matching()
    return _agent5_matching