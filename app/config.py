from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    gemini_api_key: str = ""
    gemini_model: str = "gemini-2.0-flash"

    telegram_bot_token: str = ""
    telegram_chat_id: str = ""

    evaluation_threshold: float = 0.75
    confidence_threshold: float = 0.6
    max_retry: int = 3

    database_url: str = "sqlite+aiosqlite:///./career_assistant.db"

    model_config = {"env_file": ".env", "env_file_encoding": "utf-8"}


def get_settings() -> Settings:
    return Settings()
