"""Shared utilities for API route handlers."""

import asyncio
import inspect
from typing import Any, Callable


async def call(fn: Callable[..., Any], *args: Any, **kwargs: Any) -> Any:
    """Invoke async callables directly and run sync callables in a worker thread."""
    if inspect.iscoroutinefunction(fn):
        return await fn(*args, **kwargs)
    return await asyncio.to_thread(fn, *args, **kwargs)
