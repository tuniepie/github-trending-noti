from __future__ import annotations

import re
from dataclasses import dataclass

import httpx
from bs4 import BeautifulSoup


@dataclass
class TrendingRepo:
    rank: int
    full_name: str
    url: str
    description: str
    language: str | None
    stars_today: int
    total_stars: int


def _parse_number(text: str) -> int:
    text = re.sub(r"[^\d.k]", "", text.strip().lower())
    if "k" in text:
        try:
            return int(float(text.replace("k", "")) * 1000)
        except ValueError:
            return 0
    try:
        return int(text.replace(",", ""))
    except ValueError:
        return 0


def scrape_trending(
    language: str = "",
    since: str = "daily",
    limit: int = 10,
) -> list[TrendingRepo]:
    """Scrape trending repos from github.com/trending."""
    url = f"https://github.com/trending/{language}?since={since}"
    headers = {"User-Agent": "Mozilla/5.0 (compatible; GithubTrendingBot/1.0)"}

    with httpx.Client(transport=httpx.HTTPTransport(retries=3)) as client:
        response = client.get(url, headers=headers, follow_redirects=True, timeout=30)
        response.raise_for_status()

    soup = BeautifulSoup(response.text, "html.parser")
    repos: list[TrendingRepo] = []

    for rank, article in enumerate(soup.select("article.Box-row")[:limit], 1):
        h2_link = article.select_one("h2 a")
        if not h2_link:
            continue

        full_name = str(h2_link.get("href", "")).strip("/")
        repo_url = f"https://github.com/{full_name}"

        desc_elem = article.select_one("p")
        description = desc_elem.get_text(strip=True) if desc_elem else ""

        lang_elem = article.select_one("[itemprop='programmingLanguage']")
        language_val = lang_elem.get_text(strip=True) if lang_elem else None

        stars_today_elem = article.select_one("span.float-sm-right")
        stars_today = _parse_number(stars_today_elem.get_text()) if stars_today_elem else 0

        total_stars = 0
        for link in article.select("a.Link--muted"):
            text = link.get_text(strip=True)
            if re.search(r"\d", text):
                total_stars = _parse_number(text)
                break

        repos.append(
            TrendingRepo(
                rank=rank,
                full_name=full_name,
                url=repo_url,
                description=description,
                language=language_val,
                stars_today=stars_today,
                total_stars=total_stars,
            )
        )

    return repos
