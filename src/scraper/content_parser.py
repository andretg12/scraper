from __future__ import annotations

import re
from typing import Optional

from bs4 import BeautifulSoup, Tag

from src.exceptions import ScraperParseError
from src.models import ParseResult, Post
from src.utils.logger import get_logger

POST_ARTICLE_SELECTOR = 'div[role="article"]'
MESSAGE_PREVIEW_SELECTOR = 'div[data-ad-preview="message"]'
MESSAGE_COMET_SELECTOR = "div[data-ad-comet-preview='message']"

COUNT_PATTERN = re.compile(r"(\d[\d,]*)")
WHITESPACE_PATTERN = re.compile(r"\s+")
ISO_DATE_PATTERN = re.compile(r"\d{4}-\d{2}-\d{2}")

INVALID_DATE_VALUES = {
  "facebook",
  "verified account",
  "see more",
  "see all",
  "follow",
  "followers",
  "posts",
  "about",
  "photos",
  "reels",
  "more",
  "log in",
  "sign up",
}

logger = get_logger(__name__)


class ContentParser:
  def parse_posts(self, html: str, page_url: str = "") -> ParseResult:
    if not html or not html.strip():
      raise ScraperParseError("Page HTML was empty.")

    soup = BeautifulSoup(html, "lxml")
    post_elements = self._find_post_elements(soup)
    article_count = len(post_elements)

    if not post_elements:
      logger.warning("No post article elements found in HTML (%d bytes)", len(html))
      return ParseResult(posts=[], article_count=0, posts_skipped=0)

    posts: list[Post] = []
    seen_keys: set[str] = set()
    posts_skipped = 0

    for element in post_elements:
      post = self._parse_post_element(element, page_url)
      if post is None:
        posts_skipped += 1
        continue

      dedupe_key = post.post_id or f"{post.date}|{post.text[:120]}|{post.reactions}|{post.url or ''}"
      if dedupe_key in seen_keys:
        posts_skipped += 1
        continue

      seen_keys.add(dedupe_key)
      posts.append(post)

    logger.info(
      "Parsed %d posts from %d article elements (%d skipped)",
      len(posts),
      article_count,
      posts_skipped,
    )
    return ParseResult(posts=posts, article_count=article_count, posts_skipped=posts_skipped)

  def _find_post_elements(self, soup: BeautifulSoup) -> list[Tag]:
    articles = soup.select(POST_ARTICLE_SELECTOR)
    if articles:
      top_level = [article for article in articles if article.find_parent(POST_ARTICLE_SELECTOR) is None]
      if top_level:
        return top_level
      return articles

    legacy_posts = soup.select("div.rq0escxv.l9j0dhe7.du4w35lb.hybvsw6c.io0zqebd")
    if legacy_posts:
      return legacy_posts

    message_nodes = soup.select(f"{MESSAGE_PREVIEW_SELECTOR}, {MESSAGE_COMET_SELECTOR}")
    if message_nodes:
      elements: list[Tag] = []
      for node in message_nodes:
        parent = node.find_parent("div", attrs={"role": "article"})
        elements.append(parent if parent is not None else node)
      return elements

    return []

  def _parse_post_element(self, element: Tag, page_url: str) -> Optional[Post]:
    if not isinstance(element, Tag):
      return None

    text = self._extract_text(element)
    reactions = self._extract_count(element, ("reaction", "like"))
    comments = self._extract_comment_count(element)
    shares = self._extract_share_count(element)
    post_id = element.get("data-post-id")
    url = self._extract_post_url(element, page_url)
    date = self._extract_date(element)

    if not self._is_likely_post(text, reactions, comments, shares, url):
      return None

    if not date:
      date = "Unknown date"

    return Post(
      date=date,
      reactions=reactions,
      comments=comments,
      shares=shares,
      text=text,
      post_id=post_id,
      url=url,
    )

  def _is_likely_post(
    self,
    text: str,
    reactions: int,
    comments: int,
    shares: int,
    url: Optional[str],
  ) -> bool:
    has_text = len(text.strip()) >= 20
    has_engagement = reactions > 0 or comments > 0 or shares > 0
    has_permalink = bool(url and ("/posts/" in url or "story_fbid" in url or "/permalink/" in url))
    return has_text or has_engagement or has_permalink

  def _extract_date(self, element: Tag) -> str:
    time_tag = element.find("time")
    if time_tag is not None:
      datetime_value = time_tag.get("datetime")
      if datetime_value and self._is_valid_date(str(datetime_value)):
        return str(datetime_value).strip()
      text = time_tag.get_text(strip=True)
      if self._is_valid_date(text):
        return text

    for abbr in element.find_all("abbr"):
      text = abbr.get_text(strip=True)
      if self._is_valid_date(text):
        return text
      data_utime = abbr.get("data-utime")
      if data_utime:
        return str(data_utime)

    for anchor in element.select('a[href*="/posts/"], a[href*="permalink"], a[href*="story_fbid"]'):
      for node in anchor.find_all(["span", "abbr"]):
        text = node.get_text(strip=True)
        if self._is_valid_date(text):
          return text

    for anchor in element.select('a[role="link"] span'):
      text = anchor.get_text(strip=True)
      if self._is_valid_date(text):
        return text

    legacy_date = element.select_one("span.tojvnm2t a span, span.tojvnm2t span")
    if legacy_date is not None:
      text = legacy_date.get_text(strip=True)
      if self._is_valid_date(text):
        return text

    return ""

  def _extract_text(self, element: Tag) -> str:
    for selector in (MESSAGE_PREVIEW_SELECTOR, MESSAGE_COMET_SELECTOR):
      message = element.select_one(selector)
      if message is not None:
        return WHITESPACE_PATTERN.sub(" ", message.get_text(" ", strip=True))
    return ""

  def _extract_count(self, element: Tag, keywords: tuple[str, ...]) -> int:
    for node in element.find_all(["span", "div"], attrs={"aria-label": True}):
      aria_label = str(node.get("aria-label", "")).lower()
      if any(keyword in aria_label for keyword in keywords):
        return self._parse_count_text(aria_label)

    legacy_react = element.select_one("span.bzsjyuwj span span, span[aria-label*='reaction'] span")
    if legacy_react is not None:
      return self._parse_count_text(legacy_react.get_text(" ", strip=True))

    return 0

  def _extract_comment_count(self, element: Tag) -> int:
    for node in element.find_all(["span", "div"], attrs={"aria-label": True}):
      aria_label = str(node.get("aria-label", "")).lower()
      if "comment" in aria_label:
        return self._parse_count_text(aria_label)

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
    for node in element.find_all(["span", "div"], attrs={"aria-label": True}):
      aria_label = str(node.get("aria-label", "")).lower()
      if "share" in aria_label:
        return self._parse_count_text(aria_label)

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
    return None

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

  def _is_valid_date(self, value: str) -> bool:
    if not value:
      return False

    normalized = value.strip().lower()
    if normalized in INVALID_DATE_VALUES:
      return False

    if any(token in normalized for token in INVALID_DATE_VALUES):
      return False

    if ISO_DATE_PATTERN.search(value):
      return True

    markers = (
      "jan", "feb", "mar", "apr", "may", "jun",
      "jul", "aug", "sep", "oct", "nov", "dec",
      "yesterday", "today", "hrs", "hr", "min", "sec",
      "hour", "minute", "day", "week", "month", "year", "at ",
    )
    if any(marker in normalized for marker in markers):
      return True

    return bool(re.search(r"\d", value)) and len(normalized) <= 40
