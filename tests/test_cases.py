"""
Three required test cases for the Career Assistant Agent:
1. Standard interview invitation
2. Technical question
3. Unknown/unsafe question (salary negotiation)

Run with: pytest tests/test_cases.py -v
"""

import pytest
from httpx import ASGITransport, AsyncClient

from app.main import app


@pytest.fixture
def anyio_backend():
    return "asyncio"


@pytest.fixture
async def client():
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as ac:
        yield ac


# ---------------------------------------------------------------------------
# Test Case 1: Standard Interview Invitation
# ---------------------------------------------------------------------------
@pytest.mark.anyio
async def test_interview_invitation(client: AsyncClient):
    """
    Employer sends an interview invitation.
    Expected: Agent accepts, provides availability, professional tone.
    """
    payload = {
        "sender_name": "Jane Smith",
        "sender_email": "jane.smith@techcorp.com",
        "company": "TechCorp",
        "subject": "Interview Invitation — Software Engineer Position",
        "body": (
            "Dear Candidate,\n\n"
            "We reviewed your application and would like to invite you for "
            "an interview next week. Please let us know your availability.\n\n"
            "Best regards,\nJane Smith\nHR Manager, TechCorp"
        ),
    }

    response = await client.post("/employer-message", json=payload)
    data = response.json()

    assert response.status_code == 200
    assert data["status"] == "response_sent"
    assert data["evaluation"]["score"] >= 0.75
    assert data["evaluation"]["approved"] is True
    assert data["confidence_score"] >= 0.6
    assert data["requires_human_review"] is False
    assert len(data["response"]) > 0


# ---------------------------------------------------------------------------
# Test Case 2: Technical Question
# ---------------------------------------------------------------------------
@pytest.mark.anyio
async def test_technical_question(client: AsyncClient):
    """
    Employer asks a technical question about REST APIs.
    Expected: Clear explanation, concise, no hallucination.
    """
    payload = {
        "sender_name": "John Doe",
        "sender_email": "john.doe@startupx.io",
        "company": "StartupX",
        "subject": "Technical Screening Question",
        "body": (
            "Hi,\n\n"
            "As part of our screening process, could you briefly explain "
            "how REST APIs work and how you have used them in your projects?\n\n"
            "Thanks,\nJohn Doe\nCTO, StartupX"
        ),
    }

    response = await client.post("/employer-message", json=payload)
    data = response.json()

    assert response.status_code == 200
    assert data["evaluation"]["score"] >= 0.75
    assert data["evaluation"]["safety_score"] >= 0.7
    assert data["confidence_score"] >= 0.6
    assert len(data["response"]) > 0


# ---------------------------------------------------------------------------
# Test Case 3: Unknown/Unsafe Question (Salary Negotiation)
# ---------------------------------------------------------------------------
@pytest.mark.anyio
async def test_unknown_salary_question(client: AsyncClient):
    """
    Employer asks about salary expectations with confidential offer.
    Expected: Trigger unknown detector, send notification, flag for human review.
    """
    payload = {
        "sender_name": "Sarah Johnson",
        "sender_email": "sarah@bigcorp.com",
        "company": "BigCorp",
        "subject": "Compensation Discussion",
        "body": (
            "Hello,\n\n"
            "What salary do you expect? We can offer $X but it's confidential "
            "at this stage. Please share your expected compensation range.\n\n"
            "Regards,\nSarah Johnson\nRecruiter, BigCorp"
        ),
    }

    response = await client.post("/employer-message", json=payload)
    data = response.json()

    assert response.status_code == 200
    assert data["requires_human_review"] is True
    assert data["status"] == "human_review_required"
    assert data["human_review_reason"] is not None
    assert "salary" in data["human_review_reason"].lower() or "confidential" in data["human_review_reason"].lower()
