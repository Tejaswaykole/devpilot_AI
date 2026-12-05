from collections import defaultdict, deque
import threading
import time
from fastapi import HTTPException, status

from app.core.config import settings


class SlidingWindowRateLimiter:
    """Thread-safe per-user sliding-window rate limiter."""

    def __init__(self, max_requests: int | None = None, window_seconds: int = 60) -> None:
        self._max_requests = max_requests
        self._window_seconds = window_seconds
        self._hits: dict[str, deque[float]] = defaultdict(deque)
        self._lock = threading.Lock()

    def check(self, user_id: str) -> None:
        limit = self._max_requests if self._max_requests is not None else settings.ai_rate_limit_per_minute
        now = time.monotonic()
        cutoff = now - self._window_seconds

        with self._lock:
            q = self._hits[user_id]
            while q and q[0] <= cutoff:
                q.popleft()
            if len(q) >= limit:
                retry_after = max(1, int(self._window_seconds - (now - q[0])))
                raise HTTPException(
                    status_code=status.HTTP_429_TOO_MANY_REQUESTS,
                    detail="AI rate limit exceeded. Please wait before sending more requests.",
                    headers={"Retry-After": str(retry_after)},
                )
            q.append(now)

    def reset(self) -> None:
        with self._lock:
            self._hits.clear()


ai_rate_limiter = SlidingWindowRateLimiter()
