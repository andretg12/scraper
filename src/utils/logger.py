from __future__ import annotations

import logging
import os

_CONFIGURED = False


def get_logger(name: str) -> logging.Logger:
  global _CONFIGURED
  if not _CONFIGURED:
    logging.basicConfig(
      level=getattr(logging, os.getenv("SCRAPER_LOG_LEVEL", "INFO").upper(), logging.INFO),
      format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
    )
    _CONFIGURED = True
  return logging.getLogger(name)
