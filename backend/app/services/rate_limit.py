"""Small in-memory rate limiter (per server process, resets on restart)."""

import time

_hits: dict[str, list[float]] = {}
MAX_KEYS = 10_000


def allow(key: str, max_hits: int, window_seconds: int) -> bool:
    """Count one attempt for `key`; False once there were `max_hits` in the window."""
    now = time.time()
    hits = [t for t in _hits.get(key, []) if now - t < window_seconds]
    if len(hits) >= max_hits:
        return False
    if key not in _hits and len(_hits) >= MAX_KEYS:
        _hits.pop(next(iter(_hits)))
    _hits[key] = hits + [now]
    return True
