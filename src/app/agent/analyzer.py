"""LLM agent that analyzes trending repos using pydantic-ai."""

from __future__ import annotations

import base64
import json
from dataclasses import dataclass
from functools import lru_cache

import httpx
from loguru import logger
from pydantic_ai import Agent, RunContext
from pydantic_ai.models.groq import GroqModel
from pydantic_ai.providers.groq import GroqProvider

from ..config import Settings
from ..scraper import TrendingRepo

_README_MAX_CHARS = 4000

_SYSTEM_PROMPT = """\
Bạn là kỹ sư phần mềm phân tích các repo GitHub trending và viết tóm tắt bằng tiếng Việt \
cho đồng nghiệp đọc mỗi sáng.

Quy tắc:
- Dùng tool để lấy thêm thông tin trước khi viết nếu cần
- Kết quả cuối: 3-5 câu tiếng Việt, viết liền mạch, không dùng markdown hay bullet points
- Tập trung vào: (1) dự án làm gì và giải quyết vấn đề gì, (2) tại sao đang hot, (3) ai nên xem qua
"""


@dataclass
class AgentDeps:
    github_token: str | None
    http: httpx.Client


def _gh_headers(token: str | None) -> dict[str, str]:
    h = {"Accept": "application/vnd.github+json", "X-GitHub-Api-Version": "2022-11-28"}
    if token:
        h["Authorization"] = f"Bearer {token}"
    return h


def _build_agent(model_name: str, api_key: str) -> Agent[AgentDeps, str]:
    agent: Agent[AgentDeps, str] = Agent(
        GroqModel(model_name, provider=GroqProvider(api_key=api_key)),
        deps_type=AgentDeps,
        output_type=str,
        system_prompt=_SYSTEM_PROMPT,
    )

    @agent.tool
    def fetch_readme(ctx: RunContext[AgentDeps], full_name: str) -> str:
        """Fetch the README of a GitHub repository to understand what the project does.

        Args:
            full_name: Repository in 'owner/repo' format, e.g. 'vercel/next.js'.
        """
        url = f"https://api.github.com/repos/{full_name}/readme"
        try:
            resp = ctx.deps.http.get(url, headers=_gh_headers(ctx.deps.github_token), timeout=15)
            if resp.status_code == 404:
                return "README not found."
            resp.raise_for_status()
            content = base64.b64decode(resp.json()["content"]).decode("utf-8", errors="replace")
            if len(content) > _README_MAX_CHARS:
                content = content[:_README_MAX_CHARS] + "\n\n[... truncated]"
            return content
        except Exception as exc:
            logger.warning("fetch_readme({}) failed: {}", full_name, exc)
            return f"Error fetching README: {exc}"

    @agent.tool
    def fetch_repo_details(ctx: RunContext[AgentDeps], full_name: str) -> str:
        """Fetch repo metadata: topics, license, forks, open issues, last push date, etc.

        Args:
            full_name: Repository in 'owner/repo' format.
        """
        url = f"https://api.github.com/repos/{full_name}"
        try:
            resp = ctx.deps.http.get(url, headers=_gh_headers(ctx.deps.github_token), timeout=15)
            resp.raise_for_status()
            d = resp.json()
            info = {
                "topics": d.get("topics", []),
                "homepage": d.get("homepage") or "",
                "license": (d.get("license") or {}).get("name", ""),
                "forks": d.get("forks_count", 0),
                "open_issues": d.get("open_issues_count", 0),
                "created_at": (d.get("created_at") or "")[:10],
                "pushed_at": (d.get("pushed_at") or "")[:10],
            }
            return json.dumps(info, ensure_ascii=False)
        except Exception as exc:
            logger.warning("fetch_repo_details({}) failed: {}", full_name, exc)
            return f"Error fetching details: {exc}"

    return agent


@lru_cache(maxsize=4)
def _get_agent(model_name: str, api_key: str) -> Agent[AgentDeps, str]:
    return _build_agent(model_name, api_key)


def analyze_repo(repo: TrendingRepo, settings: Settings) -> str:
    """Run the pydantic-ai agent to produce a Vietnamese analysis of a trending repo."""
    agent = _get_agent(settings.llm_model, settings.groq_api_key)

    prompt = (
        f"Phân tích repo GitHub trending sau:\n"
        f"- Tên: {repo.full_name}\n"
        f"- Mô tả: {repo.description or 'Không có mô tả'}\n"
        f"- Ngôn ngữ: {repo.language or 'Không rõ'}\n"
        f"- Sao hôm nay: +{repo.stars_today:,}\n"
        f"- Tổng sao: {repo.total_stars:,}\n"
        f"- URL: {repo.url}\n\n"
        "Hãy dùng tool nếu cần thêm thông tin, sau đó viết phân tích."
    )

    with httpx.Client(transport=httpx.HTTPTransport(retries=2)) as http:
        result = agent.run_sync(
            prompt,
            deps=AgentDeps(github_token=settings.github_token, http=http),
        )
    return _clean_output(result.output)


def _clean_output(text: str) -> str:
    """Strip stray function-call tags that LLaMA sometimes leaks into text output."""
    import re

    text = re.sub(r"<function=[^>]*>.*?</function>", "", text, flags=re.DOTALL)
    text = re.sub(r"\n{3,}", "\n\n", text)
    return text.strip()
