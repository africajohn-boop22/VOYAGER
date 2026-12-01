"""Tests for collection strategies (R6.2)."""
from __future__ import annotations

import sys
import tempfile
import unittest
from pathlib import Path

SCRIPTS_DIR = Path(__file__).resolve().parents[1] / "scripts"
sys.path.insert(0, str(SCRIPTS_DIR))

from collection_strategy import (  # noqa: E402
    collect_broad,
    collect_structured_elements,
)
from questions import create_question, create_version  # noqa: E402
from research_db import connect, initialize_database  # noqa: E402
from curation import list_candidates  # noqa: E402


class StrategyTests(unittest.TestCase):
    def setUp(self) -> None:
        self.temp_dir = tempfile.TemporaryDirectory()
        self.db_path = Path(self.temp_dir.name) / "s.sqlite"
        initialize_database(self.db_path)

    def tearDown(self) -> None:
        self.temp_dir.cleanup()

    def _version(self, conn):
        qid = create_question(conn, "Q")
        return create_version(conn, qid)

    def test_structured_collects_candidates(self) -> None:
        with connect(self.db_path) as conn:
            vid = self._version(conn)

            class FakeClient:
                def get_json(self, url, accept=None):
                    return {"results": {"bindings": [
                        {"item": {"value": "http://www.wikidata.org/entity/Q1"}, "itemLabel": {"value": "Hydrogen"}, "symbol": {"value": "H"}, "atomicNumber": {"value": "1"}},
                        {"item": {"value": "http://www.wikidata.org/entity/Q2"}, "itemLabel": {"value": "Helium"}, "symbol": {"value": "He"}, "atomicNumber": {"value": "2"}},
                    ]}}

            rep = collect_structured_elements(conn, vid, FakeClient())
            self.assertEqual(rep["status"], "completed")
            self.assertEqual(rep["staged"], 2)
            self.assertEqual(len(list_candidates(conn, version_id=vid)), 2)

    def test_structured_idempotent(self) -> None:
        with connect(self.db_path) as conn:
            vid = self._version(conn)

            class FakeClient:
                def get_json(self, url, accept=None):
                    return {"results": {"bindings": [
                        {"item": {"value": "http://www.wikidata.org/entity/Q1"}, "itemLabel": {"value": "Hydrogen"}},
                    ]}}

            collect_structured_elements(conn, vid, FakeClient())
            rep2 = collect_structured_elements(conn, vid, FakeClient())
            # candidates idempotent via create_candidate; but run creates new run; staged count same
            self.assertEqual(rep2["staged"], 1)
            self.assertEqual(len(list_candidates(conn, version_id=vid)), 1)

    def test_structured_failure_recorded(self) -> None:
        with connect(self.db_path) as conn:
            vid = self._version(conn)

            class FakeClient:
                def get_json(self, url, accept=None):
                    raise RuntimeError("boom")

            rep = collect_structured_elements(conn, vid, FakeClient())
            self.assertEqual(rep["status"], "failed")

    def test_broad_collects(self) -> None:
        with connect(self.db_path) as conn:
            vid = self._version(conn)

            class FakeClient:
                def get_json(self, url, accept=None):
                    return ["q", ["Topic A", "Topic B"]]

            rep = collect_broad(conn, vid, "Chemical", FakeClient())
            self.assertEqual(rep["status"], "completed")
            self.assertEqual(rep["staged"], 2)
            self.assertEqual(len(list_candidates(conn, version_id=vid)), 2)

    def test_broad_failure(self) -> None:
        with connect(self.db_path) as conn:
            vid = self._version(conn)

            class FakeClient:
                def get_json(self, url, accept=None):
                    raise RuntimeError("boom")

            rep = collect_broad(conn, vid, "X", FakeClient())
            self.assertEqual(rep["status"], "failed")

    def test_provenance_preserved(self) -> None:
        with connect(self.db_path) as conn:
            vid = self._version(conn)

            class FakeClient:
                def get_json(self, url, accept=None):
                    return {"results": {"bindings": [
                        {"item": {"value": "http://www.wikidata.org/entity/Q1"}, "itemLabel": {"value": "Hydrogen"}},
                    ]}}

            collect_structured_elements(conn, vid, FakeClient())
            cands = list_candidates(conn, version_id=vid)
            self.assertEqual(len(cands), 1)
            # source association
            srcs = conn.execute("SELECT COUNT(*) FROM candidate_sources WHERE candidate_id = ?", (cands[0]["id"],)).fetchone()[0]
            self.assertGreaterEqual(srcs, 1)


if __name__ == "__main__":
    unittest.main()
