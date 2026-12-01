"""Tests for pipeline orchestration (R6.8)."""
from __future__ import annotations

import sqlite3
import sys
import tempfile
import unittest
from pathlib import Path

SCRIPTS_DIR = Path(__file__).resolve().parents[1] / "scripts"
sys.path.insert(0, str(SCRIPTS_DIR))

from acquisition import acquire_json, normalise_records  # noqa: E402
from generation import AnswerSetSpec  # noqa: E402
from pipeline import run_pipeline  # noqa: E402
from research_db import connect, initialize_database  # noqa: E402


class PipelineTests(unittest.TestCase):
    def setUp(self) -> None:
        self.temp_dir = tempfile.TemporaryDirectory()
        self.db_path = Path(self.temp_dir.name) / "p.sqlite"
        initialize_database(self.db_path)

    def tearDown(self) -> None:
        self.temp_dir.cleanup()

    def test_acquisition_json(self) -> None:
        with connect(self.db_path) as conn:
            rep = acquire_json(conn, "Src", [{"name": "A", "id": "1"}, {"name": "B"}], required_fields=["name"])
            self.assertEqual(rep["status"], "completed")
            self.assertEqual(rep["valid"], 2)
            self.assertEqual(rep["invalid"], 0)

    def test_acquisition_invalid_record(self) -> None:
        with connect(self.db_path) as conn:
            rep = acquire_json(conn, "Src", [{"id": "1"}, {"name": "B"}], required_fields=["name"])
            self.assertEqual(rep["invalid"], 1)
            self.assertEqual(rep["valid"], 1)

    def test_normalise_records(self) -> None:
        recs = [{"name": "A", "qid": "Q1"}, {"name": "B"}]
        out = normalise_records(recs, {"label": "name", "qid": "qid"})
        self.assertEqual(out[0]["label"], "A")
        self.assertEqual(out[0]["qid"], "Q1")

    def test_pipeline_end_to_end(self) -> None:
        with connect(self.db_path) as conn:
            spec = AnswerSetSpec(prompt="Name an element.", family="fixed", subject="elements", inclusion_criteria="all")
            recs = [{"name": "Hydrogen", "qid": "Q1"}, {"name": "Helium", "qid": "Q2"}]
            rep = run_pipeline(conn, spec, recs, {"label": "name", "qid": "qid"}, source_name="Src")
            self.assertIn(rep["status"], ("completed", "completed_with_warnings"))
            self.assertIn("generation", rep["stages"])
            self.assertEqual(rep["stages"]["generation"]["staged"], 2)

    def test_pipeline_invalid_spec(self) -> None:
        with connect(self.db_path) as conn:
            spec = AnswerSetSpec(prompt="", family="bogus", subject="", inclusion_criteria="")
            rep = run_pipeline(conn, spec, [], {"label": "name"})
            self.assertEqual(rep["status"], "failed")

    def test_full_mode_awaiting_approval(self) -> None:
        with connect(self.db_path) as conn:
            spec = AnswerSetSpec(prompt="Q", family="fixed", subject="s", inclusion_criteria="all")
            sources = [{"name": "Src1", "ref": "http://x", "type": "json"}]
            rep = run_pipeline(conn, spec, [], {}, mode="full", sources=sources)
            self.assertEqual(rep["status"], "awaiting_source_approval")
            self.assertEqual(rep["stages"]["discovery"]["sources"], 1)

    def test_full_mode_with_approved_source(self) -> None:
        with connect(self.db_path) as conn:
            spec = AnswerSetSpec(prompt="Q", family="fixed", subject="s", inclusion_criteria="all")
            sources = [{"name": "Src1", "ref": "http://x", "type": "json", "approved": True, "records": [{"name": "A"}, {"name": "B"}], "field_map": {"label": "name"}}]
            rep = run_pipeline(conn, spec, [], {}, mode="full", sources=sources)
            self.assertIn(rep["status"], ("completed", "completed_with_warnings"))
            self.assertEqual(rep["stages"]["generation"]["staged"], 2)
            self.assertEqual(rep["stages"]["source_approval"]["approved"], 1)

    def test_full_mode_discovery_fn(self) -> None:
        with connect(self.db_path) as conn:
            spec = AnswerSetSpec(prompt="Q", family="fixed", subject="s", inclusion_criteria="all")

            def disc(s):
                return [{"name": "Src1", "ref": "http://x", "type": "json", "evaluation_notes": "good"}]

            rep = run_pipeline(conn, spec, [], {}, mode="full", discovery_fn=disc)
            self.assertEqual(rep["status"], "awaiting_source_approval")
            self.assertEqual(rep["stages"]["discovery"]["sources"], 1)

    def test_resume_after_approval(self) -> None:
        with connect(self.db_path) as conn:
            spec = AnswerSetSpec(prompt="Q", family="fixed", subject="s", inclusion_criteria="all")

            def disc(s):
                return [{"name": "Src1", "ref": "http://x", "type": "json", "approved": True, "records": [{"name": "A"}], "field_map": {"label": "name"}, "evaluation_notes": "good"}]

            rep = run_pipeline(conn, spec, [], {}, mode="full", discovery_fn=disc, auto_approve_sources=True)
            # auto-approved, should proceed
            self.assertIn(rep["status"], ("completed", "completed_with_warnings"))
            self.assertEqual(rep["stages"]["generation"]["staged"], 1)

    def test_full_mode_rejected_source_not_acquired(self) -> None:
        with connect(self.db_path) as conn:
            spec = AnswerSetSpec(prompt="Q", family="fixed", subject="s", inclusion_criteria="all")
            sources = [{"name": "Src1", "ref": "http://x", "type": "json", "rejected": True, "reason": "untrusted"}]
            rep = run_pipeline(conn, spec, [], {}, mode="full", sources=sources)
            self.assertEqual(rep["status"], "failed")

    def test_import_path_still_works(self) -> None:
        with connect(self.db_path) as conn:
            spec = AnswerSetSpec(prompt="Q", family="fixed", subject="s", inclusion_criteria="all")
            rep = run_pipeline(conn, spec, [{"name": "A"}], {"label": "name"}, mode="import")
            self.assertIn(rep["mode"], ("import",))
            self.assertEqual(rep["stages"]["generation"]["staged"], 1)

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
