import re
from typing import Optional

from bs4 import BeautifulSoup, Tag

from src.exceptions import NoPostsFoundError, ScraperParseError
from src.models import Post

POST_ARTICLE_SELECTOR = 'div[role="article"]'
MESSAGE_PREVIEW_SELECTOR = 'div[data-ad-preview="message"]'

COUNT_PATTERN = re.compile(r"(\d[\d,]*)")
WHITESPACE_PATTERN = re.compile(r"\s+")


class ContentParser:
  def parse_posts(self, html: str, page_url: str = "") -> list[Post]:
    if not html or not html.strip():
      raise ScraperParseError("Page HTML was empty.")

    soup = BeautifulSoup(html, "lxml")
    post_elements = self._find_post_elements(soup)

    if not post_elements:
      raise NoPostsFoundError(
        "No posts found. The page layout may have changed or the URL may be private."
      )

    posts: list[Post] = []
    seen_keys: set[str] = set()

    for element in post_elements:
      post = self._parse_post_element(element, page_url)
      if post is None:
        continue

      dedupe_key = post.post_id or f"{post.date}|{post.text[:80]}|{post.reactions}"
      if dedupe_key in seen_keys:
        continue
      seen_keys.add(dedupe_key)
      posts.append(post)

    if not posts:
      raise NoPostsFoundError("Posts were detected on the page but none could be parsed.")

    return posts

  def _find_post_elements(self, soup: BeautifulSoup) -> list[Tag]:
    articles = soup.select(POST_ARTICLE_SELECTOR)
    if articles:
      return articles

    legacy_posts = soup.select(
      "div.rq0escxv.l9j0dhe7.du4w35lb.hybvsw6c.io0zqebd"
    )
    if legacy_posts:
      return legacy_posts

    message_nodes = soup.select(MESSAGE_PREVIEW_SELECTOR)
    if message_nodes:
      return [node.find_parent(POST_ARTICLE_SELECTOR) or node for node in message_nodes]

    return []

  def _parse_post_element(self, element: Tag, page_url: str) -> Optional[Post]:
    if not isinstance(element, Tag):
      return None

    date = self._extract_date(element)
    if not date:
      return None

    text = self._extract_text(element)
    reactions = self._extract_count(element, ("reaction", "like"))
    comments = self._extract_comment_count(element)
    shares = self._extract_share_count(element)
    post_id = element.get("data-post-id")
    url = self._extract_post_url(element, page_url)

    return Post(
      date=date,
      reactions=reactions,
      comments=comments,
      shares=shares,
      text=text,
      post_id=post_id,
      url=url,
    )

  def _extract_date(self, element: Tag) -> str:
    time_tag = element.find("time")
    if time_tag is not None:
      datetime_value = time_tag.get("datetime")
      if datetime_value:
        return str(datetime_value).strip()
      text = time_tag.get_text(strip=True)
      if text:
        return text

    abbr = element.find("abbr")
    if abbr is not None:
      text = abbr.get_text(strip=True)
      if text:
        return text

    for anchor in element.select('a[role="link"] span'):
      text = anchor.get_text(strip=True)
      if text and self._looks_like_date(text):
        return text

    legacy_date = element.select_one(
      "span.tojvnm2t a span, span.tojvnm2t span, a[role='link'] span"
    )
    if legacy_date is not None:
      text = legacy_date.get_text(strip=True)
      if text:
        return text

    return ""

  def _extract_text(self, element: Tag) -> str:
    message = element.select_one(MESSAGE_PREVIEW_SELECTOR)
    if message is not None:
      return WHITESPACE_PATTERN.sub(" ", message.get_text(" ", strip=True))

    legacy_message = element.select_one("div[data-ad-comet-preview='message']")
    if legacy_message is not None:
      return WHITESPACE_PATTERN.sub(" ", legacy_message.get_text(" ", strip=True))

    return ""

  def _extract_count(self, element: Tag, keywords: tuple[str, ...]) -> int:
    for node in element.find_all(["span", "div"], attrs={"aria-label": True}):
      aria_label = str(node.get("aria-label", "")).lower()
      if any(keyword in aria_label for keyword in keywords):
        return self._parse_count_text(aria_label)

    legacy_react = element.select_one(
      "span.bzsjyuwj span span, span[aria-label*='reaction'] span"
    )
    if legacy_react is not None:
      return self._parse_count_text(legacy_react.get_text(" ", strip=True))

    return 0

  def _extract_comment_count(self, element: Tag) -> int:
    for node in element.find_all(["span", "div"]):
      text = node.get_text(" ", strip=True).lower()
      if "comment" in text:
        count = self._parse_count_text(text)
        if count > 0:
          return count

    legacy_comment = element.select_one("div.gtad4xkn:nth-child(1) span")
    if legacy_comment is not None:
      return self._parse_count_text(legacy_comment.get_text(" ", strip=True))

    return 0

  def _extract_share_count(self, element: Tag) -> int:
    for node in element.find_all(["span", "div"]):
      text = node.get_text(" ", strip=True).lower()
      if "share" in text:
        count = self._parse_count_text(text)
        if count > 0:
          return count

    legacy_share = element.select_one("div.gtad4xkn:nth-child(2) span")
    if legacy_share is not None:
      return self._parse_count_text(legacy_share.get_text(" ", strip=True))

    return 0

  def _extract_post_url(self, element: Tag, page_url: str) -> Optional[str]:
    for anchor in element.find_all("a", href=True):
      href = str(anchor["href"])
      if "/posts/" in href or "story_fbid" in href or "/permalink/" in href:
        if href.startswith("/"):
          return f"https://www.facebook.com{href}"
        return href
    return page_url or None

  def _parse_count_text(self, value: str) -> int:
    if not value:
      return 0

    normalized = value.replace(",", "")
    match = COUNT_PATTERN.search(normalized)
    if not match:
      return 0

    try:
      return int(match.group(1).replace(",", ""))
    except ValueError:
      return 0

  def _looks_like_date(self, value: str) -> bool:
    lowered = value.lower()
    markers = (
      "jan", "feb", "mar", "apr", "may", "jun",
      "jul", "aug", "sep", "oct", "nov", "dec",
      "yesterday", "today", "at ",
      "hour", "minute", "day", "week", "month", "year",
    )
    return any(marker in lowered for marker in markers) or bool(re.search(r"\d", value))
