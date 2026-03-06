import pytest

from app.config import Settings
from app.scraper import TrendingRepo


@pytest.fixture
def settings() -> Settings:
    return Settings(
        groq_api_key="test-groq-key",
        telegram_bot_token="123456:ABC-test",
        telegram_chat_id="987654321",
    )


@pytest.fixture
def sample_repo() -> TrendingRepo:
    return TrendingRepo(
        rank=1,
        full_name="owner/awesome-repo",
        url="https://github.com/owner/awesome-repo",
        description="A really awesome project",
        language="Python",
        stars_today=500,
        total_stars=12345,
    )
