"""Tests for review management (R6.5)."""
from __future__ import annotations

import sqlite3
import sys
import tempfile
import unittest
from pathlib import Path

SCRIPTS_DIR = Path(__file__).resolve().parents[1] / "scripts"
sys.path.insert(0, str(SCRIPTS_DIR))

from questions import create_question, create_version, create_answer  # noqa: E402
from curation import create_candidate  # noqa: E402
from rarity import score_version  # noqa: E402
from research_db import connect, initialize_database  # noqa: E402
from review import (  # noqa: E402
    answer_set_review,
    build_review_queue,
    list_decisions,
    record_decision,
    review_summary,
)


class ReviewTests(unittest.TestCase):
    def setUp(self) -> None:
        self.temp_dir = tempfile.TemporaryDirectory()
        self.db_path = Path(self.temp_dir.name) / "r.sqlite"
        initialize_database(self.db_path)

    def tearDown(self) -> None:
        self.temp_dir.cleanup()

    def test_record_and_list_decisions(self) -> None:
        with connect(self.db_path) as conn:
            rid = record_decision(conn, "candidate", 1, "approve", reason="ok")
            self.assertIsInstance(rid, int)
            decs = list_decisions(conn, target_type="candidate", target_id=1)
            self.assertEqual(len(decs), 1)
            self.assertEqual(decs[0]["decision"], "approve")

    def test_invalid_decision_rejected(self) -> None:
        with connect(self.db_path) as conn:
            with self.assertRaises(ValueError):
                record_decision(conn, "candidate", 1, "bogus")

    def test_build_review_queue_empty(self) -> None:
        with connect(self.db_path) as conn:
            q = build_review_queue(conn)
            self.assertEqual(q, [])

    def test_candidate_appears_in_queue(self) -> None:
        with connect(self.db_path) as conn:
            qid = create_question(conn, "Q")
            vid = create_version(conn, qid)
            create_candidate(conn, vid, "Earth")
            q = build_review_queue(conn)
            self.assertTrue(any(i["target_type"] == "candidate" for i in q))

    def test_answer_set_review(self) -> None:
        with connect(self.db_path) as conn:
            qid = create_question(conn, "Q")
            vid = create_version(conn, qid)
            aid = create_answer(conn, vid, "A", description="sitelinks: 5")
            score_version(conn, vid)
            r = answer_set_review(conn, vid)
            self.assertEqual(r["completeness"], "complete")
            self.assertTrue(r["ready_for_approval"])

    def test_answer_set_review_incomplete(self) -> None:
        with connect(self.db_path) as conn:
            qid = create_question(conn, "Q")
            vid = create_version(conn, qid)
            create_answer(conn, vid, "A")
            r = answer_set_review(conn, vid)
            self.assertFalse(r["ready_for_approval"])

    def test_review_summary(self) -> None:
        with connect(self.db_path) as conn:
            record_decision(conn, "candidate", 1, "defer", reason="later")
            s = review_summary(conn)
            self.assertEqual(s["decisions_recorded"], 1)
            self.assertEqual(s["by_decision"]["defer"], 1)
            self.assertGreaterEqual(s["queue_size"], 0)

    def test_history_preserved(self) -> None:
        with connect(self.db_path) as conn:
            record_decision(conn, "candidate", 1, "defer", reason="later")
            record_decision(conn, "candidate", 1, "approve", reason="ok")
            decs = list_decisions(conn, target_type="candidate", target_id=1)
            self.assertEqual(len(decs), 2)

    def test_foreign_keys(self) -> None:
        with connect(self.db_path) as conn:
            with self.assertRaises(sqlite3.IntegrityError):
                conn.execute("INSERT INTO review_decisions (target_type, target_id, decision) VALUES (NULL, 1, 'approve')")
                conn.commit()

    def test_connection_closes(self) -> None:
        conn = connect(self.db_path)
        conn.close()
        with self.assertRaises(sqlite3.ProgrammingError):
            conn.execute("SELECT 1")


if __name__ == "__main__":
    unittest.main()
