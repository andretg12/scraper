class ScraperError(Exception):
  """Base exception for scraper failures."""


class ScraperNavigationError(ScraperError):
  """Raised when the browser cannot load the target page."""


class ScraperParseError(ScraperError):
  """Raised when page HTML cannot be parsed into posts."""
