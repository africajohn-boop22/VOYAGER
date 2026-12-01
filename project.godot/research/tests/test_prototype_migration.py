"""Tests for prototype content migration (R4.3)."""
from __future__ import annotations

import sqlite3
import sys
import tempfile
import unittest
from pathlib import Path

SCRIPTS_DIR = Path(__file__).resolve().parents[1] / "scripts"
sys.path.insert(0, str(SCRIPTS_DIR))

from prototype_migration import (  # noqa: E402
    extract_prototype_data,
    migrate,
    dry_run,
)
from research_db import connect, initialize_database  # noqa: E402


class PrototypeMigrationTests(unittest.TestCase):
    def setUp(self) -> None:
        self.temp_dir = tempfile.TemporaryDirectory()
        self.db_path = Path(self.temp_dir.name) / "m.sqlite"
        initialize_database(self.db_path)

    def tearDown(self) -> None:
        self.temp_dir.cleanup()

    def test_extract_data(self) -> None:
        data = extract_prototype_data()
        self.assertEqual(len(data), 17)
        self.assertEqual(sum(len(p["entities"]) for p in data), 811)

    def test_dry_run_no_changes(self) -> None:
        with connect(self.db_path) as conn:
            before = conn.execute("SELECT COUNT(*) FROM questions").fetchone()[0]
            report = dry_run(conn)
            after = conn.execute("SELECT COUNT(*) FROM questions").fetchone()[0]
            self.assertEqual(before, after)
            self.assertEqual(report["dry_run"], True)
            self.assertEqual(report["prompts"], 17)
            self.assertEqual(report["answers"], 811)

    def test_migration_imports(self) -> None:
        with connect(self.db_path) as conn:
            report = migrate(conn, dry_run=False)
            conn.commit()
            self.assertEqual(report["prompts"], 17)
            self.assertEqual(report["answers"], 811)
            qcount = conn.execute("SELECT COUNT(*) FROM questions").fetchone()[0]
            self.assertEqual(qcount, 17)
            acount = conn.execute("SELECT COUNT(*) FROM answers").fetchone()[0]
            self.assertEqual(acount, 811)
            # aliases
            alcount = conn.execute("SELECT COUNT(*) FROM answer_aliases").fetchone()[0]
            self.assertEqual(alcount, 187)

    def test_idempotent(self) -> None:
        with connect(self.db_path) as conn:
            migrate(conn, dry_run=False)
            conn.commit()
            before_q = conn.execute("SELECT COUNT(*) FROM questions").fetchone()[0]
            before_a = conn.execute("SELECT COUNT(*) FROM answers").fetchone()[0]
            report2 = migrate(conn, dry_run=False)
            conn.commit()
            after_q = conn.execute("SELECT COUNT(*) FROM questions").fetchone()[0]
            after_a = conn.execute("SELECT COUNT(*) FROM answers").fetchone()[0]
            self.assertEqual(before_q, after_q)
            self.assertEqual(before_a, after_a)
            self.assertEqual(report2["prompts"], 0)
            self.assertEqual(report2["answers"], 0)

    def test_imported_versions_draft(self) -> None:
        with connect(self.db_path) as conn:
            migrate(conn, dry_run=False)
            conn.commit()
            statuses = [r[0] for r in conn.execute("SELECT DISTINCT status FROM answer_set_versions").fetchall()]
            self.assertEqual(statuses, ["draft"])

    def test_sitelinks_preserved_in_description(self) -> None:
        with connect(self.db_path) as conn:
            migrate(conn, dry_run=False)
            conn.commit()
            row = conn.execute("SELECT description FROM answers WHERE canonical_text='Oxygen'").fetchone()
            self.assertIn("sitelinks", row[0])

    def test_genres_as_categories(self) -> None:
        with connect(self.db_path) as conn:
            migrate(conn, dry_run=False)
            conn.commit()
            cats = [r[0] for r in conn.execute("SELECT name FROM categories").fetchall()]
            self.assertIn("Geography", cats)
            self.assertIn("Science & Nature", cats)


if __name__ == "__main__":
    unittest.main()
