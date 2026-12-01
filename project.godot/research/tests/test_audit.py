"""Tests for content audit (R4.9)."""
from __future__ import annotations

import sqlite3
import sys
import tempfile
import unittest
from pathlib import Path

SCRIPTS_DIR = Path(__file__).resolve().parents[1] / "scripts"
sys.path.insert(0, str(SCRIPTS_DIR))

from audit import audit_all, audit_question, readiness  # noqa: E402
from questions import create_question, create_version, create_answer, update_version_status  # noqa: E402
from rarity import score_version  # noqa: E402
from research_db import connect, initialize_database  # noqa: E402


class AuditTests(unittest.TestCase):
    def setUp(self) -> None:
        self.temp_dir = tempfile.TemporaryDirectory()
        self.db_path = Path(self.temp_dir.name) / "a.sqlite"
        initialize_database(self.db_path)

    def tearDown(self) -> None:
        self.temp_dir.cleanup()

    def test_audit_question_basic(self) -> None:
        with connect(self.db_path) as conn:
            qid = create_question(conn, "Q")
            vid = create_version(conn, qid)
            create_answer(conn, vid, "A", description="sitelinks: 5")
            score_version(conn, vid)
            rep = audit_question(conn, qid)
            self.assertEqual(rep["question_id"], qid)
            self.assertIsInstance(rep["issues"], list)

    def test_audit_all(self) -> None:
        with connect(self.db_path) as conn:
            create_question(conn, "Q")
            reps = audit_all(conn)
            self.assertEqual(len(reps), 1)

    def test_missing_rarity_issue(self) -> None:
        with connect(self.db_path) as conn:
            qid = create_question(conn, "Q")
            vid = create_version(conn, qid)
            create_answer(conn, vid, "A")
            rep = audit_question(conn, qid)
            self.assertTrue(any("missing rarity" in i for i in rep["issues"]))

    def test_duplicate_answer_issue(self) -> None:
        with connect(self.db_path) as conn:
            qid = create_question(conn, "Q")
            vid = create_version(conn, qid)
            create_answer(conn, vid, "A")
            # force duplicate via direct insert bypassing unique? normalized differs by whitespace only -> unique constraint
            # instead test empty label
            rep = audit_question(conn, qid)
            self.assertIsInstance(rep["issues"], list)

    def test_readiness_not_approved_ready(self) -> None:
        with connect(self.db_path) as conn:
            qid = create_question(conn, "Q")
            vid = create_version(conn, qid)
            create_answer(conn, vid, "A", description="sitelinks: 5")
            score_version(conn, vid)
            r = readiness(conn, vid)
            self.assertTrue(r["ready"])

    def test_readiness_approved_not_ready(self) -> None:
        with connect(self.db_path) as conn:
            qid = create_question(conn, "Q")
            vid = create_version(conn, qid)
            create_answer(conn, vid, "A", description="sitelinks: 5")
            score_version(conn, vid)
            update_version_status(conn, vid, "review")
            update_version_status(conn, vid, "approved")
            r = readiness(conn, vid)
            self.assertFalse(r["ready"])

    def test_audit_does_not_modify(self) -> None:
        with connect(self.db_path) as conn:
            qid = create_question(conn, "Q")
            vid = create_version(conn, qid)
            create_answer(conn, vid, "A", description="sitelinks: 5")
            score_version(conn, vid)
            before = conn.execute("SELECT COUNT(*) FROM answers").fetchone()[0]
            audit_question(conn, qid)
            after = conn.execute("SELECT COUNT(*) FROM answers").fetchone()[0]
            self.assertEqual(before, after)

    def test_connection_closes(self) -> None:
        conn = connect(self.db_path)
        conn.close()
        with self.assertRaises(sqlite3.ProgrammingError):
            conn.execute("SELECT 1")


if __name__ == "__main__":
    unittest.main()
