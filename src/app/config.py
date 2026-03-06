from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
    )

    # LLM
    groq_api_key: str
    llm_model: str = "llama-3.3-70b-versatile"

    # Telegram
    telegram_bot_token: str
    telegram_chat_id: str

    # GitHub (optional — raises rate limit 60 → 5000 req/hr)
    github_token: str | None = None

    # Schedule
    schedule_time: str = Field(default="08:00", pattern=r"^\d{2}:\d{2}$")

    # Trending filters
    trending_language: str = ""
    trending_since: str = Field(default="daily", pattern=r"^(daily|weekly|monthly)$")
    repo_limit: int = Field(default=10, ge=1, le=25)
