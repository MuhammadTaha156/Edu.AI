"""In-memory sliding-window rate limiter.

Scope and limits (accepted for a single-instance FYP deployment): counters live in process memory, so they
reset on restart and are not shared between several backend instances. The per-account login lock
(users.failed_login_count / locked_until) is stored in the database and does not have this limit.
"""
from __future__ import annotations

from collections import defaultdict, deque

from app.core.clock import Clock


class RateLimiter:
    def __init__(self, name: str, max_events: int, window_seconds: int, clock: Clock):
        self.name = name
        self.max_events = max_events
        self.window = window_seconds
        self._clock = clock
        self._events: dict[str, deque[float]] = defaultdict(deque)
        self._last_sweep = clock().timestamp()

    def _sweep(self, now: float) -> None:
        """Drop keys whose events have all expired. Without this, one-off keys (random emails, spoofed IPs)
        would accumulate forever."""
        if now - self._last_sweep < self.window:
            return
        self._last_sweep = now
        for key in [k for k, ev in self._events.items() if not ev or ev[-1] <= now - self.window]:
            del self._events[key]

    def _prune(self, key: str, now: float) -> deque[float]:
        events = self._events[key]
        while events and events[0] <= now - self.window:
            events.popleft()
        if not events:
            self._events.pop(key, None)
            return self._events[key]
        return events

    def hit(self, key: str) -> tuple[bool, int]:
        """Record an event. Returns (allowed, retry_after_seconds)."""
        now = self._clock().timestamp()
        self._sweep(now)
        events = self._prune(key, now)
        if len(events) >= self.max_events:
            return False, max(1, int(events[0] + self.window - now) + 1)
        events.append(now)
        return True, 0

    def reset(self, key: str | None = None) -> None:
        if key is None:
            self._events.clear()
        else:
            self._events.pop(key, None)
