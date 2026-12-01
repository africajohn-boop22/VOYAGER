"""Configuration loading and validation for the VOYAGER research pipeline.

R2 uses the existing ``research/config/collector.json`` file.  This module keeps
validation in one place so the HTTP client, cache and future collectors all read
the same values.
"""
from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from paths import CONFIG_DIR, RESEARCH_ROOT

DEFAULT_CONFIG_PATH = CONFIG_DIR / "collector.json"
PROJECT_ROOT = RESEARCH_ROOT.parent


class ConfigError(ValueError):
    """Raised when a configuration file is missing or invalid."""


def _require(mapping: dict[str, Any], key: str, where: str) -> Any:
    if key not in mapping:
        raise ConfigError(f"{where}: missing required key '{key}'")
    return mapping[key]


def resolve_project_path(value: str | Path, base: Path = PROJECT_ROOT) -> Path:
    """Resolve a configured path relative to the Godot project root."""
    path = Path(value)
    if path.is_absolute():
        return path
    return (base / path).resolve()


def load_collector_config(path: str | Path | None = None) -> dict[str, Any]:
    """Load and validate ``collector.json``.

    Defaults for the R2 additions (``min_request_interval_seconds`` and
    ``max_response_bytes``) are applied when older configuration files omit
    them, so the loader stays backward compatible.
    """
    config_path = Path(path) if path is not None else DEFAULT_CONFIG_PATH
    try:
        with config_path.open("r", encoding="utf-8") as handle:
            config = json.load(handle)
    except FileNotFoundError as exc:
        raise ConfigError(f"collector config not found: {config_path}") from exc
    except json.JSONDecodeError as exc:
        raise ConfigError(
            f"collector config is not valid JSON: {config_path}: {exc}"
        ) from exc

    if not isinstance(config, dict):
        raise ConfigError("collector config root must be a JSON object")
    if config.get("schema_version") != 1:
        raise ConfigError("collector config schema_version must be 1")

    http = _require(config, "http", "collector config")
    cache = _require(config, "cache", "collector config")
    if not isinstance(http, dict):
        raise ConfigError("collector config 'http' must be an object")
    if not isinstance(cache, dict):
        raise ConfigError("collector config 'cache' must be an object")

    user_agent = _require(http, "user_agent", "http")
    if not isinstance(user_agent, str) or not user_agent.strip():
        raise ConfigError("http.user_agent must be a non-empty string")

    timeout = _require(http, "timeout_seconds", "http")
    if not isinstance(timeout, (int, float)) or timeout <= 0:
        raise ConfigError("http.timeout_seconds must be a positive number")

    max_retries = _require(http, "max_retries", "http")
    if not isinstance(max_retries, int) or max_retries < 0:
        raise ConfigError("http.max_retries must be a non-negative integer")

    backoff_base = _require(http, "backoff_base_seconds", "http")
    backoff_max = _require(http, "backoff_max_seconds", "http")
    for name, value in (
        ("backoff_base_seconds", backoff_base),
        ("backoff_max_seconds", backoff_max),
    ):
        if not isinstance(value, (int, float)) or value < 0:
            raise ConfigError(f"http.{name} must be a non-negative number")
    if backoff_max < backoff_base:
        raise ConfigError(
            "http.backoff_max_seconds must be greater than or equal to "
            "http.backoff_base_seconds"
        )

    respect_retry_after = http.get("respect_retry_after", True)
    if not isinstance(respect_retry_after, bool):
        raise ConfigError("http.respect_retry_after must be a boolean")

    concurrent = http.get("concurrent_requests", 1)
    if concurrent != 1:
        raise ConfigError(
            "http.concurrent_requests must be 1 in R2; the client is sequential"
        )

    min_interval = http.get("min_request_interval_seconds", 1.0)
    if not isinstance(min_interval, (int, float)) or min_interval < 0:
        raise ConfigError(
            "http.min_request_interval_seconds must be a non-negative number"
        )

    max_response_bytes = http.get("max_response_bytes", 5_000_000)
    if not isinstance(max_response_bytes, int) or max_response_bytes <= 0:
        raise ConfigError("http.max_response_bytes must be a positive integer")

    ttl_days = _require(cache, "ttl_days", "cache")
    if not isinstance(ttl_days, (int, float)) or ttl_days < 0:
        raise ConfigError("cache.ttl_days must be a non-negative number")

    cache_path = _require(cache, "path", "cache")
    if not isinstance(cache_path, str) or not cache_path.strip():
        raise ConfigError("cache.path must be a non-empty string")

    # Canonical research database (R3.1). Optional so older configs keep working;
    # a default path is applied below.
    database = config.get("database")
    if database is None:
        database = {}
        config["database"] = database
    if not isinstance(database, dict):
        raise ConfigError("collector config 'database' must be an object")
    db_path = database.get("path", "research/database/research.sqlite")
    if not isinstance(db_path, str) or not db_path.strip():
        raise ConfigError("database.path must be a non-empty string")
    database.setdefault("path", db_path)

    # Normalize optional R2 values so consumers do not repeat defaults.
    http.setdefault("min_request_interval_seconds", min_interval)
    http.setdefault("max_response_bytes", max_response_bytes)
    http.setdefault("concurrent_requests", 1)
    http.setdefault("respect_retry_after", True)
    return config


def collector_cache_path(config: dict[str, Any]) -> Path:
    """Return the absolute path of the HTTP cache configured for the client."""
    return resolve_project_path(config["cache"]["path"])


def collector_database_path(config: dict[str, Any]) -> Path:
    """Return the absolute path of the canonical research database."""
    return resolve_project_path(config["database"]["path"])
