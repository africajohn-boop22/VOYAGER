"""Tests for evidence-based verification (R6.3)."""
from __future__ import annotations

import sqlite3
import sys
import tempfile
import unittest
from pathlib import Path

SCRIPTS_DIR = Path(__file__).resolve().parents[1] / "scripts"
sys.path.insert(0, str(SCRIPTS_DIR))

from curation import create_candidate  # noqa: E402
from questions import create_question, create_version  # noqa: E402
from research_db import connect, initialize_database  # noqa: E402
from verification import (  # noqa: E402
    add_evidence,
    get_evidence,
    get_verification_result,
    summarize,
    verify_candidate,
)


class VerificationTests(unittest.TestCase):
    def setUp(self) -> None:
        self.temp_dir = tempfile.TemporaryDirectory()
        self.db_path = Path(self.temp_dir.name) / "v.sqlite"
        initialize_database(self.db_path)

    def tearDown(self) -> None:
        self.temp_dir.cleanup()

    def _candidate(self, conn):
        qid = create_question(conn, "Q")
        vid = create_version(conn, qid)
        return create_candidate(conn, vid, "Earth")

    def test_add_and_get_evidence(self) -> None:
        with connect(self.db_path) as conn:
            cid = self._candidate(conn)
            eid = add_evidence(conn, cid, "Earth is a planet", evidence_type="supports", independence_group="g1")
            self.assertIsInstance(eid, int)
            evs = get_evidence(conn, cid)
            self.assertEqual(len(evs), 1)
            self.assertEqual(evs[0]["evidence_type"], "supports")

    def test_invalid_evidence_type(self) -> None:
        with connect(self.db_path) as conn:
            cid = self._candidate(conn)
            with self.assertRaises(ValueError):
                add_evidence(conn, cid, "claim", evidence_type="bogus")

    def test_insufficient_evidence(self) -> None:
        with connect(self.db_path) as conn:
            cid = self._candidate(conn)
            r = verify_candidate(conn, cid)
            self.assertEqual(r["outcome"], "insufficient_evidence")

    def test_supported(self) -> None:
        with connect(self.db_path) as conn:
            cid = self._candidate(conn)
            add_evidence(conn, cid, "claim", evidence_type="supports", independence_group="g1")
            r = verify_candidate(conn, cid)
            self.assertEqual(r["outcome"], "supported")

    def test_corroborated(self) -> None:
        with connect(self.db_path) as conn:
            cid = self._candidate(conn)
            add_evidence(conn, cid, "claim", evidence_type="supports", independence_group="g1")
            add_evidence(conn, cid, "claim", evidence_type="supports", independence_group="g2")
            r = verify_candidate(conn, cid)
            self.assertEqual(r["outcome"], "corroborated")

    def test_conflicted(self) -> None:
        with connect(self.db_path) as conn:
            cid = self._candidate(conn)
            add_evidence(conn, cid, "claim", evidence_type="supports", independence_group="g1")
            add_evidence(conn, cid, "claim", evidence_type="contradicts", independence_group="g2")
            r = verify_candidate(conn, cid)
            self.assertEqual(r["outcome"], "conflicted")

    def test_outdated(self) -> None:
        with connect(self.db_path) as conn:
            cid = self._candidate(conn)
            add_evidence(conn, cid, "claim", evidence_type="outdated")
            r = verify_candidate(conn, cid)
            self.assertEqual(r["outcome"], "outdated")

    def test_unverifiable(self) -> None:
        with connect(self.db_path) as conn:
            cid = self._candidate(conn)
            add_evidence(conn, cid, "claim", evidence_type="irrelevant")
            r = verify_candidate(conn, cid)
            self.assertEqual(r["outcome"], "unverifiable")

    def test_idempotent(self) -> None:
        with connect(self.db_path) as conn:
            cid = self._candidate(conn)
            add_evidence(conn, cid, "claim", evidence_type="supports", independence_group="g1")
            verify_candidate(conn, cid)
            r2 = verify_candidate(conn, cid)
            self.assertEqual(r2["outcome"], "supported")
            res = get_verification_result(conn, cid)
            self.assertIsNotNone(res)

    def test_summarize(self) -> None:
        with connect(self.db_path) as conn:
            c1 = self._candidate(conn)
            c2 = self._candidate(conn)
            add_evidence(conn, c1, "claim", evidence_type="supports", independence_group="g1")
            verify_candidate(conn, c1)
            verify_candidate(conn, c2)
            s = summarize(conn, [c1, c2])
            self.assertEqual(s.get("supported"), 1)
            self.assertEqual(s.get("insufficient_evidence"), 1)

    def test_foreign_keys(self) -> None:
        with connect(self.db_path) as conn:
            with self.assertRaises(sqlite3.IntegrityError):
                conn.execute("INSERT INTO candidate_evidence (candidate_id, claim) VALUES (999, 'c')")
                conn.commit()

    def test_connection_closes(self) -> None:
        conn = connect(self.db_path)
        conn.close()
        with self.assertRaises(sqlite3.ProgrammingError):
            conn.execute("SELECT 1")

    def test_assess_independence_unknown(self) -> None:
        from verification import assess_independence

        evs = [{"evidence_type": "supports", "independence_group": None}]
        r = assess_independence(evs)
        self.assertEqual(r["independent_groups"], 0)
        self.assertEqual(r["unknown_independence_count"], 1)

    def test_assess_independence_multiple_groups(self) -> None:
        from verification import assess_independence

        evs = [
            {"evidence_type": "supports", "independence_group": "g1"},
            {"evidence_type": "supports", "independence_group": "g2"},
        ]
        r = assess_independence(evs)
        self.assertEqual(r["independent_groups"], 2)

    def test_duplicate_sources_not_independent(self) -> None:
        from verification import assess_independence

        evs = [
            {"evidence_type": "supports", "independence_group": "same"},
            {"evidence_type": "supports", "independence_group": "same"},
        ]
        r = assess_independence(evs)
        self.assertEqual(r["independent_groups"], 1)

    def test_completeness_complete(self) -> None:
        from verification import assess_completeness
        from questions import create_question, create_version, create_answer
        from rarity import score_version

        with connect(self.db_path) as conn:
            qid = create_question(conn, "Q")
            vid = create_version(conn, qid)
            aid = create_answer(conn, vid, "A", description="sitelinks: 5")
            score_version(conn, vid)
            r = assess_completeness(conn, vid)
            self.assertEqual(r["status"], "complete")
            self.assertEqual(r["issues"], [])

    def test_completeness_partial(self) -> None:
        from verification import assess_completeness
        from questions import create_question, create_version, create_answer

        with connect(self.db_path) as conn:
            qid = create_question(conn, "Q")
            vid = create_version(conn, qid)
            create_answer(conn, vid, "A")
            r = assess_completeness(conn, vid)
            self.assertIn(r["status"], ("partial", "substantially_complete"))
            self.assertTrue(len(r["issues"]) > 0)


if __name__ == "__main__":
    unittest.main()
