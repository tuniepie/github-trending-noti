# github-trending-noti

Mỗi sáng tự động:
1. Cào danh sách repo hot từ **GitHub Trending**
2. **LLM agent** (Groq + LLaMA 3.3) tự fetch README & metadata từ GitHub API rồi viết phân tích tiếng Việt
3. Gửi kết quả qua **Telegram bot**

## Stack

- [pydantic-ai](https://ai.pydantic.dev) — agent framework với tool calling
- [Groq](https://console.groq.com) — LLM inference miễn phí (LLaMA 3.3-70B)
- [pydantic-settings](https://docs.pydantic.dev/latest/concepts/pydantic_settings/) — config management
- [Typer](https://typer.tiangolo.com) + [Loguru](https://loguru.readthedocs.io) — CLI & logging

## Cài đặt

```bash
git clone https://github.com/your-username/github-trending-noti
cd github-trending-noti

uv sync
cp .env.example .env   # điền GROQ_API_KEY, TELEGRAM_BOT_TOKEN, TELEGRAM_CHAT_ID
```

## Chạy

```bash
make run        # chạy thử một lần
make schedule   # chạy theo lịch hàng ngày (mặc định 8:00 sáng)
make docker-up  # chạy trong Docker (tự restart)
```

## Deploy không cần server (khuyến nghị)

Push repo lên GitHub, thêm Secrets (`Settings → Secrets → Actions`):

| Secret | Lấy ở đâu |
|---|---|
| `GROQ_API_KEY` | [console.groq.com](https://console.groq.com) |
| `TELEGRAM_BOT_TOKEN` | Message `@BotFather` → `/newbot` |
| `TELEGRAM_CHAT_ID` | Message `@userinfobot` |

GitHub Actions sẽ chạy tự động lúc **8:00 sáng** mỗi ngày (hoặc trigger thủ công).

## Cấu trúc

```
src/app/
├── config.py           ← settings (pydantic-settings)
├── cli.py              ← entry point (typer)
├── scraper/            ← cào github.com/trending
├── agent/              ← LLM agent với tools (pydantic-ai)
└── notifier/           ← gửi Telegram
tests/
.github/workflows/      ← GitHub Actions (daily.yml)
Dockerfile
```
