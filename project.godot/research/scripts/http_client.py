"""Reusable, sequential HTTP client for the VOYAGER research pipeline.

R2 scope: transport, timeouts, retries, HTTP 429/Retry-After handling, a
conservative rate limiter, and a separate SQLite HTTP cache.  This module does
not contain Wikidata collectors, SPARQL queries, or entity storage.
"""
from __future__ import annotations

import json
import logging
import socket
import time
import urllib.error
import urllib.request
from dataclasses import dataclass
from datetime import timezone
from email.utils import parsedate_to_datetime
from typing import Any, Callable, Mapping
from urllib.parse import urlparse

from config import collector_cache_path, load_collector_config
from http_cache import (
    CacheEntry,
    HttpCache,
    compute_ttl_seconds,
    make_cache_key,
    normalize_headers,
)
from rate_limiter import RateLimiter

LOGGER = logging.getLogger("voyager_research.http")

DEFAULT_ACCEPT = "application/json"
RETRYABLE_STATUSES = frozenset({408, 425, 429, 500, 502, 503, 504})


class HttpClientError(RuntimeError):
    """Base error for a failed HTTP request."""

    def __init__(
        self,
        message: str,
        *,
        url: str | None = None,
        status: int | None = None,
        body_snippet: str | None = None,
    ) -> None:
        super().__init__(message)
        self.url = url
        self.status = status
        self.body_snippet = body_snippet


class HttpTimeoutError(HttpClientError):
    """Raised when a request times out after all retries."""


class HttpRetryExhaustedError(HttpClientError):
    """Raised when retryable failures outlast the configured retry budget."""


class HttpResponseTooLargeError(HttpClientError):
    """Raised when a response exceeds the configured size limit."""


@dataclass(frozen=True)
class HttpResponse:
    url: str
    status: int
    headers: dict[str, str]
    body: bytes
    from_cache: bool
    attempts: int
    elapsed_seconds: float

    @property
    def text(self) -> str:
        return self.body.decode("utf-8", errors="replace")

    def json(self) -> Any:
        return json.loads(self.body.decode("utf-8"))


def parse_retry_after(value: str, *, now: float | None = None) -> float | None:
    """Parse a Retry-After value (delta-seconds or HTTP-date) into seconds."""
    value = value.strip()
    if not value:
        return None

    try:
        return max(0.0, float(value))
    except ValueError:
        pass

    try:
        retry_at = parsedate_to_datetime(value)
    except (TypeError, ValueError, OverflowError):
        return None
    if retry_at is None:
        return None
    if retry_at.tzinfo is None:
        retry_at = retry_at.replace(tzinfo=timezone.utc)
    current = now if now is not None else time.time()
    return max(0.0, retry_at.timestamp() - current)


def _urllib_transport(request: urllib.request.Request, timeout: float) -> Any:
    return urllib.request.urlopen(request, timeout=timeout)


def _body_snippet(body: bytes, limit: int = 500) -> str:
    return body.decode("utf-8", errors="replace")[:limit]


class HttpClient:
    """A small synchronous HTTP client with caching and retries."""

    def __init__(
        self,
        *,
        user_agent: str,
        cache: HttpCache,
        rate_limiter: RateLimiter,
        timeout_seconds: float = 60.0,
        max_retries: int = 4,
        backoff_base_seconds: float = 2.0,
        backoff_max_seconds: float = 30.0,
        respect_retry_after: bool = True,
        max_response_bytes: int = 5_000_000,
        cache_ttl_seconds: float | None = None,
        logger: logging.Logger | None = None,
        transport: Callable[[urllib.request.Request, float], Any] | None = None,
        sleep: Callable[[float], None] = time.sleep,
        now: Callable[[], float] = time.time,
    ) -> None:
        if not user_agent.strip():
            raise ValueError("user_agent must not be empty")
        if timeout_seconds <= 0:
            raise ValueError("timeout_seconds must be positive")
        if max_retries < 0:
            raise ValueError("max_retries must be non-negative")
        if max_response_bytes <= 0:
            raise ValueError("max_response_bytes must be positive")

        self.user_agent = user_agent
        self.cache = cache
        self.rate_limiter = rate_limiter
        self.timeout_seconds = float(timeout_seconds)
        self.max_retries = int(max_retries)
        self.backoff_base_seconds = float(backoff_base_seconds)
        self.backoff_max_seconds = float(backoff_max_seconds)
        self.respect_retry_after = bool(respect_retry_after)
        self.max_response_bytes = int(max_response_bytes)
        self.cache_ttl_seconds = (
            float(cache_ttl_seconds)
            if cache_ttl_seconds is not None
            else float(cache.default_ttl_seconds)
        )
        self.logger = logger or LOGGER
        self._transport = transport or _urllib_transport
        self._sleep = sleep
        self._now = now

    def get(
        self,
        url: str,
        *,
        headers: Mapping[str, str] | None = None,
        accept: str | None = None,
        use_cache: bool = True,
    ) -> HttpResponse:
        """Perform a GET request and return a normalized response."""
        parsed = urlparse(url)
        if parsed.scheme not in ("http", "https") or not parsed.netloc:
            raise ValueError("only absolute http and https URLs are supported")

        request_headers = self._build_headers(headers, accept)
        accept_value = request_headers["Accept"]
        cache_key = make_cache_key("GET", url, accept_value)

        if use_cache:
            cached = self.cache.get(cache_key)
            if cached is not None:
                self.logger.info("cache hit: %s", url)
                return HttpResponse(
                    url=url,
                    status=cached.status,
                    headers=cached.headers,
                    body=cached.body,
                    from_cache=True,
                    attempts=0,
                    elapsed_seconds=0.0,
                )
            self.logger.debug("cache miss: %s", url)

        request = urllib.request.Request(url, headers=request_headers, method="GET")

        for attempt in range(1, self.max_retries + 2):
            self.rate_limiter.wait()
            started = self._now()

            try:
                response = self._transport(request, self.timeout_seconds)
            except urllib.error.HTTPError as exc:
                status = int(exc.code)
                response_headers = normalize_headers(exc.headers)
                body = self._read_limited(exc, response_headers)
                if status in RETRYABLE_STATUSES:
                    if attempt <= self.max_retries:
                        delay = self._retry_delay(status, response_headers, attempt)
                        self._log_retry(url, attempt, status, delay)
                        self._sleep(delay)
                        continue
                    raise HttpRetryExhaustedError(
                        f"GET {url} returned HTTP {status} after {attempt} attempts",
                        url=url,
                        status=status,
                        body_snippet=_body_snippet(body),
                    ) from exc
                raise HttpClientError(
                    f"GET {url} returned HTTP {status}",
                    url=url,
                    status=status,
                    body_snippet=_body_snippet(body),
                ) from exc
            except (urllib.error.URLError, TimeoutError, socket.timeout, ConnectionError) as exc:
                reason = getattr(exc, "reason", exc)
                is_timeout = isinstance(exc, (TimeoutError, socket.timeout)) or isinstance(
                    reason, (TimeoutError, socket.timeout)
                )
                if attempt <= self.max_retries:
                    delay = self._backoff_delay(attempt)
                    self._log_retry(url, attempt, None, delay, reason=str(exc))
                    self._sleep(delay)
                    continue
                if is_timeout:
                    raise HttpTimeoutError(
                        f"GET {url} timed out after {attempt} attempts",
                        url=url,
                    ) from exc
                raise HttpRetryExhaustedError(
                    f"GET {url} failed after {attempt} attempts: {exc}",
                    url=url,
                ) from exc

            status = getattr(response, "status", None)
            if status is None:
                status = response.getcode()
            status = int(status)
            response_headers = normalize_headers(getattr(response, "headers", {}))
            body = self._read_limited(response, response_headers)
            elapsed = self._now() - started

            if status == 200:
                if use_cache:
                    self._maybe_store(
                        cache_key, url, accept_value, status, response_headers, body
                    )
                self.logger.info(
                    "HTTP GET %s -> %d in %.3fs (attempt %d)",
                    url,
                    status,
                    elapsed,
                    attempt,
                )
                return HttpResponse(
                    url=url,
                    status=status,
                    headers=response_headers,
                    body=body,
                    from_cache=False,
                    attempts=attempt,
                    elapsed_seconds=elapsed,
                )

            if status in RETRYABLE_STATUSES:
                if attempt <= self.max_retries:
                    delay = self._retry_delay(status, response_headers, attempt)
                    self._log_retry(url, attempt, status, delay)
                    self._sleep(delay)
                    continue
                raise HttpRetryExhaustedError(
                    f"GET {url} returned HTTP {status} after {attempt} attempts",
                    url=url,
                    status=status,
                    body_snippet=_body_snippet(body),
                )

            raise HttpClientError(
                f"GET {url} returned HTTP {status}",
                url=url,
                status=status,
                body_snippet=_body_snippet(body),
            )

        raise AssertionError("retry loop exited unexpectedly")

    def get_json(
        self,
        url: str,
        *,
        headers: Mapping[str, str] | None = None,
        accept: str = "application/json",
        use_cache: bool = True,
    ) -> Any:
        return self.get(
            url, headers=headers, accept=accept, use_cache=use_cache
        ).json()

    def close(self) -> None:
        self.cache.close()

    def _build_headers(
        self, headers: Mapping[str, str] | None, accept: str | None
    ) -> dict[str, str]:
        merged = {
            "User-Agent": self.user_agent,
            "Accept": accept or DEFAULT_ACCEPT,
            "Accept-Encoding": "identity",
        }
        if headers:
            merged.update({str(key): str(value) for key, value in headers.items()})
        # The approved User-Agent is authoritative; callers cannot override it.
        merged["User-Agent"] = self.user_agent
        return merged

    def _read_limited(self, response: Any, headers: dict[str, str]) -> bytes:
        try:
            content_length = headers.get("content-length")
            if content_length:
                try:
                    too_large = int(content_length) > self.max_response_bytes
                except ValueError:
                    too_large = False
                if too_large:
                    raise HttpResponseTooLargeError(
                        f"response Content-Length {content_length} exceeds "
                        f"limit {self.max_response_bytes}"
                    )

            try:
                body = response.read(self.max_response_bytes + 1)
            except TypeError:
                body = response.read()
        finally:
            close = getattr(response, "close", None)
            if close is not None:
                close()

        if len(body) > self.max_response_bytes:
            raise HttpResponseTooLargeError(
                f"response body exceeds limit {self.max_response_bytes}"
            )
        return body

    def _maybe_store(
        self,
        cache_key: str,
        url: str,
        accept: str,
        status: int,
        headers: dict[str, str],
        body: bytes,
    ) -> None:
        now = self._now()
        ttl = compute_ttl_seconds(headers, self.cache_ttl_seconds, now=now)
        if ttl is None or ttl <= 0:
            self.logger.debug("not cached (cache-control): %s", url)
            return

        self.cache.set(
            CacheEntry(
                cache_key=cache_key,
                method="GET",
                url=url,
                accept=accept,
                status=status,
                headers=headers,
                body=body,
                created_at=now,
                expires_at=now + ttl,
            )
        )
        self.logger.debug("cached for %.0fs: %s", ttl, url)

    def _retry_delay(
        self, status: int, headers: dict[str, str], attempt: int
    ) -> float:
        if self.respect_retry_after and status in (429, 503):
            retry_after = headers.get("retry-after")
            if retry_after:
                seconds = parse_retry_after(retry_after, now=self._now())
                if seconds is not None:
                    return seconds
        return self._backoff_delay(attempt)

    def _backoff_delay(self, attempt: int) -> float:
        return min(
            self.backoff_base_seconds * (2 ** (attempt - 1)),
            self.backoff_max_seconds,
        )

    def _log_retry(
        self,
        url: str,
        attempt: int,
        status: int | None,
        delay: float,
        *,
        reason: str | None = None,
    ) -> None:
        if status is not None:
            detail = f"status={status}"
        else:
            detail = f"transport-error={reason or 'unknown'}"
        self.logger.warning(
            "HTTP retry %s: %s attempt=%d/%d delay=%.2fs",
            url,
            detail,
            attempt,
            self.max_retries,
            delay,
        )


def build_http_client(
    config: dict[str, Any] | None = None,
    *,
    logger: logging.Logger | None = None,
    transport: Callable[[urllib.request.Request, float], Any] | None = None,
    sleep: Callable[[float], None] = time.sleep,
    now: Callable[[], float] = time.time,
) -> HttpClient:
    """Build a client from ``collector.json`` (or a supplied config mapping)."""
    if config is None:
        config = load_collector_config()

    http = config["http"]
    cache_config = config["cache"]
    cache_ttl_seconds = float(cache_config["ttl_days"]) * 86400.0

    cache = HttpCache(
        collector_cache_path(config),
        default_ttl_seconds=cache_ttl_seconds,
    )
    limiter = RateLimiter(
        float(http.get("min_request_interval_seconds", 1.0))
    )

    return HttpClient(
        user_agent=http["user_agent"],
        cache=cache,
        rate_limiter=limiter,
        timeout_seconds=float(http["timeout_seconds"]),
        max_retries=int(http["max_retries"]),
        backoff_base_seconds=float(http["backoff_base_seconds"]),
        backoff_max_seconds=float(http["backoff_max_seconds"]),
        respect_retry_after=bool(http["respect_retry_after"]),
        max_response_bytes=int(http.get("max_response_bytes", 5_000_000)),
        cache_ttl_seconds=cache_ttl_seconds,
        logger=logger,
        transport=transport,
        sleep=sleep,
        now=now,
    )
