"""Utility helpers for logging execution time and surfacing errors."""

from __future__ import annotations

import functools
import logging
import time
from typing import Any, Callable, TypeVar, cast

logging.basicConfig(level=logging.INFO)

F = TypeVar("F", bound=Callable[..., Any])


def log_execution_time(func: F) -> F:
    """Decorator that logs execution time and surfaces exceptions."""

    @functools.wraps(func)
    def wrapper(*args: Any, **kwargs: Any) -> Any:
        start = time.time()
        try:
            result = func(*args, **kwargs)
            elapsed = time.time() - start
            logging.info("%s completed in %.2fs", func.__name__, elapsed)
            return result
        except Exception as exc:  # pragma: no cover - log and re-raise
            elapsed = time.time() - start
            logging.error("Error in %s after %.2fs: %s", func.__name__, elapsed, exc)
            raise

    return cast(F, wrapper)


__all__ = ["log_execution_time"]


