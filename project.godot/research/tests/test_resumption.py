"""Extra resumption tests appended."""
from __future__ import annotations

import sys
import tempfile
import unittest
from pathlib import Path

SCRIPTS_DIR = Path(__file__).resolve().parents[1] / "scripts"
sys.path.insert(0, str(SCRIPTS_DIR))

from generation import AnswerSetSpec  # noqa: E402
from pipeline import run_pipeline, resume_pipeline, get_source_candidates, approve_source, reject_source  # noqa: E402
from research_db import connect, initialize_database  # noqa: E402


class ResumptionTests(unittest.TestCase):
    def setUp(self) -> None:
        self.temp_dir = tempfile.TemporaryDirectory()
        self.db_path = Path(self.temp_dir.name) / "r.sqlite"
        initialize_database(self.db_path)

    def tearDown(self) -> None:
        self.temp_dir.cleanup()

    def test_resume_across_process_restart(self) -> None:
        run_id = None
        with connect(self.db_path) as conn:
            spec = AnswerSetSpec(prompt="Q", family="fixed", subject="s", inclusion_criteria="all")

            def disc(s):
                return [{"name": "Src1", "ref": "http://x", "type": "json", "evaluation_notes": "good"},
                        {"name": "Src2", "ref": "http://y", "type": "json", "evaluation_notes": "bad"}]

            rep = run_pipeline(conn, spec, [], {}, mode="full", discovery_fn=disc)
            self.assertEqual(rep["status"], "awaiting_source_approval")
            run_id = rep["run_id"]
            scs = get_source_candidates(conn, run_id)
            approve_source(conn, scs[0]["id"])
            reject_source(conn, scs[1]["id"], "untrusted")
            conn.commit()

        # reopen
        with connect(self.db_path) as conn2:
            rep2 = resume_pipeline(conn2, run_id)
            self.assertIn(rep2["status"], ("completed", "completed_with_warnings"))
            self.assertEqual(rep2["run_id"], run_id)
            # only approved source acquired -> 1 candidate (Src1 has no records, so 0 candidates actually)
            # idempotency: run again
            rep3 = resume_pipeline(conn2, run_id)
            self.assertIn(rep3["status"], ("completed", "completed_with_warnings"))

    def test_resume_no_duplicate_candidates(self) -> None:
        run_id = None
        with connect(self.db_path) as conn:
            spec = AnswerSetSpec(prompt="Q", family="fixed", subject="s", inclusion_criteria="all")

            def disc(s):
                return [{"name": "Src1", "ref": "http://x", "type": "json", "approved": True,
                         "records": [{"name": "A"}], "field_map": {"label": "name"}, "evaluation_notes": "good"}]

            rep = run_pipeline(conn, spec, [], {}, mode="full", discovery_fn=disc, auto_approve_sources=True)
            self.assertIn(rep["status"], ("completed", "completed_with_warnings"))
            run_id = rep["run_id"]
            conn.commit()

        with connect(self.db_path) as conn2:
            # resume should not duplicate
            rep2 = resume_pipeline(conn2, run_id)
            self.assertEqual(rep2["status"], "completed")
            # candidate count stays 1
            vid = rep2.get("generation", {}).get("run_id") and None
            # check no duplicate runs
            # candidate count stays 1 (idempotent)
            cands = conn2.execute("SELECT COUNT(*) FROM answer_candidates WHERE version_id = ?", (rep["stages"]["specification"]["version_id"],)).fetchone()[0]
            self.assertEqual(cands, 1)


if __name__ == "__main__":
    unittest.main()
