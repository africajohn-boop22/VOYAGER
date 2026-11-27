"""Tests for the sequential rate limiter."""
from __future__ import annotations

import sys
import unittest
from pathlib import Path

SCRIPTS_DIR = Path(__file__).resolve().parents[1] / "scripts"
sys.path.insert(0, str(SCRIPTS_DIR))

from rate_limiter import RateLimiter  # noqa: E402


class FakeClock:
    def __init__(self) -> None:
        self.now = 0.0
        self.sleeps: list[float] = []

    def clock(self) -> float:
        return self.now

    def sleep(self, seconds: float) -> None:
        self.sleeps.append(seconds)
        self.now += seconds


class RateLimiterTests(unittest.TestCase):
    def test_first_request_does_not_sleep(self) -> None:
        clock = FakeClock()
        limiter = RateLimiter(1.0, clock=clock.clock, sleep=clock.sleep)

        self.assertEqual(limiter.wait(), 0.0)
        self.assertEqual(clock.sleeps, [])

    def test_second_request_waits_for_minimum_interval(self) -> None:
        clock = FakeClock()
        limiter = RateLimiter(1.0, clock=clock.clock, sleep=clock.sleep)
        limiter.wait()
        clock.now = 0.25

        waited = limiter.wait()

        self.assertAlmostEqual(waited, 0.75)
        self.assertEqual(clock.sleeps, [0.75])

    def test_no_wait_when_interval_has_elapsed(self) -> None:
        clock = FakeClock()
        limiter = RateLimiter(1.0, clock=clock.clock, sleep=clock.sleep)
        limiter.wait()
        clock.now = 2.0

        self.assertEqual(limiter.wait(), 0.0)
        self.assertEqual(clock.sleeps, [])

    def test_zero_interval_never_sleeps(self) -> None:
        clock = FakeClock()
        limiter = RateLimiter(0.0, clock=clock.clock, sleep=clock.sleep)

        limiter.wait()
        limiter.wait()

        self.assertEqual(clock.sleeps, [])

    def test_negative_interval_is_rejected(self) -> None:
        with self.assertRaises(ValueError):
            RateLimiter(-1.0)


if __name__ == "__main__":
    unittest.main()
