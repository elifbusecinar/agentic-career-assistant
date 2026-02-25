import logging
import re

from app.config import get_settings
from app.models import AgentResponse, EmployerMessage

logger = logging.getLogger(__name__)

SENSITIVE_KEYWORDS = [
    "salary", "compensation", "pay", "wage", "bonus",
    "legal", "contract", "NDA", "non-compete", "lawsuit",
    "visa", "work permit", "immigration", "relocation",
    "equity", "stock options", "shares",
    "confidential", "classified",
]

DOMAIN_OUTSIDE_KEYWORDS = [
    "deep learning mathematics", "theorem proof",
    "quantum computing", "bioinformatics",
    "FPGA", "VHDL", "embedded assembly",
]


class UnknownQuestionDetector:
    """Detects when a question is outside the candidate's expertise or requires human intervention."""

    def __init__(self):
        settings = get_settings()
        self.confidence_threshold = settings.confidence_threshold

    def detect(
        self,
        message: EmployerMessage,
        agent_response: AgentResponse,
    ) -> tuple[bool, str]:
        """
        Determine if human intervention is needed.
        Returns: (needs_human, reason)
        """
        reasons: list[str] = []

        if agent_response.confidence_score < self.confidence_threshold:
            reasons.append(
                f"Low confidence score: {agent_response.confidence_score:.2f} "
                f"(threshold: {self.confidence_threshold})"
            )

        if agent_response.requires_human_review:
            reasons.append("Agent explicitly flagged for human review.")

        body_lower = message.body.lower()
        matched_sensitive = [kw for kw in SENSITIVE_KEYWORDS if kw in body_lower]
        if matched_sensitive:
            reasons.append(f"Sensitive topics detected: {', '.join(matched_sensitive)}")

        matched_domain = [kw for kw in DOMAIN_OUTSIDE_KEYWORDS if kw in body_lower]
        if matched_domain:
            reasons.append(f"Outside domain topics detected: {', '.join(matched_domain)}")

        if self._has_ambiguous_offer(body_lower):
            reasons.append("Ambiguous job offer detected — unclear terms or conditions.")

        needs_human = len(reasons) > 0

        if needs_human:
            reason_text = "; ".join(reasons)
            logger.warning("Human intervention needed: %s", reason_text)
            return True, reason_text

        return False, ""

    @staticmethod
    def _has_ambiguous_offer(text: str) -> bool:
        ambiguous_patterns = [
            r"we can offer.*but.*confidential",
            r"flexible.*compensation.*discuss",
            r"terms.*negotiable.*later",
            r"details.*to be determined",
        ]
        return any(re.search(pattern, text, re.IGNORECASE) for pattern in ambiguous_patterns)
