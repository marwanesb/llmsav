"""
agent5_retrieval.py — thin service wrapper around Agent5Matching.

The matching logic lives in app.agents.agent5_matching.
This module stays as the singleton entry-point used by endpoints.py.
"""

from app.agents.agent5_matching import get_agent5_matching, Agent5Matching


def get_agent5_retrieval() -> Agent5Matching:
    """Return the shared Agent5Matching singleton."""
    return get_agent5_matching()
