# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Commands

```bash
make install    # uv sync
make run        # run once immediately
make schedule   # run on daily cron schedule
make test       # pytest
make lint       # ruff check
make fmt        # ruff format + autofix
make docker-up  # docker compose up -d --build
```

## Architecture

**Data flow:** `scraper` → `list[TrendingRepo]` → `agent` (LLM + GitHub tools) → `notifier` (Telegram)

```
src/app/
├── config.py           ← pydantic-settings; reads .env automatically
├── cli.py              ← typer entry point; orchestrates the pipeline
├── scraper/
│   └── trending.py     ← scrapes github.com/trending via BeautifulSoup (article.Box-row selectors)
├── agent/
│   └── analyzer.py     ← pydantic-ai Agent; tools: fetch_readme + fetch_repo_details (GitHub API)
└── notifier/
    └── telegram.py     ← sends HTML-formatted messages via Telegram Bot API
```

## Key Decisions

- **pydantic-ai** agent: tools (`fetch_readme`, `fetch_repo_details`) are registered with `@agent.tool`. The agent is cached via `@lru_cache` — same `(model_name, api_key)` reuses the same instance.
- **GitHub scraper**: relies on `article.Box-row` CSS selector. Update `scraper/trending.py` if GitHub changes its HTML structure.
- **Telegram parse mode**: HTML. All dynamic content is passed through `html.escape()` before sending.
- **Scheduling**: APScheduler with blocking scheduler. For production at scale, prefer the GitHub Actions workflow (free, no server needed).

## Deployment Options

| Option | Command | Notes |
|---|---|---|
| Run once | `make run` | Good for testing |
| Local schedule | `make schedule` | Needs a persistent machine |
| GitHub Actions | Push repo + set Secrets | **Free, recommended** |
| Docker | `make docker-up` | Self-hosted server |

## GitHub Actions Setup

Add these Secrets to the repo (`Settings → Secrets → Actions`):
- `GROQ_API_KEY`
- `TELEGRAM_BOT_TOKEN`
- `TELEGRAM_CHAT_ID`
- `GH_TOKEN` (optional — raises GitHub API rate limit)
