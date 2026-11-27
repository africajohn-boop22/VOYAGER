"""Conservative sequential rate limiter for the VOYAGER research pipeline."""
from __future__ import annotations

import threading
import time
from typing import Callable


class RateLimiter:
    """Enforce a minimum interval between request starts.

    The client is sequential, but a lock is used so the limiter remains safe if
    a future caller shares it across threads.  The clock and sleep functions are
    injectable for deterministic tests.
    """

    def __init__(
        self,
        min_interval_seconds: float,
        *,
        clock: Callable[[], float] = time.monotonic,
        sleep: Callable[[float], None] = time.sleep,
    ) -> None:
        if min_interval_seconds < 0:
            raise ValueError("min_interval_seconds must be non-negative")
        self.min_interval_seconds = float(min_interval_seconds)
        self._clock = clock
        self._sleep = sleep
        self._last_request_at: float | None = None
        self._lock = threading.Lock()

    def wait(self) -> float:
        """Block until the next request may start; return seconds slept."""
        with self._lock:
            if self.min_interval_seconds <= 0:
                return 0.0

            now = self._clock()
            waited = 0.0
            if self._last_request_at is not None:
                remaining = self.min_interval_seconds - (now - self._last_request_at)
                if remaining > 0:
                    self._sleep(remaining)
                    waited = remaining
                    now = self._clock()

            self._last_request_at = now
            return waited
