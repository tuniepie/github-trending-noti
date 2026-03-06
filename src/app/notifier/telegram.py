from __future__ import annotations

import html

import httpx
from loguru import logger

from ..config import Settings
from ..scraper import TrendingRepo

_API_URL = "https://api.telegram.org/bot{token}/sendMessage"


def _esc(text: str) -> str:
    return html.escape(text)


def send_message(text: str, settings: Settings) -> None:
    url = _API_URL.format(token=settings.telegram_bot_token)
    payload = {
        "chat_id": settings.telegram_chat_id,
        "text": text,
        "parse_mode": "HTML",
        "disable_web_page_preview": True,
    }
    with httpx.Client(transport=httpx.HTTPTransport(retries=3)) as client:
        response = client.post(url, json=payload, timeout=30)
        response.raise_for_status()
    logger.debug("Telegram message sent ({} chars)", len(text))


def format_repo_message(repo: TrendingRepo, analysis: str) -> str:
    # ── header line ──────────────────────────────────────────────────────────
    _medals = {1: "🥇", 2: "🥈", 3: "🥉"}
    rank_badge = _medals.get(repo.rank, f"#{repo.rank}")
    lang_badge = f" · <code>{_esc(repo.language)}</code>" if repo.language else ""
    header = f"{rank_badge} <b><a href='{repo.url}'>{_esc(repo.full_name)}</a></b>{lang_badge}"

    # ── stats line ───────────────────────────────────────────────────────────
    stars_today = f"<b>+{repo.stars_today:,}</b> ⬆ hôm nay" if repo.stars_today else ""
    total = f"⭐ {repo.total_stars:,}"
    stats = f"{total}  {stars_today}".strip()

    # ── analysis ─────────────────────────────────────────────────────────────
    body = f"<blockquote>{_esc(analysis)}</blockquote>"

    return f"{header}\n{stats}\n\n{body}"
