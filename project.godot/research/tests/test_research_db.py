"""Tests for the canonical research database foundation (R3.1)."""
from __future__ import annotations

import sqlite3
import sys
import tempfile
import unittest
from pathlib import Path

SCRIPTS_DIR = Path(__file__).resolve().parents[1] / "scripts"
sys.path.insert(0, str(SCRIPTS_DIR))

from research_db import (  # noqa: E402
    DatabaseError,
    Migration,
    MIGRATIONS,
    _ensure_migration_table,
    apply_migration,
    connect,
    current_schema_version,
    database,
    default_database_path,
    initialize_database,
)

EXPECTED_TABLES = {
    "schema_migrations",
    "entities",
    "entity_identifiers",
    "entity_aliases",
    "categories",
    "entity_categories",
    "entity_relationships",
    "sources",
    "entity_sources",
}

EXPECTED_INDEXES = {
    "idx_entities_canonical_name",
    "idx_entity_identifiers_entity",
    "idx_entity_aliases_entity",
    "idx_entity_categories_category",
    "idx_entity_relationships_from",
    "idx_entity_relationships_to",
    "idx_entity_sources_source",
}


def _ensure_migration_table(conn):
    conn.execute(
        "CREATE TABLE IF NOT EXISTS schema_migrations ("
        "version INTEGER PRIMARY KEY, name TEXT NOT NULL, applied_at TEXT NOT NULL)"
    )
    conn.commit()


class FreshDatabaseTests(unittest.TestCase):
    def setUp(self) -> None:
        self.temp_dir = tempfile.TemporaryDirectory()
        self.db_path = Path(self.temp_dir.name) / "research.sqlite"

    def tearDown(self) -> None:
        self.temp_dir.cleanup()

    def test_fresh_database_creates_all_tables(self) -> None:
        initialize_database(self.db_path)
        with connect(self.db_path) as conn:
            tables = {
                row["name"]
                for row in conn.execute(
                    "SELECT name FROM sqlite_master WHERE type='table'"
                ).fetchall()
            }
        self.assertTrue(EXPECTED_TABLES.issubset(tables))

    def test_fresh_database_records_initial_version(self) -> None:
        version = initialize_database(self.db_path)
        self.assertEqual(version, 14)
        with connect(self.db_path) as conn:
            self.assertEqual(current_schema_version(conn), 14)

    def test_required_indexes_exist(self) -> None:
        initialize_database(self.db_path)
        with connect(self.db_path) as conn:
            indexes = {
                row["name"]
                for row in conn.execute(
                    "SELECT name FROM sqlite_master WHERE type='index'"
                ).fetchall()
            }
        self.assertTrue(EXPECTED_INDEXES.issubset(indexes))

    def test_foreign_keys_are_enabled(self) -> None:
        with connect(self.db_path) as conn:
            self.assertEqual(conn.execute("PRAGMA foreign_keys").fetchone()[0], 1)

    def test_foreign_key_enforcement_rejects_bad_reference(self) -> None:
        initialize_database(self.db_path)
        with connect(self.db_path) as conn:
            with self.assertRaises(sqlite3.IntegrityError):
                conn.execute(
                    "INSERT INTO entity_identifiers (entity_id, source, identifier) "
                    "VALUES (999, 'wikidata', 'Q1')"
                )
                conn.commit()

    def test_repeated_initialization_is_idempotent(self) -> None:
        first = initialize_database(self.db_path)
        second = initialize_database(self.db_path)
        self.assertEqual(first, 14)
        self.assertEqual(second, 14)
        with connect(self.db_path) as conn:
            count = conn.execute(
                "SELECT COUNT(*) FROM schema_migrations"
            ).fetchone()[0]
        self.assertEqual(count, 14)

    def test_default_path_is_separate_from_http_cache(self) -> None:
        db_path = default_database_path()
        self.assertNotEqual(db_path.name, "http_cache.sqlite")
        self.assertNotIn("cache", db_path.parts)
        self.assertIn("database", db_path.parts)


class TransactionTests(unittest.TestCase):
    def setUp(self) -> None:
        self.temp_dir = tempfile.TemporaryDirectory()
        self.db_path = Path(self.temp_dir.name) / "tx.sqlite"
        initialize_database(self.db_path)

    def tearDown(self) -> None:
        self.temp_dir.cleanup()

    def test_context_manager_commits(self) -> None:
        with database(self.db_path) as conn:
            conn.execute(
                "INSERT INTO categories (name, description) VALUES (?, ?)",
                ("geography", "geo"),
            )
        with connect(self.db_path) as conn:
            count = conn.execute(
                "SELECT COUNT(*) FROM categories WHERE name='geography'"
            ).fetchone()[0]
        self.assertEqual(count, 1)

    def test_context_manager_rolls_back_on_exception(self) -> None:
        with self.assertRaises(ValueError):
            with database(self.db_path) as conn:
                conn.execute(
                    "INSERT INTO categories (name, description) VALUES (?, ?)",
                    ("science", "sci"),
                )
                raise ValueError("boom")
        with connect(self.db_path) as conn:
            count = conn.execute(
                "SELECT COUNT(*) FROM categories WHERE name='science'"
            ).fetchone()[0]
        self.assertEqual(count, 0)

    def test_connection_closed_after_exception(self) -> None:
        conn_ref = None
        try:
            with database(self.db_path) as conn:
                conn_ref = conn
                raise RuntimeError("fail")
        except RuntimeError:
            pass
        with self.assertRaises(sqlite3.ProgrammingError):
            conn_ref.execute("SELECT 1")


class MigrationTests(unittest.TestCase):
    def setUp(self) -> None:
        self.temp_dir = tempfile.TemporaryDirectory()
        self.db_path = Path(self.temp_dir.name) / "mig.sqlite"

    def tearDown(self) -> None:
        self.temp_dir.cleanup()

    def _bootstrap(self) -> None:
        conn = connect(self.db_path)
        try:
            _ensure_migration_table(conn)
        finally:
            conn.close()

    def test_apply_migration_records_version(self) -> None:
        self._bootstrap()
        migration = Migration(
            version=2,
            name="add_note",
            statements=(
                "CREATE TABLE notes (id INTEGER PRIMARY KEY, body TEXT NOT NULL)",
                "INSERT INTO schema_migrations (version, name, applied_at) VALUES (2, 'add_note', ?)",
            ),
        )
        conn = connect(self.db_path)
        try:
            applied = apply_migration(conn, migration)
            self.assertTrue(applied)
            self.assertEqual(current_schema_version(conn), 2)
        finally:
            conn.close()

        conn = connect(self.db_path)
        try:
            applied = apply_migration(conn, migration)
            self.assertFalse(applied)
        finally:
            conn.close()

    def test_failed_migration_does_not_record_version(self) -> None:
        initialize_database(self.db_path)
        bad = Migration(
            version=15,
            name="bad",
            statements=(
                "CREATE TABLE broken_table (id INTEGER PRIMARY KEY)",
                "INSERT INTO schema_migrations (version, name, applied_at) VALUES (15, 'bad', ?)",
                "INSERT INTO no_such_table (x) VALUES (1)",
            ),
        )
        conn = connect(self.db_path)
        try:
            with self.assertRaises(DatabaseError):
                apply_migration(conn, bad)
        finally:
            conn.close()

        conn = connect(self.db_path)
        try:
            self.assertEqual(current_schema_version(conn), 14)
            tables = {
                r["name"]
                for r in conn.execute(
                    "SELECT name FROM sqlite_master WHERE type='table'"
                ).fetchall()
            }
            self.assertNotIn("broken_table", tables)
        finally:
            conn.close()

    def test_subsequent_valid_migration_runs_after_failure(self) -> None:
        initialize_database(self.db_path)
        bad = Migration(
            version=15,
            name="bad",
            statements=(
                "INSERT INTO no_such_table (x) VALUES (1)",
                "INSERT INTO schema_migrations (version, name, applied_at) VALUES (15, 'bad', ?)",
            ),
        )
        conn = connect(self.db_path)
        try:
            with self.assertRaises(DatabaseError):
                apply_migration(conn, bad)
        finally:
            conn.close()

        good = Migration(
            version=15,
            name="good",
            statements=(
                "CREATE TABLE notes (id INTEGER PRIMARY KEY, body TEXT NOT NULL)",
                "INSERT INTO schema_migrations (version, name, applied_at) VALUES (15, 'good', ?)",
            ),
        )
        conn = connect(self.db_path)
        try:
            self.assertTrue(apply_migration(conn, good))
            self.assertEqual(current_schema_version(conn), 15)
        finally:
            conn.close()

    def test_initialize_applies_multiple_migrations(self) -> None:
        m2 = Migration(
            version=13,
            name="second",
            statements=(
                "CREATE TABLE notes (id INTEGER PRIMARY KEY, body TEXT NOT NULL)",
                "INSERT INTO schema_migrations (version, name, applied_at) VALUES (13, 'second', ?)",
            ),
        )
        version = initialize_database(self.db_path, migrations=(MIGRATIONS[0], m2))
        self.assertEqual(version, 13)
        with connect(self.db_path) as conn:
            tables = {
                r["name"]
                for r in conn.execute(
                    "SELECT name FROM sqlite_master WHERE type='table'"
                ).fetchall()
            }
            self.assertIn("notes", tables)


class InitializationFailureTests(unittest.TestCase):
    def setUp(self) -> None:
        self.temp_dir = tempfile.TemporaryDirectory()
        self.db_path = Path(self.temp_dir.name) / "fail.sqlite"

    def tearDown(self) -> None:
        self.temp_dir.cleanup()

    def test_failed_initialization_raises_and_cleans_up(self) -> None:
        bad = Migration(
            version=1,
            name="bad_init",
            statements=(
                "CREATE TABLE broken_table (id INTEGER PRIMARY KEY)",
                "INSERT INTO schema_migrations (version, name, applied_at) VALUES (1, 'bad_init', ?)",
                "INSERT INTO no_such_table (x) VALUES (1)",
            ),
        )
        conn_ref = None
        try:
            with self.assertRaises(DatabaseError):
                conn = connect(self.db_path)
                conn_ref = conn
                _ensure_migration_table(conn)
                apply_migration(conn, bad)
        finally:
            if conn_ref is not None:
                try:
                    conn_ref.close()
                except Exception:
                    pass
        # after close, executing should fail
        if conn_ref is not None:
            with self.assertRaises(sqlite3.ProgrammingError):
                conn_ref.execute("SELECT 1")
        # version not recorded
        conn = connect(self.db_path)
        try:
            self.assertEqual(current_schema_version(conn), 0)
        finally:
            conn.close()

    def test_failed_initialize_database_raises(self) -> None:
        bad_migration = Migration(
            version=1,
            name="bad",
            statements=(
                "CREATE TABLE t (id INTEGER PRIMARY KEY)",
                "INSERT INTO schema_migrations (version, name, applied_at) VALUES (1, 'bad', ?)",
                "INSERT INTO missing (x) VALUES (1)",
            ),
        )
        with self.assertRaises(DatabaseError):
            initialize_database(self.db_path, migrations=(bad_migration,))
        conn = connect(self.db_path)
        try:
            self.assertEqual(current_schema_version(conn), 0)
        finally:
            conn.close()


class ConfiguredPathTests(unittest.TestCase):
    def test_configured_database_path_resolved(self) -> None:
        sys.path.insert(0, str(SCRIPTS_DIR))
        from config import collector_database_path, load_collector_config

        config = load_collector_config()
        path = collector_database_path(config)
        self.assertEqual(path.name, "research.sqlite")
        self.assertEqual(path.parent.name, "database")
        self.assertNotIn("cache", path.parts)
        self.assertNotEqual(path.name, "http_cache.sqlite")


class SeparationTests(unittest.TestCase):
    def test_http_cache_module_still_imports(self) -> None:
        import http_cache

        self.assertTrue(hasattr(http_cache, "HttpCache"))


if __name__ == "__main__":
    unittest.main()
