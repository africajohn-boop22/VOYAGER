"""Tests for answer-set generation pipeline (R6.7)."""
from __future__ import annotations

import sqlite3
import sys
import tempfile
import unittest
from pathlib import Path

SCRIPTS_DIR = Path(__file__).resolve().parents[1] / "scripts"
sys.path.insert(0, str(SCRIPTS_DIR))

from generation import (  # noqa: E402
    AnswerSetSpec,
    create_specification,
    run_generation,
    get_generation_report,
)
from research_db import connect, initialize_database  # noqa: E402
from curation import list_candidates  # noqa: E402


class GenerationTests(unittest.TestCase):
    def setUp(self) -> None:
        self.temp_dir = tempfile.TemporaryDirectory()
        self.db_path = Path(self.temp_dir.name) / "g.sqlite"
        initialize_database(self.db_path)

    def tearDown(self) -> None:
        self.temp_dir.cleanup()

    def test_spec_validation(self) -> None:
        spec = AnswerSetSpec(prompt="Q", family="fixed", subject="s", inclusion_criteria="all")
        self.assertEqual(spec.validate(), [])
        bad = AnswerSetSpec(prompt="", family="bogus", subject="", inclusion_criteria="")
        self.assertTrue(len(bad.validate()) > 0)

    def test_annual_requires_edition(self) -> None:
        spec = AnswerSetSpec(prompt="Q", family="annual", subject="s", inclusion_criteria="all")
        self.assertTrue(any("edition" in e for e in spec.validate()))

    def test_create_specification(self) -> None:
        with connect(self.db_path) as conn:
            spec = AnswerSetSpec(prompt="Name an element.", family="fixed", subject="elements", inclusion_criteria="all elements")
            res = create_specification(conn, spec)
            self.assertIn("question_id", res)
            self.assertIn("version_id", res)

    def test_run_generation_stages_candidates(self) -> None:
        with connect(self.db_path) as conn:
            spec = AnswerSetSpec(prompt="Q", family="fixed", subject="s", inclusion_criteria="all")
            res = create_specification(conn, spec)
            vid = res["version_id"]
            cands = [
                {"label": "A", "source_name": "Src", "evidence": "ev"},
                {"label": "B", "source_name": "Src"},
                {"label": "A", "source_name": "Src"},  # duplicate
            ]
            rep = run_generation(conn, vid, cands)
            self.assertEqual(rep["staged"], 2)
            self.assertEqual(rep["duplicates"], 1)
            self.assertEqual(len(list_candidates(conn, version_id=vid)), 2)

    def test_generation_report(self) -> None:
        with connect(self.db_path) as conn:
            spec = AnswerSetSpec(prompt="Q", family="fixed", subject="s", inclusion_criteria="all")
            res = create_specification(conn, spec)
            vid = res["version_id"]
            rep = run_generation(conn, vid, [{"label": "A", "source_name": "S"}])
            r = get_generation_report(conn, rep["run_id"])
            self.assertEqual(r["status"], "completed")

    def test_annual_edition(self) -> None:
        with connect(self.db_path) as conn:
            spec = AnswerSetSpec(prompt="Oscars 2024", family="annual", subject="oscars", inclusion_criteria="winners", edition="2024")
            res = create_specification(conn, spec)
            self.assertIn("version_id", res)

    def test_foreign_keys(self) -> None:
        with connect(self.db_path) as conn:
            with self.assertRaises(Exception):
                conn.execute("INSERT INTO answer_set_scope (version_id) VALUES (999)")
                conn.commit()

    def test_connection_closes(self) -> None:
        conn = connect(self.db_path)
        conn.close()
        with self.assertRaises(sqlite3.ProgrammingError):
            conn.execute("SELECT 1")


if __name__ == "__main__":
    unittest.main()
