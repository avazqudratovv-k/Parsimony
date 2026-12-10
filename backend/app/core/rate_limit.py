import threading
import time
from collections import defaultdict, deque

from fastapi import HTTPException, Request, status

from app.config import get_settings


class RateLimiter:
    """Sliding-window limit per client IP, kept in memory.

    Good enough for one backend process. Behind Nginx the real client IP arrives in
    X-Forwarded-For; we wire that up when we deploy (Day 10).
    """

    def __init__(self, max_calls: int, window_seconds: int) -> None:
        self.max_calls = max_calls
        self.window_seconds = window_seconds
        self._hits: dict[str, deque[float]] = defaultdict(deque)
        self._next_sweep = 0.0
        # Sync dependencies run in a thread pool, so all access to _hits is locked.
        self._lock = threading.Lock()

    def __call__(self, request: Request) -> None:
        key = request.client.host if request.client else "unknown"
        with self._lock:
            now = time.monotonic()
            self._sweep(now)
            hits = self._hits[key]
            while hits and now - hits[0] > self.window_seconds:
                hits.popleft()

            if len(hits) >= self.max_calls * get_settings().rate_limit_scale:
                raise HTTPException(
                    status_code=status.HTTP_429_TOO_MANY_REQUESTS,
                    detail="Too many attempts. Please try again later.",
                    headers={"Retry-After": str(self.window_seconds)},
                )
            hits.append(now)

    def _sweep(self, now: float) -> None:
        """Once per window, forget clients whose newest hit has expired."""
        if now < self._next_sweep:
            return
        self._next_sweep = now + self.window_seconds
        expired = [
            key
            for key, hits in self._hits.items()
            if not hits or now - hits[-1] > self.window_seconds  # empty when the limit is 0
        ]
        for key in expired:
            del self._hits[key]

    def reset(self) -> None:
        with self._lock:
            self._hits.clear()
            self._next_sweep = 0.0


signup_limiter = RateLimiter(max_calls=5, window_seconds=3600)
login_limiter = RateLimiter(max_calls=10, window_seconds=60)
demo_limiter = RateLimiter(max_calls=10, window_seconds=3600)
