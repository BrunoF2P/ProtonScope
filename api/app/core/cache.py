from collections.abc import Callable
from threading import Lock
from time import time
from typing import Any

_cache: dict[str, tuple[float, Any]] = {}
_lock = Lock()


def get_or_set_cache(key: str, ttl_seconds: int, factory: Callable[[], Any]) -> Any:
    now = time()
    with _lock:
        cached = _cache.get(key)
        if cached:
            expires_at, value = cached
            if expires_at > now:
                return value

    value = factory()
    with _lock:
        _cache[key] = (now + ttl_seconds, value)
    return value


def invalidate_prefix(prefix: str) -> None:
    with _lock:
        keys = [k for k in _cache if k.startswith(prefix)]
        for key in keys:
            _cache.pop(key, None)
