import pandas as pd

from src.exceptions import ScraperError
from src.models import Post, ScrapeResult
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
  ):
    self.page_loader = PageLoader(
      headless=headless,
      scroll_pause=scroll_pause,
      max_scrolls=max_scrolls,
    )
    self.content_parser = ContentParser()
    self.retry_attempts = retry_attempts

  def scrape_page_posts(self, page_url: str, num_posts: int = 50) -> ScrapeResult:
    scrape = with_retry(
      attempts=self.retry_attempts,
      backoff=2.0,
      exceptions=(ScraperError,),
    )(self._scrape_once)

    posts = scrape(page_url, num_posts)
    return ScrapeResult(posts=posts, page_url=page_url)

  def _scrape_once(self, page_url: str, num_posts: int) -> list[Post]:
    html = self.page_loader.load_page_html(page_url, num_posts=num_posts)
    posts = self.content_parser.parse_posts(html, page_url=page_url)
    return posts[:num_posts]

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

    parsed_dates = pd.to_datetime(df["Date"], errors="coerce", utc=True)
    if parsed_dates.notna().any():
      df["Date"] = parsed_dates.dt.strftime("%Y-%m-%d %H:%M")

    for column in ("React", "Comment", "Share"):
      df[column] = pd.to_numeric(df[column], errors="coerce").fillna(0).astype(int)

    return df
