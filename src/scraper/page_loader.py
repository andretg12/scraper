from __future__ import annotations

import os
import re
from datetime import datetime, timezone
from pathlib import Path

from src.models import PageLoadResult
from src.utils.logger import get_logger
from src.utils.session import resolve_storage_state_path

POST_ARTICLE_SELECTOR = 'div[role="article"]'
LOGIN_CLOSE_SELECTOR = '[aria-label="Close"]'
PASSWORD_SELECTOR = 'input[type="password"], input[name="pass"]'

logger = get_logger(__name__)


class PageLoader:
  def __init__(
    self,
    headless: bool = True,
    scroll_pause: float = 2.0,
    max_scrolls: int = 50,
    storage_state_path: str | Path | None = None,
    debug: bool | None = None,
  ):
    self.headless = headless
    self.scroll_pause = scroll_pause
    self.max_scrolls = max_scrolls
    self.storage_state_path = storage_state_path
    self.debug = debug if debug is not None else os.getenv("SCRAPER_DEBUG", "").lower() in {"1", "true", "yes"}

  def load_page(self, page_url: str, num_posts: int = 50) -> PageLoadResult:
    from playwright.sync_api import Page, sync_playwright

    from src.exceptions import ScraperNavigationError

    if not page_url or not page_url.strip():
      raise ScraperNavigationError("A valid Facebook page URL is required.")

    page_url = page_url.strip()
    if "facebook.com" not in page_url:
      raise ScraperNavigationError("URL must be a facebook.com page link.")

    storage_path = self._resolve_storage_path()
    session_loaded = storage_path is not None
    if session_loaded:
      logger.info("Loading Facebook session from %s", storage_path)
    else:
      logger.warning(
        "No Facebook session file found. Scraping may be blocked by login walls. "
        "Set FACEBOOK_STORAGE_STATE or add config/facebook_storage.json."
      )

    html = ""
    article_count = 0
    scroll_rounds = 0
    login_wall_detected = False

    with sync_playwright() as playwright:
      browser = playwright.chromium.launch(headless=self.headless)
      context_kwargs = {
        "user_agent": (
          "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 "
          "(KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"
        ),
        "viewport": {"width": 1280, "height": 900},
        "locale": "en-US",
      }
      if storage_path is not None:
        context_kwargs["storage_state"] = str(storage_path)

      context = browser.new_context(**context_kwargs)
      page = context.new_page()
      try:
        self._navigate(page, page_url)
        self._dismiss_login_modal(page)
        self._wait_for_posts(page)
        scroll_rounds = self._scroll_until_enough_posts(page, num_posts)
        html = page.content()
        article_count = page.locator(POST_ARTICLE_SELECTOR).count()
        login_wall_detected = self._detect_login_wall(
          page, html, article_count, session_loaded=session_loaded
        )
      finally:
        context.close()
        browser.close()

    if not html:
      raise ScraperNavigationError("Failed to retrieve page content.")

    debug_html_path = self._maybe_save_debug_html(html, page_url)
    logger.info(
      "Loaded %s | html=%d bytes | articles=%d | scroll_rounds=%d | login_wall=%s | session=%s",
      page_url,
      len(html),
      article_count,
      scroll_rounds,
      login_wall_detected,
      session_loaded,
    )

    return PageLoadResult(
      html=html,
      article_count=article_count,
      scroll_rounds=scroll_rounds,
      login_wall_detected=login_wall_detected,
      session_loaded=session_loaded,
      debug_html_path=debug_html_path,
    )

  def load_page_html(self, page_url: str, num_posts: int = 50) -> str:
    return self.load_page(page_url, num_posts=num_posts).html

  def _resolve_storage_path(self) -> Path | None:
    if self.storage_state_path:
      path = Path(self.storage_state_path)
      return path if path.exists() else None
    return resolve_storage_state_path()

  def _navigate(self, page: Page, page_url: str) -> None:
    from src.exceptions import ScraperNavigationError

    try:
      response = page.goto(page_url, wait_until="domcontentloaded", timeout=60000)
    except Exception as exc:
      raise ScraperNavigationError(
        f"Could not load page: {page_url}. Check the URL and try again."
      ) from exc

    if response is not None and response.status >= 400:
      raise ScraperNavigationError(
        f"Page returned HTTP {response.status} for {page_url}."
      )

  def _dismiss_login_modal(self, page: Page) -> None:
    for selector in (LOGIN_CLOSE_SELECTOR, '[aria-label="Close login form"]'):
      try:
        close_button = page.locator(selector).first
        if close_button.is_visible(timeout=2000):
          close_button.click(timeout=2000)
          page.wait_for_timeout(1000)
          logger.info("Dismissed login modal via %s", selector)
          return
      except Exception:
        continue

  def _wait_for_posts(self, page: Page) -> None:
    try:
      page.wait_for_selector(POST_ARTICLE_SELECTOR, timeout=15000)
    except Exception:
      logger.warning("Timed out waiting for post articles to appear.")

    try:
      page.wait_for_load_state("networkidle", timeout=15000)
    except Exception:
      pass

    page.wait_for_timeout(int(self.scroll_pause * 1000))

  def _scroll_until_enough_posts(self, page: Page, num_posts: int) -> int:
    last_height = 0
    stable_rounds = 0
    scroll_rounds = 0

    for _ in range(self.max_scrolls):
      post_count = page.locator(POST_ARTICLE_SELECTOR).count()
      if post_count >= num_posts:
        break

      page.evaluate("window.scrollTo(0, document.body.scrollHeight)")
      page.wait_for_timeout(int(self.scroll_pause * 1000))
      scroll_rounds += 1

      current_height = page.evaluate("document.body.scrollHeight")
      if current_height == last_height:
        stable_rounds += 1
        if stable_rounds >= 2:
          break
      else:
        stable_rounds = 0
        last_height = current_height

    return scroll_rounds

  def _detect_login_wall(
    self,
    page: Page | None,
    html: str,
    article_count: int,
    session_loaded: bool = False,
  ) -> bool:
    password_visible = False
    if page is not None:
      try:
        password_visible = page.locator(PASSWORD_SELECTOR).first.is_visible(timeout=1000)
      except Exception:
        password_visible = False

    lowered = html.lower()
    has_password_input = password_visible or 'name="pass"' in lowered or 'type="password"' in lowered
    has_login_prompt = "log in" in lowered and (
      "forgot account" in lowered or "forgot password" in lowered
    )

    if not (has_password_input and has_login_prompt):
      return False

    if not session_loaded:
      return True

    return article_count < 3

  def _maybe_save_debug_html(self, html: str, page_url: str) -> str | None:
    if not self.debug:
      return None

    output_dir = Path(os.getenv("SCRAPER_DEBUG_DIR", "output"))
    output_dir.mkdir(parents=True, exist_ok=True)
    slug = re.sub(r"[^a-zA-Z0-9]+", "_", page_url.split("facebook.com")[-1]).strip("_") or "page"
    timestamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    path = output_dir / f"debug_{slug}_{timestamp}.html"
    path.write_text(html, encoding="utf-8")
    logger.info("Saved debug HTML to %s", path)
    return str(path)
