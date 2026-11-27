"""SQLite-backed HTTP response cache for the VOYAGER research pipeline.

This cache is deliberately separate from the future canonical entity database
(R3).  It stores raw HTTP responses so repeated research queries can be served
locally without contacting Wikidata again.
"""
from __future__ import annotations

import hashlib
import json
import sqlite3
import time
from dataclasses import dataclass
from datetime import timezone
from email.utils import parsedate_to_datetime
from pathlib import Path
from typing import Any, Callable, Mapping


def make_cache_key(method: str, url: str, accept: str | None = None) -> str:
    """Build a stable cache key from the request method, URL and Accept header."""
    payload = f"{method.upper()}\n{url}\n{accept or ''}".encode("utf-8")
    return hashlib.sha256(payload).hexdigest()


def normalize_headers(headers: Mapping[str, Any] | None) -> dict[str, str]:
    """Lower-case header names so callers can look them up reliably."""
    if not headers:
        return {}
    return {str(key).lower(): str(value) for key, value in headers.items()}


def parse_cache_control(value: str) -> dict[str, str | None]:
    """Parse a Cache-Control header into a lower-case directive dictionary."""
    directives: dict[str, str | None] = {}
    for part in value.split(","):
        part = part.strip()
        if not part:
            continue
        if "=" in part:
            name, raw_value = part.split("=", 1)
            directives[name.strip().lower()] = raw_value.strip().strip('"')
        else:
            directives[part.lower()] = None
    return directives


def compute_ttl_seconds(
    headers: Mapping[str, Any] | None,
    default_ttl_seconds: float,
    *,
    now: float | None = None,
) -> float | None:
    """Return a cache lifetime in seconds, or ``None`` when not cacheable.

    The configured TTL acts as an upper bound.  ``Cache-Control: no-store`` and
    ``no-cache`` are treated as non-cacheable because R2 does not implement
    conditional revalidation.  ``max-age``, ``Expires`` and ``Age`` are honored.
    """
    normalized = normalize_headers(headers)
    directives = parse_cache_control(normalized.get("cache-control", ""))

    if "no-store" in directives or "no-cache" in directives:
        return None

    ttl = float(default_ttl_seconds)

    if "max-age" in directives:
        try:
            max_age = max(0.0, float(directives["max-age"] or "0"))
        except ValueError:
            max_age = 0.0
        ttl = min(ttl, max_age)

    expires = normalized.get("expires")
    if expires:
        try:
            expires_at = parsedate_to_datetime(expires)
            if expires_at is not None:
                if expires_at.tzinfo is None:
                    expires_at = expires_at.replace(tzinfo=timezone.utc)
                current = now if now is not None else time.time()
                ttl = min(ttl, max(0.0, expires_at.timestamp() - current))
        except (TypeError, ValueError, OverflowError):
            pass

    age = normalized.get("age")
    if age:
        try:
            ttl = max(0.0, ttl - max(0.0, float(age)))
        except ValueError:
            pass

    if ttl <= 0:
        return None
    return ttl


@dataclass(frozen=True)
class CacheEntry:
    cache_key: str
    method: str
    url: str
    accept: str | None
    status: int
    headers: dict[str, str]
    body: bytes
    created_at: float
    expires_at: float


class HttpCache:
    """A small SQLite cache with explicit freshness checks."""

    def __init__(
        self,
        path: str | Path,
        default_ttl_seconds: float,
        *,
        time_fn: Callable[[], float] = time.time,
    ) -> None:
        self.path = Path(path)
        self.default_ttl_seconds = float(default_ttl_seconds)
        self._time = time_fn

        if str(self.path) != ":memory:":
            self.path.parent.mkdir(parents=True, exist_ok=True)

        self._conn = sqlite3.connect(str(self.path))
        self._conn.row_factory = sqlite3.Row
        self._conn.execute("PRAGMA journal_mode=WAL")
        self._conn.execute(
            """
            CREATE TABLE IF NOT EXISTS http_cache (
                cache_key TEXT PRIMARY KEY,
                method TEXT NOT NULL,
                url TEXT NOT NULL,
                accept TEXT,
                status INTEGER NOT NULL,
                headers TEXT NOT NULL,
                body BLOB NOT NULL,
                created_at REAL NOT NULL,
                expires_at REAL NOT NULL
            )
            """
        )
        self._conn.execute(
            "CREATE INDEX IF NOT EXISTS idx_http_cache_expires "
            "ON http_cache (expires_at)"
        )
        self._conn.commit()

    def get(self, cache_key: str, *, allow_stale: bool = False) -> CacheEntry | None:
        row = self._conn.execute(
            "SELECT * FROM http_cache WHERE cache_key = ?", (cache_key,)
        ).fetchone()
        if row is None:
            return None

        entry = CacheEntry(
            cache_key=row["cache_key"],
            method=row["method"],
            url=row["url"],
            accept=row["accept"],
            status=row["status"],
            headers=json.loads(row["headers"]),
            body=row["body"],
            created_at=row["created_at"],
            expires_at=row["expires_at"],
        )
        if not allow_stale and entry.expires_at <= self._time():
            return None
        return entry

    def set(self, entry: CacheEntry) -> None:
        self._conn.execute(
            """
            INSERT OR REPLACE INTO http_cache (
                cache_key, method, url, accept, status, headers, body,
                created_at, expires_at
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                entry.cache_key,
                entry.method,
                entry.url,
                entry.accept,
                entry.status,
                json.dumps(entry.headers, sort_keys=True),
                entry.body,
                entry.created_at,
                entry.expires_at,
            ),
        )
        self._conn.commit()

    def delete(self, cache_key: str) -> None:
        self._conn.execute("DELETE FROM http_cache WHERE cache_key = ?", (cache_key,))
        self._conn.commit()

    def clear(self) -> None:
        self._conn.execute("DELETE FROM http_cache")
        self._conn.commit()

    def purge_expired(self, *, now: float | None = None) -> int:
        current = self._time() if now is None else now
        cursor = self._conn.execute(
            "DELETE FROM http_cache WHERE expires_at <= ?", (current,)
        )
        self._conn.commit()
        return cursor.rowcount

    def stats(self) -> dict[str, int]:
        current = self._time()
        total = self._conn.execute("SELECT COUNT(*) FROM http_cache").fetchone()[0]
        expired = self._conn.execute(
            "SELECT COUNT(*) FROM http_cache WHERE expires_at <= ?", (current,)
        ).fetchone()[0]
        return {"entries": int(total), "expired": int(expired)}

    def close(self) -> None:
        self._conn.close()

    def __enter__(self) -> "HttpCache":
        return self

    def __exit__(self, exc_type: object, exc: object, tb: object) -> None:
        self.close()
