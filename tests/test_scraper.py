from unittest.mock import MagicMock, patch

from app.scraper.trending import _parse_number, scrape_trending

_SAMPLE_HTML = """
<html><body>
  <article class="Box-row">
    <h2 class="h3 lh-condensed">
      <a href="/owner/cool-project">owner / cool-project</a>
    </h2>
    <p>A really cool project that does things</p>
    <span itemprop="programmingLanguage">Python</span>
    <a class="Link--muted" href="/owner/cool-project/stargazers">1,234</a>
    <span class="float-sm-right">123 stars today</span>
  </article>
</body></html>
"""


class TestParseNumber:
    def test_plain_integer(self):
        assert _parse_number("1234") == 1234

    def test_comma_separated(self):
        assert _parse_number("1,234") == 1234

    def test_k_suffix(self):
        assert _parse_number("1.2k") == 1200

    def test_with_extra_text(self):
        assert _parse_number("123 stars today") == 123

    def test_empty_string(self):
        assert _parse_number("") == 0


class TestScrapeTrending:
    def test_parses_repo_fields(self):
        mock_response = MagicMock()
        mock_response.text = _SAMPLE_HTML

        with patch("app.scraper.trending.httpx.Client") as mock_client:
            mock_client.return_value.__enter__.return_value.get.return_value = mock_response
            repos = scrape_trending(limit=1)

        assert len(repos) == 1
        repo = repos[0]
        assert repo.rank == 1
        assert repo.full_name == "owner/cool-project"
        assert repo.url == "https://github.com/owner/cool-project"
        assert repo.description == "A really cool project that does things"
        assert repo.language == "Python"
        assert repo.total_stars == 1234
        assert repo.stars_today == 123

    def test_returns_empty_on_no_articles(self):
        mock_response = MagicMock()
        mock_response.text = "<html><body></body></html>"

        with patch("app.scraper.trending.httpx.Client") as mock_client:
            mock_client.return_value.__enter__.return_value.get.return_value = mock_response
            repos = scrape_trending()

        assert repos == []
