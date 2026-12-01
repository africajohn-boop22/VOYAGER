"""Tests for quality assessment and release (R6.6)."""
from __future__ import annotations

import sqlite3
import sys
import tempfile
import unittest
from pathlib import Path

SCRIPTS_DIR = Path(__file__).resolve().parents[1] / "scripts"
sys.path.insert(0, str(SCRIPTS_DIR))

from quality import (  # noqa: E402
    assess_quality,
    get_scope,
    list_releases,
    release_version,
    set_scope,
    withdraw_release,
)
from questions import create_question, create_version, create_answer, update_version_status  # noqa: E402
from rarity import score_version  # noqa: E402
from research_db import connect, initialize_database  # noqa: E402


class QualityTests(unittest.TestCase):
    def setUp(self) -> None:
        self.temp_dir = tempfile.TemporaryDirectory()
        self.db_path = Path(self.temp_dir.name) / "q.sqlite"
        initialize_database(self.db_path)
        self.out_dir = Path(self.temp_dir.name) / "out"

    def tearDown(self) -> None:
        self.temp_dir.cleanup()

    def _make_approved(self, conn):
        qid = create_question(conn, "Q")
        vid = create_version(conn, qid)
        aid = create_answer(conn, vid, "A", description="sitelinks: 10")
        score_version(conn, vid)
        conn.execute("UPDATE answers SET is_selected_gem = 1 WHERE id = ?", (aid,))
        update_version_status(conn, vid, "review")
        update_version_status(conn, vid, "approved")
        return qid, vid, aid

    def test_assess_quality_clean(self) -> None:
        with connect(self.db_path) as conn:
            qid, vid, aid = self._make_approved(conn)
            q = assess_quality(conn, vid)
            self.assertEqual(q["blockers"], [])
            self.assertEqual(q["completeness"], "complete")

    def test_assess_quality_missing_rarity(self) -> None:
        with connect(self.db_path) as conn:
            qid = create_question(conn, "Q")
            vid = create_version(conn, qid)
            create_answer(conn, vid, "A")
            update_version_status(conn, vid, "review")
            update_version_status(conn, vid, "approved")
            q = assess_quality(conn, vid)
            self.assertTrue(any("missing rarity" in w for w in q["warnings"]))

    def test_scope_set_get(self) -> None:
        with connect(self.db_path) as conn:
            qid = create_question(conn, "Q")
            vid = create_version(conn, qid)
            set_scope(conn, vid, inclusion="elements", exclusion="compounds")
            s = get_scope(conn, vid)
            self.assertEqual(s["inclusion_criteria"], "elements")
            self.assertEqual(s["exclusion_criteria"], "compounds")

    def test_release_requires_approved(self) -> None:
        with connect(self.db_path) as conn:
            qid = create_question(conn, "Q")
            vid = create_version(conn, qid)
            create_answer(conn, vid, "A")
            res = release_version(conn, vid, "v1", str(self.out_dir))
            self.assertFalse(res["ok"])

    def test_release_approved(self) -> None:
        with connect(self.db_path) as conn:
            qid, vid, aid = self._make_approved(conn)
            res = release_version(conn, vid, "v1", str(self.out_dir))
            self.assertTrue(res["ok"])
            self.assertTrue((self.out_dir / "questions.json").exists())
            rels = list_releases(conn, vid)
            self.assertEqual(len(rels), 1)

    def test_withdraw_release(self) -> None:
        with connect(self.db_path) as conn:
            qid, vid, aid = self._make_approved(conn)
            res = release_version(conn, vid, "v1", str(self.out_dir))
            rid = list_releases(conn, vid)[0]["id"]
            self.assertTrue(withdraw_release(conn, rid))
            self.assertFalse(withdraw_release(conn, rid))

    def test_foreign_keys(self) -> None:
        with connect(self.db_path) as conn:
            with self.assertRaises(sqlite3.IntegrityError):
                conn.execute("INSERT INTO answer_set_scope (version_id) VALUES (999)")
                conn.commit()

    def test_connection_closes(self) -> None:
        conn = connect(self.db_path)
        conn.close()
        with self.assertRaises(sqlite3.ProgrammingError):
            conn.execute("SELECT 1")


if __name__ == "__main__":
    unittest.main()
