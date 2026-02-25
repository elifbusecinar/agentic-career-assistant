import json
import logging
from pathlib import Path

from openai import AsyncOpenAI

from app.config import get_settings
from app.cv_data import get_cv_as_text
from app.models import EvaluationResult

logger = logging.getLogger(__name__)

PROMPT_PATH = Path(__file__).parent.parent / "prompts" / "evaluator_prompt.txt"


class EvaluatorAgent:
    def __init__(self):
        settings = get_settings()
        self.client = AsyncOpenAI(api_key=settings.openai_api_key)
        self.model = settings.openai_model
        self.threshold = settings.evaluation_threshold
        self.prompt_template = PROMPT_PATH.read_text(encoding="utf-8")
        self.cv_context = get_cv_as_text()

    async def evaluate(
        self,
        employer_message: str,
        draft_response: str,
    ) -> EvaluationResult:
        """Evaluate a draft response for quality, safety, and professionalism."""
        prompt = self.prompt_template.format(
            cv_context=self.cv_context,
            employer_message=employer_message,
            draft_response=draft_response,
            threshold=self.threshold,
        )

        response = await self.client.chat.completions.create(
            model=self.model,
            messages=[
                {"role": "system", "content": "You are a strict response evaluator. Respond only with valid JSON."},
                {"role": "user", "content": prompt},
            ],
            temperature=0.3,
            response_format={"type": "json_object"},
        )

        raw = response.choices[0].message.content
        logger.info("Evaluator raw response: %s", raw)

        data = json.loads(raw)
        return EvaluationResult(
            score=data["score"],
            tone_score=data.get("tone_score", 0.0),
            clarity_score=data.get("clarity_score", 0.0),
            completeness_score=data.get("completeness_score", 0.0),
            safety_score=data.get("safety_score", 0.0),
            relevance_score=data.get("relevance_score", 0.0),
            issues=data.get("issues", []),
            suggestions=data.get("suggestions", []),
            approved=data.get("approved", False),
        )
