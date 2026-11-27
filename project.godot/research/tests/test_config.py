"""Tests for collector configuration loading and validation."""
from __future__ import annotations

import copy
import json
import sys
import tempfile
import unittest
from pathlib import Path

SCRIPTS_DIR = Path(__file__).resolve().parents[1] / "scripts"
sys.path.insert(0, str(SCRIPTS_DIR))

from config import (  # noqa: E402
    ConfigError,
    PROJECT_ROOT,
    collector_cache_path,
    load_collector_config,
    resolve_project_path,
)

REAL_CONFIG = Path(__file__).resolve().parents[1] / "config" / "collector.json"

BASE_CONFIG = {
    "schema_version": 1,
    "http": {
        "user_agent": "VOYAGER-ResearchBot/0.1 (africajohn67@gmail.com)",
        "timeout_seconds": 60,
        "max_retries": 4,
        "backoff_base_seconds": 2.0,
        "backoff_max_seconds": 30.0,
        "respect_retry_after": True,
        "concurrent_requests": 1,
        "min_request_interval_seconds": 1.0,
        "max_response_bytes": 5_000_000,
    },
    "cache": {"ttl_days": 30, "path": "research/cache/http_cache.sqlite"},
    "collection": {
        "batch_size": 500,
        "raw_storage_strategy": "individual",
        "raw_tarball_threshold": 500,
    },
    "wikidata": {
        "sparql_endpoint": "https://query.wikidata.org/sparql",
        "api_endpoint": "https://www.wikidata.org/w/api.php",
    },
}


class ConfigTests(unittest.TestCase):
    def setUp(self) -> None:
        self.temp_dir = tempfile.TemporaryDirectory()
        self.config_path = Path(self.temp_dir.name) / "collector.json"

    def tearDown(self) -> None:
        self.temp_dir.cleanup()

    def write_config(self, config: dict) -> Path:
        self.config_path.write_text(json.dumps(config), encoding="utf-8")
        return self.config_path

    def test_real_config_is_valid_and_uses_approved_user_agent(self) -> None:
        config = load_collector_config(REAL_CONFIG)

        self.assertEqual(config["schema_version"], 1)
        self.assertEqual(
            config["http"]["user_agent"],
            "VOYAGER-ResearchBot/0.1 (africajohn67@gmail.com)",
        )
        self.assertEqual(config["http"]["concurrent_requests"], 1)
        self.assertEqual(config["http"]["min_request_interval_seconds"], 1.0)
        self.assertEqual(config["http"]["max_response_bytes"], 5_000_000)

    def test_real_cache_path_resolves_under_research(self) -> None:
        config = load_collector_config(REAL_CONFIG)
        cache_path = collector_cache_path(config)

        self.assertEqual(cache_path.name, "http_cache.sqlite")
        self.assertEqual(cache_path.parent.name, "cache")
        self.assertEqual(cache_path.parent.parent.name, "research")

    def test_missing_file_raises_config_error(self) -> None:
        missing = Path(self.temp_dir.name) / "does-not-exist.json"
        with self.assertRaises(ConfigError):
            load_collector_config(missing)

    def test_invalid_json_raises_config_error(self) -> None:
        self.config_path.write_text("{not json", encoding="utf-8")
        with self.assertRaises(ConfigError):
            load_collector_config(self.config_path)

    def test_wrong_schema_version_is_rejected(self) -> None:
        config = copy.deepcopy(BASE_CONFIG)
        config["schema_version"] = 2
        with self.assertRaises(ConfigError):
            load_collector_config(self.write_config(config))

    def test_missing_user_agent_is_rejected(self) -> None:
        config = copy.deepcopy(BASE_CONFIG)
        del config["http"]["user_agent"]
        with self.assertRaises(ConfigError):
            load_collector_config(self.write_config(config))

    def test_parallel_requests_are_rejected_in_r2(self) -> None:
        config = copy.deepcopy(BASE_CONFIG)
        config["http"]["concurrent_requests"] = 2
        with self.assertRaises(ConfigError):
            load_collector_config(self.write_config(config))

    def test_negative_retries_are_rejected(self) -> None:
        config = copy.deepcopy(BASE_CONFIG)
        config["http"]["max_retries"] = -1
        with self.assertRaises(ConfigError):
            load_collector_config(self.write_config(config))

    def test_optional_r2_values_get_defaults(self) -> None:
        config = copy.deepcopy(BASE_CONFIG)
        del config["http"]["min_request_interval_seconds"]
        del config["http"]["max_response_bytes"]

        loaded = load_collector_config(self.write_config(config))

        self.assertEqual(loaded["http"]["min_request_interval_seconds"], 1.0)
        self.assertEqual(loaded["http"]["max_response_bytes"], 5_000_000)

    def test_relative_paths_resolve_against_project_root(self) -> None:
        resolved = resolve_project_path("research/cache/http_cache.sqlite")
        self.assertEqual(
            resolved,
            (PROJECT_ROOT / "research" / "cache" / "http_cache.sqlite").resolve(),
        )


if __name__ == "__main__":
    unittest.main()
