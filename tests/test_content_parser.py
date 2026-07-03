from pathlib import Path

import pytest

from src.exceptions import NoPostsFoundError
from src.scraper.content_parser import ContentParser

FIXTURE_PATH = Path(__file__).parent / "fixtures" / "sample_posts.html"


@pytest.fixture
def parser() -> ContentParser:
  return ContentParser()


def test_parse_posts_from_fixture(parser: ContentParser) -> None:
  html = FIXTURE_PATH.read_text(encoding="utf-8")
  posts = parser.parse_posts(html, page_url="https://www.facebook.com/example")

  assert len(posts) == 2
  assert posts[0].post_id == "post-1"
  assert posts[0].reactions == 120
  assert posts[0].comments == 45
  assert posts[0].shares == 12
  assert "Launch day update" in posts[0].text
  assert posts[0].url == "https://www.facebook.com/example/posts/123"


def test_parse_posts_empty_html_raises(parser: ContentParser) -> None:
  with pytest.raises(NoPostsFoundError):
    parser.parse_posts("<html><body></body></html>")
