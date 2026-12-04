"""In-memory rate limits so a public page can't run up the LLM bill.

- Per visitor: at most `per_visitor` questions in a sliding `window` (seconds).
- Global: at most `daily_cap` questions per UTC day across all visitors.

In-memory is fine for a single container; with several replicas use Redis instead.
"""
from __future__ import annotations

import threading
import time
from collections import defaultdict, deque
from datetime import datetime, timezone
from typing import Callable


class RateLimiter:
    def __init__(self, per_visitor: int = 10, window: float = 600, daily_cap: int = 300,
                 clock: Callable[[], float] = time.time):
        self.per_visitor, self.window, self.daily_cap, self.clock = per_visitor, window, daily_cap, clock
        self._hits: dict[str, deque[float]] = defaultdict(deque)
        self._day: str | None = None
        self._day_count = 0
        self._lock = threading.Lock()

    def check(self, visitor: str) -> str | None:
        """Record a request. Returns None if allowed, or the reason it was refused."""
        now = self.clock()
        day = datetime.fromtimestamp(now, timezone.utc).strftime("%Y-%m-%d")
        with self._lock:
            if day != self._day:
                self._day, self._day_count = day, 0
            if self._day_count >= self.daily_cap:
                return "The assistant has reached its daily limit. Please try again tomorrow."
            hits = self._hits[visitor]
            while hits and now - hits[0] >= self.window:
                hits.popleft()
            if len(hits) >= self.per_visitor:
                return "Too many questions in a short time. Please wait a few minutes."
            hits.append(now)
            self._day_count += 1
            return None
