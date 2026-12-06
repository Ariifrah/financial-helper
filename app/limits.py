"""In-memory rate limiter and LRU cache. Fine for one container; use Redis/Cloud Armor if you scale out."""
from __future__ import annotations

import time
from collections import OrderedDict, defaultdict, deque
from threading import Lock


class RateLimiter:
    def __init__(self, max_per_minute: int):
        self.max, self.hits, self.lock = max_per_minute, defaultdict(deque), Lock()

    def allow(self, key: str) -> bool:
        now = time.monotonic()
        with self.lock:
            q = self.hits[key]
            while q and now - q[0] > 60:
                q.popleft()
            if len(q) >= self.max:
                return False
            q.append(now)
            return True


class LRUCache:
    def __init__(self, size: int):
        self.size, self.data, self.lock = size, OrderedDict(), Lock()

    def get(self, key):
        with self.lock:
            if key in self.data:
                self.data.move_to_end(key)
                return self.data[key]
        return None

    def put(self, key, value) -> None:
        with self.lock:
            self.data[key] = value
            self.data.move_to_end(key)
            while len(self.data) > self.size:
                self.data.popitem(last=False)
