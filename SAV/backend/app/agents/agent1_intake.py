"""
Agent 1 - Intake & Reception Wrapper
Routes the raw input into the robust agent1_reception module.
"""
from app.agents.agent1_reception import parse_email, Agent1Request, Agent1Response

def run_intake(raw_email_text: str) -> Agent1Response:
    """Runs the Intake Agent pipeline for incoming messages."""
    request = Agent1Request(text=raw_email_text)
    return parse_email(request)