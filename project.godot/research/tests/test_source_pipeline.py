"""Tests for source pipeline resumption (R6.8.3)."""
from __future__ import annotations

import sqlite3
import sys
import tempfile
import unittest
from pathlib import Path

SCRIPTS_DIR = Path(__file__).resolve().parents[1] / "scripts"
sys.path.insert(0, str(SCRIPTS_DIR))

from research_db import connect, initialize_database  # noqa: E402
from collection import create_run, get_run  # noqa: E402
from source_pipeline import (  # noqa: E402
    discover_sources,
    resume_pipeline,
)
from pipeline import (  # noqa: E402
    run_pipeline,
    get_source_candidates,
    approve_source,
    reject_source,
    evaluate_source,
)
from generation import AnswerSetSpec  # noqa: E402


class SourcePipelineTests(unittest.TestCase):
    def setUp(self) -> None:
        self.temp_dir = tempfile.TemporaryDirectory()
        self.db_path = Path(self.temp_dir.name) / "sp.sqlite"
        initialize_database(self.db_path)

    def tearDown(self) -> None:
        self.temp_dir.cleanup()

    def test_discover_sources_persisted(self) -> None:
        with connect(self.db_path) as conn:
            rid = create_run(conn, "test")
            def disc():
                return [{"name": "Src1", "ref": "http://x", "type": "json"}, {"name": "Src2", "ref": "http://y", "type": "json"}]
            scs = discover_sources(conn, rid, disc)
            self.assertEqual(len(scs), 2)
            # persisted
            self.assertEqual(len(get_source_candidates(conn, rid)), 2)

    def test_duplicate_discovery_idempotent(self) -> None:
        with connect(self.db_path) as conn:
            rid = create_run(conn, "test")
            def disc():
                return [{"name": "Src1", "ref": "http://x", "type": "json"}]
            discover_sources(conn, rid, disc)
            discover_sources(conn, rid, disc)
            self.assertEqual(len(get_source_candidates(conn, rid)), 1)

    def test_resume_awaiting_approval(self) -> None:
        with connect(self.db_path) as conn:
            rid = create_run(conn, "test")
            def disc():
                return [{"name": "Src1", "ref": "http://x", "type": "json"}]
            discover_sources(conn, rid, disc)
            rep = resume_pipeline(conn, rid)
            self.assertEqual(rep["status"], "awaiting_source_approval")

    def test_resume_after_approval(self) -> None:
        with connect(self.db_path) as conn:
            rid = create_run(conn, "test")
            def disc():
                return [{"name": "Src1", "ref": "http://x", "type": "json"}]
            scs = discover_sources(conn, rid, disc)
            approve_source(conn, scs[0]["id"])
            rep = resume_pipeline(conn, rid)
            self.assertEqual(rep["status"], "ready_for_acquisition")

    def test_rejected_source_excluded(self) -> None:
        with connect(self.db_path) as conn:
            rid = create_run(conn, "test")
            def disc():
                return [{"name": "Src1", "ref": "http://x", "type": "json"}, {"name": "Src2", "ref": "http://y", "type": "json"}]
            scs = discover_sources(conn, rid, disc)
            approve_source(conn, scs[0]["id"])
            reject_source(conn, scs[1]["id"], "untrusted")
            approved = [s for s in get_source_candidates(conn, rid) if s["status"] == "approved"]
            self.assertEqual(len(approved), 1)

    def test_resume_completed_run(self) -> None:
        with connect(self.db_path) as conn:
            rid = create_run(conn, "test")
            conn.execute("UPDATE collection_runs SET status = 'completed' WHERE id = ?", (rid,))
            conn.commit()
            rep = resume_pipeline(conn, rid)
            self.assertEqual(rep["status"], "completed")

    def test_foreign_keys(self) -> None:
        with connect(self.db_path) as conn:
            with self.assertRaises(sqlite3.IntegrityError):
                conn.execute("INSERT INTO source_candidates (run_id, source_name) VALUES (999, 'x')")
                conn.commit()

    def test_connection_closes(self) -> None:
        conn = connect(self.db_path)
        conn.close()
        with self.assertRaises(sqlite3.ProgrammingError):
            conn.execute("SELECT 1")


if __name__ == "__main__":
    unittest.main()
