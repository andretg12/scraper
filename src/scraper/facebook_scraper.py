from __future__ import annotations

import pandas as pd

from src.exceptions import ScraperNavigationError
from src.models import Post, ScrapeDiagnostics, ScrapeResult, ScrapeStatus
from src.scraper.content_parser import ContentParser
from src.scraper.page_loader import PageLoader
from src.utils.retry import with_retry


class FacebookScraper:
  def __init__(
    self,
    headless: bool = True,
    scroll_pause: float = 2.0,
    max_scrolls: int = 50,
    retry_attempts: int = 2,
    storage_state_path: str | None = None,
    debug: bool | None = None,
  ):
    self.page_loader = PageLoader(
      headless=headless,
      scroll_pause=scroll_pause,
      max_scrolls=max_scrolls,
      storage_state_path=storage_state_path,
      debug=debug,
    )
    self.content_parser = ContentParser()
    self.retry_attempts = retry_attempts

  def scrape_page_posts(self, page_url: str, num_posts: int = 50) -> ScrapeResult:
    scrape = with_retry(
      attempts=self.retry_attempts,
      backoff=2.0,
      exceptions=(ScraperNavigationError,),
    )(self._scrape_once)

    return scrape(page_url, num_posts)

  def _scrape_once(self, page_url: str, num_posts: int) -> ScrapeResult:
    load_result = self.page_loader.load_page(page_url, num_posts=num_posts)
    parse_result = self.content_parser.parse_posts(load_result.html, page_url=page_url)
    posts = parse_result.posts[:num_posts]
    diagnostics = self._build_diagnostics(load_result, parse_result, posts, num_posts)

    return ScrapeResult(posts=posts, page_url=page_url, diagnostics=diagnostics)

  def _build_diagnostics(self, load_result, parse_result, posts, num_posts: int) -> ScrapeDiagnostics:
    diagnostics = ScrapeDiagnostics(
      html_length=len(load_result.html),
      article_count=parse_result.article_count,
      posts_parsed=len(posts),
      posts_skipped=parse_result.posts_skipped,
      posts_requested=num_posts,
      login_wall_detected=load_result.login_wall_detected,
      session_loaded=load_result.session_loaded,
      scroll_rounds=load_result.scroll_rounds,
      debug_html_path=load_result.debug_html_path,
    )

    if load_result.login_wall_detected and not posts:
      diagnostics.status = ScrapeStatus.LOGIN_BLOCKED
      diagnostics.message = (
        "Facebook is showing a login wall and no posts could be extracted. "
        "Add a saved browser session (see README) and try again."
      )
    elif parse_result.article_count == 0:
      diagnostics.status = ScrapeStatus.NO_POSTS
      diagnostics.message = (
        "The page loaded but no post elements were found. "
        "The page may be empty, private, or using a layout we do not support yet."
      )
    elif not posts:
      diagnostics.status = ScrapeStatus.PARSE_FAILED
      diagnostics.message = (
        f"Found {parse_result.article_count} post-like elements but could not parse any of them. "
        "Facebook may have changed its page structure."
      )
    elif len(posts) < num_posts or load_result.login_wall_detected:
      diagnostics.status = ScrapeStatus.PARTIAL
      if load_result.login_wall_detected:
        diagnostics.message = (
          f"Scraped {len(posts)} of {num_posts} requested posts, but a login prompt was detected. "
          "Results may be incomplete. Add a Facebook session file for better coverage."
        )
      else:
        diagnostics.message = (
          f"Scraped {len(posts)} of {num_posts} requested posts. "
          "The page may not have more public posts loaded."
        )
    else:
      diagnostics.status = ScrapeStatus.SUCCESS
      diagnostics.message = f"Successfully scraped {len(posts)} posts."

    return diagnostics

  @staticmethod
  def posts_to_dataframe(posts: list[Post]) -> pd.DataFrame:
    rows = [
      {
        "Date": post.date,
        "React": post.reactions,
        "Comment": post.comments,
        "Share": post.shares,
        "Text": post.text,
        "Post ID": post.post_id or "",
        "URL": post.url or "",
      }
      for post in posts
    ]
    df = pd.DataFrame(rows)

    if df.empty:
      return df

    known_dates = df["Date"] != "Unknown date"
    if known_dates.any():
      parsed_dates = pd.to_datetime(df.loc[known_dates, "Date"], errors="coerce", utc=True)
      formatted_dates = parsed_dates.dt.strftime("%Y-%m-%d %H:%M")
      df.loc[known_dates, "Date"] = formatted_dates.where(
        parsed_dates.notna(),
        df.loc[known_dates, "Date"],
      )

    for column in ("React", "Comment", "Share"):
      df[column] = pd.to_numeric(df[column], errors="coerce").fillna(0).astype(int)

    return df
