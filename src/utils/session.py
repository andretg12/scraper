from __future__ import annotations

import os
from pathlib import Path

DEFAULT_STORAGE_PATH = Path("config/facebook_storage.json")


def resolve_storage_state_path() -> Path | None:
  candidates: list[str] = []
  env_path = os.getenv("FACEBOOK_STORAGE_STATE")
  if env_path:
    candidates.append(env_path)
  candidates.append(str(DEFAULT_STORAGE_PATH))

  for candidate in candidates:
    path = Path(candidate)
    if path.exists():
      return path
  return None


def has_facebook_session() -> bool:
  return resolve_storage_state_path() is not None
