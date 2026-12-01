"""Tests for candidate review and curation (R4.5)."""
from __future__ import annotations

import sqlite3
import sys
import tempfile
import unittest
from pathlib import Path

SCRIPTS_DIR = Path(__file__).resolve().parents[1] / "scripts"
sys.path.insert(0, str(SCRIPTS_DIR))

from curation import (  # noqa: E402
    CandidateConflictError,
    CandidateNotFoundError,
    InvalidTransitionError,
    accept_candidate,
    create_candidate,
    defer_candidate,
    get_candidate,
    list_candidates,
    reject_candidate,
    revisit_candidate,
)
from questions import (  # noqa: E402
    create_question,
    create_version,
    list_answers,
    update_version_status,
)
from research_db import connect, initialize_database  # noqa: E402
from sources import create_source  # noqa: E402


class CurationTests(unittest.TestCase):
    def setUp(self) -> None:
        self.temp_dir = tempfile.TemporaryDirectory()
        self.db_path = Path(self.temp_dir.name) / "c.sqlite"
        initialize_database(self.db_path)

    def tearDown(self) -> None:
        self.temp_dir.cleanup()

    def _setup_version(self, conn):
        qid = create_question(conn, "Q")
        vid = create_version(conn, qid)
        return qid, vid

    def test_create_candidate(self) -> None:
        with connect(self.db_path) as conn:
            qid, vid = self._setup_version(conn)
            cid = create_candidate(conn, vid, "Earth", qid="Q2", aliases=["Terra"])
            c = get_candidate(conn, cid)
            self.assertEqual(c["label"], "Earth")
            self.assertEqual(c["status"], "pending")
            self.assertEqual(c["aliases"], ["Terra"])

    def test_empty_label_rejected(self) -> None:
        with connect(self.db_path) as conn:
            qid, vid = self._setup_version(conn)
            with self.assertRaises(ValueError):
                create_candidate(conn, vid, "   ")

    def test_idempotent_pending(self) -> None:
        with connect(self.db_path) as conn:
            qid, vid = self._setup_version(conn)
            c1 = create_candidate(conn, vid, "Earth")
            c2 = create_candidate(conn, vid, "  earth  ")
            self.assertEqual(c1, c2)
            self.assertEqual(len(list_candidates(conn, version_id=vid)), 1)

    def test_list_filter_status(self) -> None:
        with connect(self.db_path) as conn:
            qid, vid = self._setup_version(conn)
            cid = create_candidate(conn, vid, "Earth")
            reject_candidate(conn, cid, "no")
            self.assertEqual(len(list_candidates(conn, version_id=vid, status="pending")), 0)
            self.assertEqual(len(list_candidates(conn, version_id=vid, status="rejected")), 1)

    def test_reject_and_defer_transitions(self) -> None:
        with connect(self.db_path) as conn:
            qid, vid = self._setup_version(conn)
            cid = create_candidate(conn, vid, "Earth")
            self.assertTrue(reject_candidate(conn, cid, "no"))
            with self.assertRaises(InvalidTransitionError):
                reject_candidate(conn, cid)

    def test_defer_and_revisit(self) -> None:
        with connect(self.db_path) as conn:
            qid, vid = self._setup_version(conn)
            cid = create_candidate(conn, vid, "Earth")
            defer_candidate(conn, cid, "later")
            self.assertEqual(get_candidate(conn, cid)["status"], "deferred")
            revisit_candidate(conn, cid)
            self.assertEqual(get_candidate(conn, cid)["status"], "pending")

    def test_accept_creates_answer(self) -> None:
        with connect(self.db_path) as conn:
            qid, vid = self._setup_version(conn)
            sid = create_source(conn, "Src")
            cid = create_candidate(conn, vid, "Earth", qid="Q1", aliases=["Terra"], source_ids=[sid])
            aid = accept_candidate(conn, cid)
            self.assertIsInstance(aid, int)
            answers = list_answers(conn, vid)
            self.assertEqual(len(answers), 1)
            self.assertEqual(answers[0]["canonical_text"], "Earth")
            # alias preserved
            from questions import get_aliases

            aliases = get_aliases(conn, aid)
            self.assertEqual(len(aliases), 1)
            # provenance preserved
            srcs = conn.execute("SELECT COUNT(*) FROM answer_sources WHERE answer_id = ?", (aid,)).fetchone()[0]
            self.assertEqual(srcs, 1)
            # candidate status
            c = get_candidate(conn, cid)
            self.assertEqual(c["status"], "accepted")
            self.assertEqual(c["accepted_answer_id"], aid)

    def test_accept_immutable_version_rejected(self) -> None:
        with connect(self.db_path) as conn:
            qid, vid = self._setup_version(conn)
            cid = create_candidate(conn, vid, "Earth")
            update_version_status(conn, vid, "review")
            update_version_status(conn, vid, "approved")
            with self.assertRaises(Exception):
                accept_candidate(conn, cid)

    def test_accept_duplicate_label_conflict(self) -> None:
        with connect(self.db_path) as conn:
            qid, vid = self._setup_version(conn)
            from questions import create_answer

            create_answer(conn, vid, "Earth")
            cid = create_candidate(conn, vid, "Earth")
            with self.assertRaises(Exception):
                accept_candidate(conn, cid)

    def test_accept_duplicate_alias_conflict(self) -> None:
        with connect(self.db_path) as conn:
            qid, vid = self._setup_version(conn)
            from questions import create_answer, create_alias

            a1 = create_answer(conn, vid, "Mars")
            create_alias(conn, a1, "Terra")
            cid = create_candidate(conn, vid, "Earth", aliases=["Terra"])
            with self.assertRaises(Exception):
                accept_candidate(conn, cid)

    def test_accept_transaction_rollback(self) -> None:
        # simulate conflict by pre-creating answer with same label
        with connect(self.db_path) as conn:
            qid, vid = self._setup_version(conn)
            from questions import create_answer

            create_answer(conn, vid, "Earth")
            cid = create_candidate(conn, vid, "Earth")
            before = conn.execute("SELECT COUNT(*) FROM answers WHERE version_id = ?", (vid,)).fetchone()[0]
            try:
                accept_candidate(conn, cid)
            except Exception:
                pass
            after = conn.execute("SELECT COUNT(*) FROM answers WHERE version_id = ?", (vid,)).fetchone()[0]
            self.assertEqual(before, after)

    def test_history_recorded(self) -> None:
        with connect(self.db_path) as conn:
            qid, vid = self._setup_version(conn)
            cid = create_candidate(conn, vid, "Earth")
            reject_candidate(conn, cid, "nope")
            c = get_candidate(conn, cid)
            self.assertTrue(len(c["history"]) >= 1)

    def test_no_answer_before_accept(self) -> None:
        with connect(self.db_path) as conn:
            qid, vid = self._setup_version(conn)
            create_candidate(conn, vid, "Earth")
            self.assertEqual(len(list_answers(conn, vid)), 0)

    def test_candidate_missing(self) -> None:
        with connect(self.db_path) as conn:
            with self.assertRaises(CandidateNotFoundError):
                get_candidate(conn, 999)

    def test_foreign_keys(self) -> None:
        with connect(self.db_path) as conn:
            with self.assertRaises(sqlite3.IntegrityError):
                conn.execute(
                    "INSERT INTO answer_candidates (version_id, label, normalized_label) VALUES (999, 'x', 'x')"
                )
                conn.commit()

    def test_connection_closes(self) -> None:
        conn = connect(self.db_path)
        conn.close()
        with self.assertRaises(sqlite3.ProgrammingError):
            conn.execute("SELECT 1")


if __name__ == "__main__":
    unittest.main()
