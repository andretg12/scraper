import time
from functools import wraps
from typing import Callable, TypeVar

T = TypeVar("T")


def with_retry(
  attempts: int = 3,
  backoff: float = 2.0,
  exceptions: tuple[type[Exception], ...] = (Exception,),
) -> Callable[[Callable[..., T]], Callable[..., T]]:
  def decorator(func: Callable[..., T]) -> Callable[..., T]:
    @wraps(func)
    def wrapper(*args, **kwargs) -> T:
      delay = backoff
      last_error: Exception | None = None
      for attempt in range(1, attempts + 1):
        try:
          return func(*args, **kwargs)
        except exceptions as exc:
          last_error = exc
          if attempt == attempts:
            break
          time.sleep(delay)
          delay *= backoff
      raise last_error  # type: ignore[misc]

    return wrapper

  return decorator
