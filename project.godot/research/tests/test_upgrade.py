"""Tests for controlled database upgrade (R6.9.2.2)."""
from __future__ import annotations

import sqlite3
import sys
import tempfile
import unittest
from pathlib import Path

SCRIPTS_DIR = Path(__file__).resolve().parents[1] / "scripts"
sys.path.insert(0, str(SCRIPTS_DIR))

from research_db import (  # noqa: E402
    connect,
    initialize_database,
    upgrade_database,
    current_schema_version,
)


class UpgradeTests(unittest.TestCase):
    def setUp(self) -> None:
        self.temp_dir = tempfile.TemporaryDirectory()
        self.db_path = Path(self.temp_dir.name) / "u.sqlite"
        # Never write backups into the active research database directory.
        self.backup_dir = Path(self.temp_dir.name) / "backups"

    def tearDown(self) -> None:
        self.temp_dir.cleanup()

    def _make_v6(self) -> Path:
        # Build a v6-equivalent db by applying migrations 1-6
        from research_db import MIGRATIONS
        migs = [m for m in MIGRATIONS if m.version <= 6]
        initialize_database(self.db_path, migrations=migs)
        return self.db_path

    def test_fresh_database_no_upgrade_needed(self) -> None:
        initialize_database(self.db_path)
        rep = upgrade_database(self.db_path, backup_dir=self.backup_dir)
        self.assertTrue(rep["ok"])
        self.assertFalse(rep["upgraded"])
        self.assertEqual(rep["message"], "no pending migrations")

    def test_upgrade_v6_to_latest(self) -> None:
        self._make_v6()
        # insert a question to verify preservation
        with connect(self.db_path) as conn:
            conn.execute("INSERT INTO questions (prompt) VALUES ('Q')")
            conn.commit()
            before = conn.execute("SELECT COUNT(*) FROM questions").fetchone()[0]
        rep = upgrade_database(self.db_path, backup_dir=self.backup_dir)
        self.assertTrue(rep["ok"])
        self.assertTrue(rep["upgraded"])
        self.assertGreater(rep["post_version"], 6)
        with connect(self.db_path) as conn:
            after = conn.execute("SELECT COUNT(*) FROM questions").fetchone()[0]
            self.assertEqual(before, after)
            # new tables exist
            tables = {r[0] for r in conn.execute("SELECT name FROM sqlite_master WHERE type='table'").fetchall()}
            self.assertIn("answer_set_scope", tables)
            self.assertIn("source_candidates", tables)

    def test_backup_created_and_validated(self) -> None:
        self._make_v6()
        rep = upgrade_database(self.db_path, backup_dir=self.backup_dir)
        self.assertTrue(rep["ok"])
        backup = Path(rep["backup_path"])
        self.assertTrue(backup.exists())
        # validate backup
        bconn = connect(backup)
        try:
            self.assertEqual(bconn.execute("PRAGMA integrity_check").fetchone()[0], "ok")
            self.assertEqual(current_schema_version(bconn), 6)
        finally:
            bconn.close()

    def test_backup_not_overwritten(self) -> None:
        self._make_v6()
        rep1 = upgrade_database(self.db_path, backup_dir=self.backup_dir)
        # After upgrade, no pending migrations, so no new backup
        rep2 = upgrade_database(self.db_path, backup_dir=self.backup_dir)
        self.assertFalse(rep2.get("upgraded", False))
        self.assertNotIn("backup_path", rep2)

    def test_idempotent_upgrade(self) -> None:
        self._make_v6()
        upgrade_database(self.db_path, backup_dir=self.backup_dir)
        rep2 = upgrade_database(self.db_path, backup_dir=self.backup_dir)
        self.assertTrue(rep2["ok"])
        self.assertFalse(rep2["upgraded"])
        self.assertEqual(rep2["message"], "no pending migrations")

    def test_integrity_failure_blocks_upgrade(self) -> None:
        # Create a corrupt db by writing garbage
        self.db_path.write_bytes(b"not a database")
        rep = upgrade_database(self.db_path, backup_dir=self.backup_dir)
        self.assertFalse(rep["ok"])

    def test_foreign_key_violation_blocks(self) -> None:
        self._make_v6()
        with connect(self.db_path) as conn:
            # disable FK to insert bad row
            conn.execute("PRAGMA foreign_keys = OFF")
            conn.execute("INSERT INTO answers (version_id, canonical_text, normalized_text) VALUES (999, 'x', 'x')")
            conn.commit()
        rep = upgrade_database(self.db_path, backup_dir=self.backup_dir)
        self.assertFalse(rep["ok"])
        self.assertIn("foreign key", rep.get("error", "").lower())

    def test_connection_closes(self) -> None:
        conn = connect(self.db_path) if self.db_path.exists() else None
        if conn:
            conn.close()
            with self.assertRaises(sqlite3.ProgrammingError):
                conn.execute("SELECT 1")


if __name__ == "__main__":
    unittest.main()
