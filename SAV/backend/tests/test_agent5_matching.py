import pytest
from unittest.mock import MagicMock, patch

from app.agents.agent5_matching import Agent5Matching
from app.schemas.domain import ExtractedCaseContext, RetrievalResult


# ─────────────────────────────────────────────
# FIXTURES
# ─────────────────────────────────────────────

@pytest.fixture
def mock_settings():
    mock = MagicMock()
    mock.top_k_retrieval = 3
    mock.strong_match_threshold = 0.8
    mock.weak_match_threshold = 0.5
    return mock


@pytest.fixture
def mock_vector_store():
    mock = MagicMock()
    return mock


@pytest.fixture
def agent5(mock_settings, mock_vector_store):
    with patch("app.agents.agent5_matching.get_settings", return_value=mock_settings), \
         patch("app.agents.agent5_matching.get_vector_store", return_value=mock_vector_store):
        return Agent5Matching()


# ─────────────────────────────────────────────
# UNIT TEST — build query
# ─────────────────────────────────────────────

def test_build_query():
    context = ExtractedCaseContext(
        detected_language="en",
        issue_summary="engine failure",
        urgency="high",
        key_entities={"vin": "123", "model": "Peugeot"}
    )

    query = Agent5Matching._build_query(context, "car stopped working")

    assert "engine failure" in query
    assert "VIN:123" in query
    assert "Peugeot" in query
    assert "car stopped working" in query


# ─────────────────────────────────────────────
# UNIT TEST — rerank (entity boost)
# ─────────────────────────────────────────────

def test_rerank_with_vin_boost(agent5):
    context = ExtractedCaseContext(
        detected_language="en",
        issue_summary="",
        urgency="",
        key_entities={"vin": "ABC123"}
    )

    results = [
        RetrievalResult(source_id="1", content="no match", score=0.6, metadata={}),
        RetrievalResult(source_id="2", content="contains ABC123", score=0.6, metadata={})
    ]

    reranked = agent5._rerank(results, context)

    # result with VIN should be boosted and come first
    assert reranked[0].source_id == "2"
    assert reranked[0].score > 0.6


# ─────────────────────────────────────────────
# UNIT TEST — classification
# ─────────────────────────────────────────────

def test_classify_strong(agent5):
    results = [RetrievalResult(source_id="1", content="x", score=0.9, metadata={})]

    status, reasoning = agent5._classify(0.9, results, None)

    assert status == "strong_match"
    assert "High-confidence" in reasoning


def test_classify_weak(agent5):
    results = [RetrievalResult(source_id="1", content="x", score=0.6, metadata={})]

    status, reasoning = agent5._classify(0.6, results, None)

    assert status == "weak_match"


def test_classify_no_match(agent5):
    results = [RetrievalResult(source_id="1", content="x", score=0.2, metadata={})]

    status, reasoning = agent5._classify(0.2, results, None)

    assert status == "no_match"


# ─────────────────────────────────────────────
# INTEGRATION TEST — full match pipeline
# ─────────────────────────────────────────────

def test_match_pipeline(agent5, mock_vector_store):
    context = ExtractedCaseContext(
        detected_language="en",
        issue_summary="engine issue",
        urgency="high",
        key_entities={"model": "Peugeot"}
    )

    mock_vector_store.search.return_value = [
        RetrievalResult(source_id="doc1", content="Peugeot engine issue", score=0.7, metadata={}),
        RetrievalResult(source_id="doc2", content="other car", score=0.4, metadata={}),
    ]

    result = agent5.match(context, "car problem")

    assert result.match_status in ["strong_match", "weak_match", "no_match"]
    assert len(result.top_matches) > 0
    assert isinstance(result.confidence_score, float)


# ─────────────────────────────────────────────
# EDGE CASE — no results
# ─────────────────────────────────────────────

def test_match_no_results(agent5, mock_vector_store):
    context = ExtractedCaseContext(
        detected_language="en",
        issue_summary="",
        urgency="",
        key_entities={}
    )

    mock_vector_store.search.return_value = []

    result = agent5.match(context, "random message")

    assert result.match_status == "no_match"
    assert result.confidence_score == 0.0
    assert result.top_matches == []