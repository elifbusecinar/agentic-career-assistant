import logging

import httpx

from app.config import get_settings
from app.models import NotificationPayload

logger = logging.getLogger(__name__)

TELEGRAM_API_URL = "https://api.telegram.org/bot{token}/sendMessage"


class NotificationTool:
    """Sends notifications via Telegram Bot API."""

    def __init__(self):
        settings = get_settings()
        self.bot_token = settings.telegram_bot_token
        self.chat_id = settings.telegram_chat_id
        self.enabled = bool(self.bot_token and self.chat_id)

    def _format_message(self, payload: NotificationPayload) -> str:
        icon_map = {
            "new_message": "\U0001f4e9",       # envelope
            "response_sent": "\u2705",           # check mark
            "unknown_question": "\u26a0\ufe0f",  # warning
        }
        icon = icon_map.get(payload.notification_type, "\U0001f514")

        text = f"{icon} *{payload.title}*\n\n{payload.message}"

        if payload.metadata:
            text += "\n\n_Details:_"
            for key, value in payload.metadata.items():
                text += f"\n• {key}: {value}"

        return text

    async def send(self, payload: NotificationPayload) -> bool:
        """Send a Telegram notification. Returns True on success."""
        if not self.enabled:
            logger.warning("Telegram notifications disabled — missing bot token or chat ID.")
            return False

        url = TELEGRAM_API_URL.format(token=self.bot_token)
        message_text = self._format_message(payload)

        async with httpx.AsyncClient() as client:
            try:
                response = await client.post(
                    url,
                    json={
                        "chat_id": self.chat_id,
                        "text": message_text,
                        "parse_mode": "Markdown",
                    },
                    timeout=10.0,
                )
                response.raise_for_status()
                logger.info("Telegram notification sent: %s", payload.title)
                return True
            except httpx.HTTPError as e:
                logger.error("Failed to send Telegram notification: %s", e)
                return False

    async def notify_new_message(self, sender: str, company: str, subject: str) -> bool:
        return await self.send(NotificationPayload(
            title="New Employer Message",
            message=f"Received a message from {sender} at {company}.",
            notification_type="new_message",
            metadata={"Subject": subject, "Company": company},
        ))

    async def notify_response_sent(self, company: str, score: float) -> bool:
        return await self.send(NotificationPayload(
            title="Response Approved & Sent",
            message=f"Your response to {company} has been approved and sent.",
            notification_type="response_sent",
            metadata={"Company": company, "Evaluation Score": f"{score:.2f}"},
        ))

    async def notify_unknown_question(self, company: str, reason: str) -> bool:
        return await self.send(NotificationPayload(
            title="Human Review Needed",
            message=f"A message from {company} requires your attention.",
            notification_type="unknown_question",
            metadata={"Company": company, "Reason": reason},
        ))
