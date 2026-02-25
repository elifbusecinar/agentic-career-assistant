from pydantic import BaseModel, Field
from typing import Optional
from datetime import datetime
from enum import Enum


class MessageType(str, Enum):
    INTERVIEW_INVITATION = "interview_invitation"
    TECHNICAL_QUESTION = "technical_question"
    JOB_OFFER = "job_offer"
    SALARY_NEGOTIATION = "salary_negotiation"
    GENERAL_INQUIRY = "general_inquiry"
    UNKNOWN = "unknown"


class EmployerMessage(BaseModel):
    sender_name: str
    sender_email: str
    company: str
    subject: str
    body: str
    timestamp: datetime = Field(default_factory=datetime.utcnow)


class AgentResponse(BaseModel):
    draft_response: str
    confidence_score: float = Field(ge=0.0, le=1.0)
    message_type: MessageType
    requires_human_review: bool = False


class EvaluationResult(BaseModel):
    score: float = Field(ge=0.0, le=1.0)
    tone_score: float = Field(ge=0.0, le=1.0)
    clarity_score: float = Field(ge=0.0, le=1.0)
    completeness_score: float = Field(ge=0.0, le=1.0)
    safety_score: float = Field(ge=0.0, le=1.0)
    relevance_score: float = Field(ge=0.0, le=1.0)
    issues: list[str] = Field(default_factory=list)
    suggestions: list[str] = Field(default_factory=list)
    approved: bool = False


class ConversationEntry(BaseModel):
    id: Optional[int] = None
    employer_message: EmployerMessage
    agent_response: AgentResponse
    evaluation: EvaluationResult
    final_response: str
    retry_count: int = 0
    timestamp: datetime = Field(default_factory=datetime.utcnow)


class NotificationPayload(BaseModel):
    title: str
    message: str
    notification_type: str  # "new_message" | "response_sent" | "unknown_question"
    metadata: dict = Field(default_factory=dict)
