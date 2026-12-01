"""Tests for question-opportunity discovery (R6.1)."""
from __future__ import annotations

import sqlite3
import sys
import tempfile
import unittest
from pathlib import Path

SCRIPTS_DIR = Path(__file__).resolve().parents[1] / "scripts"
sys.path.insert(0, str(SCRIPTS_DIR))

from opportunities import (  # noqa: E402
    create_opportunity,
    discover_broad,
    discover_structured,
    evaluate_opportunity,
    get_opportunity,
    list_opportunities,
    update_opportunity_status,
)
from research_db import connect, initialize_database  # noqa: E402


class OpportunityTests(unittest.TestCase):
    def setUp(self) -> None:
        self.temp_dir = tempfile.TemporaryDirectory()
        self.db_path = Path(self.temp_dir.name) / "o.sqlite"
        initialize_database(self.db_path)

    def tearDown(self) -> None:
        self.temp_dir.cleanup()

    def test_create_and_get(self) -> None:
        with connect(self.db_path) as conn:
            oid = create_opportunity(
                conn, suggested_prompt="Name an element.", subject="elements",
                discovery_method="structured", source_name="Wikidata",
            )
            o = get_opportunity(conn, oid)
            self.assertEqual(o["subject"], "elements")
            self.assertEqual(o["review_status"], "pending")

    def test_duplicate_detection(self) -> None:
        with connect(self.db_path) as conn:
            o1 = create_opportunity(conn, suggested_prompt="Q", subject="s", discovery_method="structured", source_name="W")
            o2 = create_opportunity(conn, suggested_prompt="Q2", subject="s", discovery_method="structured", source_name="W")
            self.assertEqual(o1, o2)
            self.assertEqual(len(list_opportunities(conn)), 1)

    def test_list_filter(self) -> None:
        with connect(self.db_path) as conn:
            create_opportunity(conn, suggested_prompt="Q", subject="s1", discovery_method="structured", source_name="W")
            create_opportunity(conn, suggested_prompt="Q2", subject="s2", discovery_method="broad", source_name="W")
            self.assertEqual(len(list_opportunities(conn, method="structured")), 1)
            self.assertEqual(len(list_opportunities(conn, method="broad")), 1)

    def test_status_update(self) -> None:
        with connect(self.db_path) as conn:
            oid = create_opportunity(conn, suggested_prompt="Q", subject="s", discovery_method="structured", source_name="W")
            self.assertTrue(update_opportunity_status(conn, oid, "accepted"))
            o = get_opportunity(conn, oid)
            self.assertEqual(o["review_status"], "accepted")

    def test_invalid_status(self) -> None:
        with connect(self.db_path) as conn:
            oid = create_opportunity(conn, suggested_prompt="Q", subject="s", discovery_method="structured", source_name="W")
            with self.assertRaises(ValueError):
                update_opportunity_status(conn, oid, "bogus")

    def test_missing_required(self) -> None:
        with connect(self.db_path) as conn:
            with self.assertRaises(ValueError):
                create_opportunity(conn, suggested_prompt="", subject="s", discovery_method="structured", source_name="W")

    def test_evaluate_opportunity(self) -> None:
        opp = {"suggested_prompt": "Q", "subject": "s", "source_name": "W", "answerability": "likely"}
        r = evaluate_opportunity(opp)
        self.assertTrue(r["ok"])
        self.assertFalse(r["review_required"])

    def test_evaluate_unknown_answerability(self) -> None:
        opp = {"suggested_prompt": "Q", "subject": "s", "source_name": "W", "answerability": "unknown"}
        r = evaluate_opportunity(opp)
        self.assertTrue(r["review_required"])

    def test_discover_structured_mocked(self) -> None:
        with connect(self.db_path) as conn:

            class FakeClient:
                def get_json(self, url, accept=None):
                    return {"results": {"bindings": [{"item": {"value": "http://www.wikidata.org/entity/Q1"}, "itemLabel": {"value": "Hydrogen"}}]}}

            res = discover_structured(conn, FakeClient(), dry_run=False)
            self.assertEqual(len(res), 1)
            opps = list_opportunities(conn, method="structured")
            self.assertEqual(len(opps), 1)

    def test_discover_broad_mocked(self) -> None:
        with connect(self.db_path) as conn:

            class FakeClient:
                def get_json(self, url, accept=None):
                    return ["q", ["Topic A", "Topic B"]]

            res = discover_broad(conn, FakeClient(), dry_run=False)
            self.assertEqual(len(res), 2)
            opps = list_opportunities(conn, method="broad")
            self.assertEqual(len(opps), 2)

    def test_discover_dry_run_no_db_changes(self) -> None:
        with connect(self.db_path) as conn:
            before = conn.execute("SELECT COUNT(*) FROM question_opportunities").fetchone()[0]

            class FakeClient:
                def get_json(self, url, accept=None):
                    return {"results": {"bindings": []}}

            discover_structured(conn, FakeClient(), dry_run=True)
            after = conn.execute("SELECT COUNT(*) FROM question_opportunities").fetchone()[0]
            self.assertEqual(before, after)

    def test_foreign_keys(self) -> None:
        with connect(self.db_path) as conn:
            # source_name NOT NULL
            with self.assertRaises(sqlite3.IntegrityError):
                conn.execute("INSERT INTO question_opportunities (suggested_prompt, subject, discovery_method, source_name) VALUES ('q','s','m',NULL)")
                conn.commit()

    def test_connection_closes(self) -> None:
        conn = connect(self.db_path)
        conn.close()
        with self.assertRaises(sqlite3.ProgrammingError):
            conn.execute("SELECT 1")


if __name__ == "__main__":
    unittest.main()
