import json
import logging
from pathlib import Path

import google.generativeai as genai

from app.config import get_settings
from app.cv_data import get_cv_as_text
from app.models import EvaluationResult

logger = logging.getLogger(__name__)

PROMPT_PATH = Path(__file__).parent.parent / "prompts" / "evaluator_prompt.txt"


class EvaluatorAgent:
    def __init__(self):
        settings = get_settings()
        genai.configure(api_key=settings.gemini_api_key)
        self.model = genai.GenerativeModel(
            settings.gemini_model,
            system_instruction="You are a strict response evaluator. Respond only with valid JSON.",
        )
        self.threshold = settings.evaluation_threshold

        self.prompt_template = PROMPT_PATH.read_text(encoding="utf-8")
        self.cv_context = get_cv_as_text()

    async def evaluate(
        self,
        employer_message: str,
        draft_response: str,
    ) -> EvaluationResult:
        prompt = self.prompt_template.format(
            cv_context=self.cv_context,
            employer_message=employer_message,
            draft_response=draft_response,
            threshold=self.threshold,
        )

        response = await self.model.generate_content_async(
            prompt,
            generation_config=genai.types.GenerationConfig(temperature=0.3),
        )

        raw = response.text
        logger.info("Evaluator raw response: %s", raw)

        raw = raw.strip()
        if raw.startswith("```"):
            raw = raw.split("\n", 1)[1] if "\n" in raw else raw[3:]
            raw = raw.rsplit("```", 1)[0]
            raw = raw.strip()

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
