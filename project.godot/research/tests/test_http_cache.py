"""Tests for the SQLite HTTP cache and cache-control handling."""
from __future__ import annotations

import sys
import tempfile
import unittest
from datetime import datetime, timezone
from email.utils import format_datetime
from pathlib import Path

SCRIPTS_DIR = Path(__file__).resolve().parents[1] / "scripts"
sys.path.insert(0, str(SCRIPTS_DIR))

from http_cache import (  # noqa: E402
    CacheEntry,
    HttpCache,
    compute_ttl_seconds,
    make_cache_key,
    normalize_headers,
)


class FakeTime:
    def __init__(self, now: float = 1000.0) -> None:
        self.now = now

    def __call__(self) -> float:
        return self.now


def make_entry(
    cache_key: str = "key",
    *,
    created_at: float = 1000.0,
    expires_at: float = 1060.0,
    status: int = 200,
    headers: dict[str, str] | None = None,
    body: bytes = b"{}",
) -> CacheEntry:
    return CacheEntry(
        cache_key=cache_key,
        method="GET",
        url="https://example.invalid/data",
        accept="application/json",
        status=status,
        headers=headers or {"content-type": "application/json"},
        body=body,
        created_at=created_at,
        expires_at=expires_at,
    )


class HttpCacheTests(unittest.TestCase):
    def setUp(self) -> None:
        self.temp_dir = tempfile.TemporaryDirectory()
        self.path = Path(self.temp_dir.name) / "cache.sqlite"
        self.clock = FakeTime()
        self.cache = HttpCache(self.path, 60.0, time_fn=self.clock)

    def tearDown(self) -> None:
        self.cache.close()
        self.temp_dir.cleanup()

    def test_set_and_get_fresh_entry(self) -> None:
        entry = make_entry()
        self.cache.set(entry)

        loaded = self.cache.get("key")

        self.assertIsNotNone(loaded)
        assert loaded is not None
        self.assertEqual(loaded.url, entry.url)
        self.assertEqual(loaded.headers, entry.headers)
        self.assertEqual(loaded.body, entry.body)
        self.assertEqual(loaded.status, 200)

    def test_expired_entry_is_a_miss(self) -> None:
        self.cache.set(make_entry(expires_at=1060.0))
        self.clock.now = 1060.0

        self.assertIsNone(self.cache.get("key"))

    def test_allow_stale_returns_expired_entry(self) -> None:
        self.cache.set(make_entry(expires_at=1060.0))
        self.clock.now = 2000.0

        loaded = self.cache.get("key", allow_stale=True)

        self.assertIsNotNone(loaded)

    def test_purge_expired_removes_only_stale_entries(self) -> None:
        self.cache.set(make_entry("fresh", expires_at=2000.0))
        self.cache.set(make_entry("stale", expires_at=1000.0))

        removed = self.cache.purge_expired()

        self.assertEqual(removed, 1)
        self.assertIsNotNone(self.cache.get("fresh"))
        self.assertIsNone(self.cache.get("stale"))

    def test_stats_counts_entries_and_expired(self) -> None:
        self.cache.set(make_entry("fresh", expires_at=2000.0))
        self.cache.set(make_entry("stale", expires_at=1000.0))

        stats = self.cache.stats()

        self.assertEqual(stats["entries"], 2)
        self.assertEqual(stats["expired"], 1)

    def test_persists_across_instances(self) -> None:
        self.cache.set(make_entry())
        self.cache.close()

        self.cache = HttpCache(self.path, 60.0, time_fn=self.clock)
        self.assertIsNotNone(self.cache.get("key"))

    def test_clear_removes_all_entries(self) -> None:
        self.cache.set(make_entry("a"))
        self.cache.set(make_entry("b"))

        self.cache.clear()

        self.assertEqual(self.cache.stats()["entries"], 0)

    def test_cache_key_includes_accept_header(self) -> None:
        json_key = make_cache_key("GET", "https://example.invalid/x", "application/json")
        text_key = make_cache_key("GET", "https://example.invalid/x", "text/plain")

        self.assertNotEqual(json_key, text_key)

    def test_normalize_headers_lowercases_names(self) -> None:
        self.assertEqual(
            normalize_headers({"Content-Type": "application/json", "Age": "3"}),
            {"content-type": "application/json", "age": "3"},
        )


class CacheControlTests(unittest.TestCase):
    def test_default_ttl_is_used_without_headers(self) -> None:
        self.assertEqual(compute_ttl_seconds({}, 60.0, now=1000.0), 60.0)

    def test_max_age_shorter_than_default_is_used(self) -> None:
        headers = {"Cache-Control": "public, max-age=10"}
        self.assertEqual(compute_ttl_seconds(headers, 60.0, now=1000.0), 10.0)

    def test_max_age_longer_than_default_is_capped(self) -> None:
        headers = {"Cache-Control": "max-age=3600"}
        self.assertEqual(compute_ttl_seconds(headers, 60.0, now=1000.0), 60.0)

    def test_no_store_is_not_cacheable(self) -> None:
        headers = {"Cache-Control": "no-store"}
        self.assertIsNone(compute_ttl_seconds(headers, 60.0, now=1000.0))

    def test_no_cache_is_not_cacheable(self) -> None:
        headers = {"Cache-Control": "no-cache"}
        self.assertIsNone(compute_ttl_seconds(headers, 60.0, now=1000.0))

    def test_max_age_zero_is_not_cacheable(self) -> None:
        headers = {"Cache-Control": "max-age=0"}
        self.assertIsNone(compute_ttl_seconds(headers, 60.0, now=1000.0))

    def test_expires_header_is_honored(self) -> None:
        expires = format_datetime(
            datetime.fromtimestamp(1030, timezone.utc), usegmt=True
        )
        headers = {"Expires": expires}
        self.assertAlmostEqual(
            compute_ttl_seconds(headers, 60.0, now=1000.0), 30.0, places=3
        )

    def test_age_header_reduces_ttl(self) -> None:
        headers = {"Cache-Control": "max-age=100", "Age": "40"}
        self.assertEqual(compute_ttl_seconds(headers, 60.0, now=1000.0), 20.0)

    def test_expired_expires_header_is_not_cacheable(self) -> None:
        expires = format_datetime(
            datetime.fromtimestamp(900, timezone.utc), usegmt=True
        )
        headers = {"Expires": expires}
        self.assertIsNone(compute_ttl_seconds(headers, 60.0, now=1000.0))


if __name__ == "__main__":
    unittest.main()
