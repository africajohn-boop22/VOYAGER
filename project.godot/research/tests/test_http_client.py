"""Tests for the HTTP client using mocked transports (no real network)."""
from __future__ import annotations

import io
import sys
import unittest
import urllib.error
from datetime import datetime, timezone
from email.utils import format_datetime
from pathlib import Path

SCRIPTS_DIR = Path(__file__).resolve().parents[1] / "scripts"
sys.path.insert(0, str(SCRIPTS_DIR))

from http_cache import HttpCache  # noqa: E402
from http_client import (  # noqa: E402
    HttpClient,
    HttpClientError,
    HttpResponseTooLargeError,
    HttpRetryExhaustedError,
    HttpTimeoutError,
    parse_retry_after,
)
from rate_limiter import RateLimiter  # noqa: E402

APPROVED_UA = "VOYAGER-ResearchBot/0.1 (africajohn67@gmail.com)"
URL = "https://example.invalid/data"


class FakeClock:
    def __init__(self) -> None:
        self.now = 0.0
        self.sleeps: list[float] = []

    def now_fn(self) -> float:
        return self.now

    def sleep(self, seconds: float) -> None:
        self.sleeps.append(seconds)
        self.now += seconds


class FakeResponse:
    def __init__(
        self,
        status: int = 200,
        headers: dict[str, str] | None = None,
        body: bytes = b"{}",
    ) -> None:
        self.status = status
        self.headers = headers or {}
        self._body = body
        self.closed = False

    def read(self, n: int = -1) -> bytes:
        if n is None or n < 0:
            return self._body
        return self._body[:n]

    def getcode(self) -> int:
        return self.status

    def close(self) -> None:
        self.closed = True


class SequenceTransport:
    def __init__(self, *results: object) -> None:
        self.results = list(results)
        self.calls: list[tuple[object, float]] = []

    def __call__(self, request: object, timeout: float) -> object:
        self.calls.append((request, timeout))
        result = self.results.pop(0)
        if isinstance(result, BaseException):
            raise result
        return result


def http_error(
    code: int, headers: dict[str, str] | None = None, body: bytes = b"error"
) -> urllib.error.HTTPError:
    return urllib.error.HTTPError(
        URL, code, "error", headers or {}, io.BytesIO(body)
    )


class HttpClientTests(unittest.TestCase):
    def make_client(
        self,
        transport: SequenceTransport,
        *,
        max_retries: int = 2,
        backoff_base: float = 0.0,
        backoff_max: float = 10.0,
        min_interval: float = 0.0,
        max_response_bytes: int = 1000,
        cache_ttl: float = 60.0,
    ) -> HttpClient:
        self.clock = FakeClock()
        self.cache = HttpCache(":memory:", cache_ttl, time_fn=self.clock.now_fn)
        self.addCleanup(self.cache.close)
        limiter = RateLimiter(
            min_interval, clock=self.clock.now_fn, sleep=self.clock.sleep
        )
        return HttpClient(
            user_agent=APPROVED_UA,
            cache=self.cache,
            rate_limiter=limiter,
            timeout_seconds=1.0,
            max_retries=max_retries,
            backoff_base_seconds=backoff_base,
            backoff_max_seconds=backoff_max,
            respect_retry_after=True,
            max_response_bytes=max_response_bytes,
            cache_ttl_seconds=cache_ttl,
            transport=transport,
            sleep=self.clock.sleep,
            now=self.clock.now_fn,
        )

    def test_successful_get_returns_body_and_headers(self) -> None:
        transport = SequenceTransport(
            FakeResponse(
                200,
                {"Content-Type": "application/json"},
                b'{"ok": true}',
            )
        )
        client = self.make_client(transport)

        response = client.get(URL)

        self.assertEqual(response.status, 200)
        self.assertEqual(response.body, b'{"ok": true}')
        self.assertFalse(response.from_cache)
        self.assertEqual(response.attempts, 1)
        self.assertEqual(response.json(), {"ok": True})
        self.assertEqual(response.headers["content-type"], "application/json")

        request, timeout = transport.calls[0]
        self.assertEqual(timeout, 1.0)
        self.assertEqual(request.get_method(), "GET")
        self.assertEqual(request.get_header("User-agent"), APPROVED_UA)
        self.assertEqual(request.get_header("Accept"), "application/json")
        self.assertEqual(request.get_header("Accept-encoding"), "identity")

    def test_get_json_parses_response(self) -> None:
        transport = SequenceTransport(FakeResponse(200, {}, b'{"value": 7}'))
        client = self.make_client(transport)

        self.assertEqual(client.get_json(URL), {"value": 7})

    def test_cache_hit_skips_transport(self) -> None:
        transport = SequenceTransport(FakeResponse(200, {}, b"body"))
        client = self.make_client(transport)

        first = client.get(URL)
        second = client.get(URL)

        self.assertFalse(first.from_cache)
        self.assertTrue(second.from_cache)
        self.assertEqual(len(transport.calls), 1)
        self.assertEqual(second.body, b"body")

    def test_cache_expiry_causes_a_new_request(self) -> None:
        transport = SequenceTransport(
            FakeResponse(200, {}, b"first"),
            FakeResponse(200, {}, b"second"),
        )
        client = self.make_client(transport, cache_ttl=60.0)

        client.get(URL)
        self.clock.now = 61.0
        response = client.get(URL)

        self.assertFalse(response.from_cache)
        self.assertEqual(response.body, b"second")
        self.assertEqual(len(transport.calls), 2)

    def test_no_store_response_is_not_cached(self) -> None:
        transport = SequenceTransport(
            FakeResponse(200, {"Cache-Control": "no-store"}, b"a"),
            FakeResponse(200, {"Cache-Control": "no-store"}, b"b"),
        )
        client = self.make_client(transport)

        client.get(URL)
        response = client.get(URL)

        self.assertFalse(response.from_cache)
        self.assertEqual(len(transport.calls), 2)

    def test_timeout_retries_then_raises(self) -> None:
        transport = SequenceTransport(
            TimeoutError("timed out"),
            TimeoutError("timed out"),
            TimeoutError("timed out"),
        )
        client = self.make_client(
            transport, max_retries=2, backoff_base=0.5, backoff_max=10.0
        )

        with self.assertRaises(HttpTimeoutError):
            client.get(URL)

        self.assertEqual(len(transport.calls), 3)
        self.assertEqual(self.clock.sleeps, [0.5, 1.0])

    def test_urlerror_retries_then_succeeds(self) -> None:
        transport = SequenceTransport(
            urllib.error.URLError("temporary failure"),
            FakeResponse(200, {}, b"ok"),
        )
        client = self.make_client(transport, max_retries=2, backoff_base=0.25)

        response = client.get(URL)

        self.assertEqual(response.attempts, 2)
        self.assertEqual(self.clock.sleeps, [0.25])

    def test_429_respects_retry_after_seconds(self) -> None:
        transport = SequenceTransport(
            http_error(429, {"Retry-After": "2"}),
            FakeResponse(200, {}, b"ok"),
        )
        client = self.make_client(transport, max_retries=1, backoff_base=10.0)

        response = client.get(URL)

        self.assertEqual(response.attempts, 2)
        self.assertEqual(self.clock.sleeps, [2.0])

    def test_429_respects_retry_after_http_date(self) -> None:
        retry_at = format_datetime(
            datetime.fromtimestamp(1005, timezone.utc), usegmt=True
        )
        transport = SequenceTransport(
            http_error(429, {"Retry-After": retry_at}),
            FakeResponse(200, {}, b"ok"),
        )
        client = self.make_client(transport, max_retries=1, backoff_base=10.0)
        self.clock.now = 1000.0

        response = client.get(URL)

        self.assertEqual(response.attempts, 2)
        self.assertAlmostEqual(self.clock.sleeps[0], 5.0, places=3)

    def test_429_exhausted_raises_retry_exhausted(self) -> None:
        transport = SequenceTransport(
            http_error(429, {"Retry-After": "1"}),
            http_error(429, {"Retry-After": "1"}),
        )
        client = self.make_client(transport, max_retries=1)

        with self.assertRaises(HttpRetryExhaustedError) as context:
            client.get(URL)

        self.assertEqual(context.exception.status, 429)
        self.assertEqual(self.clock.sleeps, [1.0])
        self.assertEqual(len(transport.calls), 2)

    def test_404_is_not_retried(self) -> None:
        transport = SequenceTransport(http_error(404))
        client = self.make_client(transport, max_retries=4)

        with self.assertRaises(HttpClientError) as context:
            client.get(URL)

        self.assertEqual(context.exception.status, 404)
        self.assertEqual(len(transport.calls), 1)
        self.assertEqual(self.clock.sleeps, [])

    def test_503_retries_then_succeeds(self) -> None:
        transport = SequenceTransport(
            http_error(503),
            FakeResponse(200, {}, b"ok"),
        )
        client = self.make_client(transport, max_retries=2, backoff_base=0.25)

        response = client.get(URL)

        self.assertEqual(response.attempts, 2)
        self.assertEqual(self.clock.sleeps, [0.25])

    def test_content_length_limit_is_enforced(self) -> None:
        transport = SequenceTransport(
            FakeResponse(200, {"Content-Length": "1001"}, b"x")
        )
        client = self.make_client(transport, max_response_bytes=1000)

        with self.assertRaises(HttpResponseTooLargeError):
            client.get(URL)

    def test_body_size_limit_is_enforced_without_content_length(self) -> None:
        transport = SequenceTransport(FakeResponse(200, {}, b"x" * 1001))
        client = self.make_client(transport, max_response_bytes=1000)

        with self.assertRaises(HttpResponseTooLargeError):
            client.get(URL)

    def test_cache_miss_and_hit_are_logged(self) -> None:
        transport = SequenceTransport(FakeResponse(200, {}, b"ok"))
        client = self.make_client(transport)

        with self.assertLogs("voyager_research.http", level="DEBUG") as logs:
            client.get(URL)
            client.get(URL)

        joined = "\n".join(logs.output)
        self.assertIn("cache miss", joined)
        self.assertIn("cache hit", joined)

    def test_retry_is_logged(self) -> None:
        transport = SequenceTransport(
            http_error(503),
            FakeResponse(200, {}, b"ok"),
        )
        client = self.make_client(transport, max_retries=1, backoff_base=0.0)

        with self.assertLogs("voyager_research.http", level="WARNING") as logs:
            client.get(URL)

        self.assertTrue(any("retry" in line.lower() for line in logs.output))

    def test_user_agent_cannot_be_overridden_by_caller(self) -> None:
        transport = SequenceTransport(FakeResponse(200, {}, b"ok"))
        client = self.make_client(transport)

        client.get(URL, headers={"User-Agent": "not-the-approved-agent"})

        request, _ = transport.calls[0]
        self.assertEqual(request.get_header("User-agent"), APPROVED_UA)

    def test_accept_header_participates_in_cache_key(self) -> None:
        transport = SequenceTransport(
            FakeResponse(200, {}, b"json"),
            FakeResponse(200, {}, b"text"),
        )
        client = self.make_client(transport)

        first = client.get(URL, accept="application/json")
        second = client.get(URL, accept="text/plain")

        self.assertEqual(first.body, b"json")
        self.assertEqual(second.body, b"text")
        self.assertEqual(len(transport.calls), 2)

    def test_invalid_url_is_rejected(self) -> None:
        transport = SequenceTransport()
        client = self.make_client(transport)

        with self.assertRaises(ValueError):
            client.get("ftp://example.invalid/data")


class RetryAfterParsingTests(unittest.TestCase):
    def test_numeric_seconds(self) -> None:
        self.assertEqual(parse_retry_after("2"), 2.0)

    def test_http_date(self) -> None:
        value = format_datetime(
            datetime.fromtimestamp(1005, timezone.utc), usegmt=True
        )
        self.assertAlmostEqual(
            parse_retry_after(value, now=1000.0), 5.0, places=3
        )

    def test_invalid_value_returns_none(self) -> None:
        self.assertIsNone(parse_retry_after("not-a-date"))

    def test_negative_numeric_is_clamped_to_zero(self) -> None:
        self.assertEqual(parse_retry_after("-5"), 0.0)


if __name__ == "__main__":
    unittest.main()
