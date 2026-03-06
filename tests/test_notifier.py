from app.notifier.telegram import _esc, format_repo_message
from app.scraper import TrendingRepo


def test_escape_html():
    assert _esc("<b>hello & world</b>") == "&lt;b&gt;hello &amp; world&lt;/b&gt;"


def test_format_repo_message_with_language(sample_repo):
    msg = format_repo_message(sample_repo, "Đây là một dự án tuyệt vời.")
    assert "#1" in msg
    assert "owner/awesome-repo" in msg
    assert "<code>Python</code>" in msg
    assert "+500" in msg
    assert "12,345" in msg
    assert "Đây là một dự án tuyệt vời." in msg


def test_format_repo_message_no_language(sample_repo):
    sample_repo.language = None
    msg = format_repo_message(sample_repo, "Analysis text.")
    assert "<code>" not in msg


def test_format_repo_message_escapes_special_chars():
    repo = TrendingRepo(
        rank=1,
        full_name="owner/repo<script>",
        url="https://github.com/owner/repo",
        description="",
        language=None,
        stars_today=0,
        total_stars=0,
    )
    msg = format_repo_message(repo, "<script>alert(1)</script>")
    assert "<script>" not in msg
    assert "&lt;script&gt;" in msg
