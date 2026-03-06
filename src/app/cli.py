from __future__ import annotations

import sys
from datetime import date

import typer
from dotenv import load_dotenv
from loguru import logger
from pydantic import ValidationError

from .agent import analyze_repo
from .config import Settings
from .notifier import format_repo_message, send_message
from .scraper import scrape_trending

# ── Logging setup ──────────────────────────────────────────────────────────────
logger.remove()
logger.add(
    sys.stderr,
    format="<green>{time:YYYY-MM-DD HH:mm:ss}</green> | <level>{level:<8}</level> | {message}",
    colorize=True,
)

# ── CLI ────────────────────────────────────────────────────────────────────────
cli = typer.Typer(
    name="trending-noti",
    help="Fetch GitHub Trending repos, analyze with an LLM agent, and notify via Telegram.",
    add_completion=False,
)


@cli.command()
def run(
    schedule: bool = typer.Option(
        False,
        "--schedule",
        "-s",
        help="Run on a daily cron schedule instead of executing once and exiting.",
    ),
) -> None:
    load_dotenv()

    try:
        settings = Settings()
    except ValidationError as exc:
        logger.error("Configuration error:\n{}", exc)
        raise typer.Exit(1)

    if schedule:
        _run_scheduled(settings)
    else:
        _run_job(settings)


def _run_job(settings: Settings) -> None:
    logger.info(
        "Fetching GitHub trending (lang={}, since={}, limit={})",
        settings.trending_language or "all",
        settings.trending_since,
        settings.repo_limit,
    )

    repos = scrape_trending(
        language=settings.trending_language,
        since=settings.trending_since,
        limit=settings.repo_limit,
    )

    if not repos:
        logger.warning("No trending repos found — skipping notification.")
        return

    logger.info("Found {} repos. Starting analysis...", len(repos))
    today = date.today().strftime("%d/%m/%Y")

    send_message(
        f"🔥 <b>GitHub Trending — {today}</b>\n"
        f"<i>Top {len(repos)} repo nổi bật • phân tích bởi AI</i>",
        settings,
    )

    for repo in repos:
        logger.info("[{}/{}] Analyzing {}...", repo.rank, len(repos), repo.full_name)
        try:
            analysis = analyze_repo(repo, settings)
            send_message(format_repo_message(repo, analysis), settings)
        except Exception:
            logger.exception("Failed to process {} — skipping.", repo.full_name)

    logger.success("Done. All {} notifications sent.", len(repos))


def _run_scheduled(settings: Settings) -> None:
    from apscheduler.schedulers.blocking import BlockingScheduler
    from apscheduler.triggers.cron import CronTrigger

    hour, minute = map(int, settings.schedule_time.split(":"))
    scheduler = BlockingScheduler()
    scheduler.add_job(
        _run_job,
        args=[settings],
        trigger=CronTrigger(hour=hour, minute=minute),
        name="github-trending-noti",
        misfire_grace_time=3600,
    )
    logger.info(
        "Scheduler started — running daily at {}. Press Ctrl+C to stop.", settings.schedule_time
    )
    try:
        scheduler.start()
    except KeyboardInterrupt:
        logger.info("Scheduler stopped.")


def main() -> None:
    cli()
