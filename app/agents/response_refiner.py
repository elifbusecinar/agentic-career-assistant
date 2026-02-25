import logging

from app.agents.career_agent import CareerAgent
from app.agents.evaluator_agent import EvaluatorAgent
from app.config import get_settings
from app.models import AgentResponse, EmployerMessage, EvaluationResult

logger = logging.getLogger(__name__)


class ResponseRefiner:
    """Orchestrates the generate -> evaluate -> refine loop."""

    def __init__(self):
        self.career_agent = CareerAgent()
        self.evaluator = EvaluatorAgent()
        settings = get_settings()
        self.max_retry = settings.max_retry
        self.threshold = settings.evaluation_threshold

    async def process(
        self,
        message: EmployerMessage,
        conversation_history: str = "",
    ) -> tuple[AgentResponse, EvaluationResult, int]:
        """
        Run the agentic loop:
        1. Generate response
        2. Evaluate response
        3. If score < threshold, refine and re-evaluate
        4. Repeat up to max_retry times

        Returns: (final_response, final_evaluation, retry_count)
        """
        employer_text = (
            f"From: {message.sender_name} ({message.company})\n"
            f"Subject: {message.subject}\n\n{message.body}"
        )

        agent_response = await self.career_agent.generate(message, conversation_history)
        evaluation = await self.evaluator.evaluate(employer_text, agent_response.draft_response)

        retry_count = 0
        logger.info(
            "Initial evaluation — score: %.2f, approved: %s",
            evaluation.score,
            evaluation.approved,
        )

        while not evaluation.approved and retry_count < self.max_retry:
            retry_count += 1
            logger.info(
                "Retry %d/%d — refining response based on feedback: %s",
                retry_count,
                self.max_retry,
                evaluation.issues,
            )

            feedback = evaluation.issues + evaluation.suggestions
            agent_response = await self.career_agent.refine(
                message,
                agent_response.draft_response,
                feedback,
                conversation_history,
            )
            evaluation = await self.evaluator.evaluate(employer_text, agent_response.draft_response)

            logger.info(
                "Re-evaluation — score: %.2f, approved: %s",
                evaluation.score,
                evaluation.approved,
            )

        return agent_response, evaluation, retry_count
