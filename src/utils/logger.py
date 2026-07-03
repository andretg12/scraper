from __future__ import annotations

import logging
import os


def get_logger(name: str) -> logging.Logger:
  logger = logging.getLogger(name)
  if not logger.handlers:
    handler = logging.StreamHandler()
    handler.setFormatter(
      logging.Formatter("%(asctime)s [%(levelname)s] %(name)s: %(message)s")
    )
    logger.addHandler(handler)

  level = os.getenv("SCRAPER_LOG_LEVEL", "INFO").upper()
  logger.setLevel(getattr(logging, level, logging.INFO))
  return logger
