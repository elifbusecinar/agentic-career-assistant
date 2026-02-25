import json
import logging
from pathlib import Path

from openai import AsyncOpenAI

from app.config import get_settings
from app.cv_data import get_cv_as_text
from app.models import AgentResponse, EmployerMessage, MessageType

logger = logging.getLogger(__name__)

PROMPT_PATH = Path(__file__).parent.parent / "prompts" / "career_prompt.txt"


class CareerAgent:
    def __init__(self):
        settings = get_settings()
        self.client = AsyncOpenAI(api_key=settings.openai_api_key)
        self.model = settings.openai_model
        self.prompt_template = PROMPT_PATH.read_text(encoding="utf-8")
        self.cv_context = get_cv_as_text()

    async def generate(
        self,
        message: EmployerMessage,
        conversation_history: str = "",
    ) -> AgentResponse:
        """Generate a professional response to an employer message."""
        prompt = self.prompt_template.format(
            cv_context=self.cv_context,
            conversation_history=conversation_history or "No previous conversation.",
            employer_message=f"From: {message.sender_name} ({message.company})\nSubject: {message.subject}\n\n{message.body}",
        )

        response = await self.client.chat.completions.create(
            model=self.model,
            messages=[
                {"role": "system", "content": "You are a career assistant. Respond only with valid JSON."},
                {"role": "user", "content": prompt},
            ],
            temperature=0.7,
            response_format={"type": "json_object"},
        )

        raw = response.choices[0].message.content
        logger.info("Career Agent raw response: %s", raw)

        data = json.loads(raw)
        return AgentResponse(
            draft_response=data["draft_response"],
            confidence_score=data.get("confidence_score", 0.5),
            message_type=MessageType(data.get("message_type", "unknown")),
            requires_human_review=data.get("requires_human_review", False),
        )

    async def refine(
        self,
        message: EmployerMessage,
        previous_response: str,
        feedback: list[str],
        conversation_history: str = "",
    ) -> AgentResponse:
        """Refine a response based on evaluator feedback."""
        refinement_prompt = (
            f"The following draft response was evaluated and needs improvement.\n\n"
            f"## Previous Draft\n{previous_response}\n\n"
            f"## Evaluator Feedback\n" + "\n".join(f"- {f}" for f in feedback) + "\n\n"
            f"## Instructions\n"
            f"Rewrite the response addressing ALL feedback points. "
            f"Maintain professional tone. Use ONLY information from the CV.\n\n"
            f"## Candidate CV\n{self.cv_context}\n\n"
            f"## Original Employer Message\n"
            f"From: {message.sender_name} ({message.company})\n"
            f"Subject: {message.subject}\n\n{message.body}\n\n"
            f"Respond with JSON: {{\"draft_response\": \"...\", \"confidence_score\": 0.0-1.0, "
            f"\"message_type\": \"...\", \"requires_human_review\": true/false}}"
        )

        response = await self.client.chat.completions.create(
            model=self.model,
            messages=[
                {"role": "system", "content": "You are a career assistant. Respond only with valid JSON."},
                {"role": "user", "content": refinement_prompt},
            ],
            temperature=0.7,
            response_format={"type": "json_object"},
        )

        raw = response.choices[0].message.content
        logger.info("Career Agent refined response: %s", raw)

        data = json.loads(raw)
        return AgentResponse(
            draft_response=data["draft_response"],
            confidence_score=data.get("confidence_score", 0.5),
            message_type=MessageType(data.get("message_type", "unknown")),
            requires_human_review=data.get("requires_human_review", False),
        )
