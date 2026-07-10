from pathlib import Path

import pytest

from src.models import ScrapeStatus
from src.exceptions import ScraperParseError
from src.scraper.content_parser import ContentParser
from src.scraper.facebook_scraper import FacebookScraper
from src.scraper.page_loader import PageLoader

FIXTURE_PATH = Path(__file__).parent / "fixtures" / "sample_posts.html"
LOGIN_WALL_FIXTURE = Path(__file__).parent / "fixtures" / "login_wall.html"


@pytest.fixture
def parser() -> ContentParser:
  return ContentParser()


def test_parse_posts_from_fixture(parser: ContentParser) -> None:
  html = FIXTURE_PATH.read_text(encoding="utf-8")
  result = parser.parse_posts(html, page_url="https://www.facebook.com/example")

  assert result.article_count == 2
  assert len(result.posts) == 2
  assert result.posts[0].post_id == "post-1"
  assert result.posts[0].reactions == 120
  assert result.posts[0].comments == 45
  assert result.posts[0].shares == 12
  assert "Launch day update" in result.posts[0].text
  assert result.posts[0].url == "https://www.facebook.com/example/posts/123"


def test_parse_posts_empty_html_raises(parser: ContentParser) -> None:
  with pytest.raises(ScraperParseError):
    parser.parse_posts("")


def test_parse_posts_without_date_but_with_text(parser: ContentParser) -> None:
  html = """
  <html><body>
    <div role="article" data-post-id="post-3">
      <div data-ad-preview="message">This is a long enough post body to be treated as valid content for scraping.</div>
      <span aria-label="15 reactions">15</span>
      <span>2 comments</span>
      <span>1 share</span>
    </div>
  </body></html>
  """
  result = parser.parse_posts(html)
  assert len(result.posts) == 1
  assert result.posts[0].date == "Unknown date"
  assert result.posts[0].reactions == 15


def test_login_wall_detection_without_session() -> None:
  html = LOGIN_WALL_FIXTURE.read_text(encoding="utf-8")
  loader = PageLoader()
  detected = loader._detect_login_wall(page=None, html=html, article_count=3, session_loaded=False)
  assert detected is True


def test_login_wall_not_flagged_when_session_loaded_and_enough_articles() -> None:
  html = LOGIN_WALL_FIXTURE.read_text(encoding="utf-8")
  loader = PageLoader()
  detected = loader._detect_login_wall(page=None, html=html, article_count=5, session_loaded=True)
  assert detected is False


def test_build_diagnostics_login_blocked() -> None:
  scraper = FacebookScraper()
  from src.models import PageLoadResult, ParseResult

  load_result = PageLoadResult(
    html="<html></html>",
    article_count=1,
    login_wall_detected=True,
    session_loaded=False,
  )
  parse_result = ParseResult(posts=[], article_count=1, posts_skipped=1)
  diagnostics = scraper._build_diagnostics(load_result, parse_result, [], num_posts=10)

  assert diagnostics.status == ScrapeStatus.LOGIN_BLOCKED
  assert diagnostics.is_blocked is True
