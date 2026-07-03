from dataclasses import dataclass, field
from typing import Optional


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
class ScrapeResult:
  posts: list[Post] = field(default_factory=list)
  page_url: str = ""
