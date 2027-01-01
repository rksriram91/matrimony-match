"""Lightweight in-memory sliding-window IP rate limiter for Cloud Run instances.

Prevents scrapers and bots from abusing LLM chat or stuffing Evidence Lab votes
without needing an external Redis cluster.
"""
import threading
import time
from collections import deque
from typing import Deque, Dict


class SlidingWindowLimiter:
    def __init__(self):
        self._lock = threading.Lock()
        self._buckets: Dict[str, Deque[float]] = {}

    def allow(self, key: str, max_requests: int, window_seconds: int) -> bool:
        now = time.monotonic()
        cutoff = now - window_seconds
        with self._lock:
            q = self._buckets.get(key)
            if q is None:
                q = deque()
                self._buckets[key] = q
            while q and q[0] < cutoff:
                q.popleft()
            if len(q) >= max_requests:
                return False
            q.append(now)
            # Periodic memory hygiene
            if len(self._buckets) > 5000:
                stale = [k for k, v in self._buckets.items() if not v or v[-1] < cutoff]
                for k in stale[:1000]:
                    self._buckets.pop(k, None)
            return True


limiter = SlidingWindowLimiter()
