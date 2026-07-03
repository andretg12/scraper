from __future__ import annotations

from dataclasses import dataclass, field
from enum import Enum
from typing import Optional


class ScrapeStatus(str, Enum):
  SUCCESS = "success"
  PARTIAL = "partial"
  LOGIN_BLOCKED = "login_blocked"
  NO_POSTS = "no_posts"
  PARSE_FAILED = "parse_failed"


@dataclass
class Post:
  date: str
  reactions: int
  comments: int
  shares: int
  text: str = ""
  post_id: Optional[str] = None
  url: Optional[str] = None


@dataclass
class ScrapeDiagnostics:
  status: ScrapeStatus = ScrapeStatus.SUCCESS
  message: str = ""
  html_length: int = 0
  article_count: int = 0
  posts_parsed: int = 0
  posts_skipped: int = 0
  posts_requested: int = 0
  login_wall_detected: bool = False
  session_loaded: bool = False
  scroll_rounds: int = 0
  debug_html_path: Optional[str] = None

  @property
  def is_blocked(self) -> bool:
    return self.status == ScrapeStatus.LOGIN_BLOCKED

  @property
  def has_posts(self) -> bool:
    return self.posts_parsed > 0


@dataclass
class ParseResult:
  posts: list[Post] = field(default_factory=list)
  article_count: int = 0
  posts_skipped: int = 0


@dataclass
class PageLoadResult:
  html: str
  article_count: int = 0
  scroll_rounds: int = 0
  login_wall_detected: bool = False
  session_loaded: bool = False
  debug_html_path: Optional[str] = None


@dataclass
class ScrapeResult:
  posts: list[Post] = field(default_factory=list)
  page_url: str = ""
  diagnostics: ScrapeDiagnostics = field(default_factory=ScrapeDiagnostics)
