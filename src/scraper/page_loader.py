from playwright.sync_api import Page, sync_playwright

from src.exceptions import ScraperNavigationError

POST_ARTICLE_SELECTOR = 'div[role="article"]'
LOGIN_CLOSE_SELECTOR = '[aria-label="Close"]'


class PageLoader:
  def __init__(
    self,
    headless: bool = True,
    scroll_pause: float = 2.0,
    max_scrolls: int = 50,
  ):
    self.headless = headless
    self.scroll_pause = scroll_pause
    self.max_scrolls = max_scrolls

  def load_page_html(self, page_url: str, num_posts: int = 50) -> str:
    if not page_url or not page_url.strip():
      raise ScraperNavigationError("A valid Facebook page URL is required.")

    page_url = page_url.strip()
    if "facebook.com" not in page_url:
      raise ScraperNavigationError("URL must be a facebook.com page link.")

    with sync_playwright() as playwright:
      browser = playwright.chromium.launch(headless=self.headless)
      context = browser.new_context(
        user_agent=(
          "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 "
          "(KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"
        ),
        viewport={"width": 1280, "height": 900},
      )
      page = context.new_page()
      try:
        self._navigate(page, page_url)
        self._dismiss_login_modal(page)
        self._wait_for_posts(page)
        self._scroll_until_enough_posts(page, num_posts)
        html = page.content()
      finally:
        context.close()
        browser.close()

    if not html:
      raise ScraperNavigationError("Failed to retrieve page content.")

    return html

  def _navigate(self, page: Page, page_url: str) -> None:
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
    try:
      close_button = page.locator(LOGIN_CLOSE_SELECTOR).first
      if close_button.is_visible(timeout=3000):
        close_button.click(timeout=3000)
        page.wait_for_timeout(1000)
    except Exception:
      pass

  def _wait_for_posts(self, page: Page) -> None:
    try:
      page.wait_for_selector(POST_ARTICLE_SELECTOR, timeout=15000)
    except Exception:
      pass

    try:
      page.wait_for_load_state("networkidle", timeout=15000)
    except Exception:
      pass

    page.wait_for_timeout(int(self.scroll_pause * 1000))

  def _scroll_until_enough_posts(self, page: Page, num_posts: int) -> None:
    last_height = 0
    stable_rounds = 0

    for _ in range(self.max_scrolls):
      post_count = page.locator(POST_ARTICLE_SELECTOR).count()
      if post_count >= num_posts:
        break

      page.evaluate("window.scrollTo(0, document.body.scrollHeight)")
      page.wait_for_timeout(int(self.scroll_pause * 1000))

      current_height = page.evaluate("document.body.scrollHeight")
      if current_height == last_height:
        stable_rounds += 1
        if stable_rounds >= 2:
          break
      else:
        stable_rounds = 0
        last_height = current_height
