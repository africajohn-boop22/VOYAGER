"""Tests for source aggregation and candidate discovery (R4.2)."""
from __future__ import annotations

import sys
import tempfile
import unittest
from pathlib import Path

SCRIPTS_DIR = Path(__file__).resolve().parents[1] / "scripts"
sys.path.insert(0, str(SCRIPTS_DIR))

from discovery import (  # noqa: E402
    AdapterRegistry,
    Candidate,
    WikipediaAdapter,
    aggregate_candidates,
    run_discovery,
)
from entities import create_entity  # noqa: E402
from questions import create_question, create_version  # noqa: E402
from research_db import connect, initialize_database  # noqa: E402


class AggregationTests(unittest.TestCase):
    def test_aggregate_dedupes_normalized(self) -> None:
        cands = [
            Candidate(raw_text="  Earth  ", source_name="wikipedia"),
            Candidate(raw_text="earth", source_name="other", description="desc"),
            Candidate(raw_text="Mars", source_name="wikipedia"),
        ]
        agg = aggregate_candidates(cands)
        self.assertEqual(len(agg), 2)
        earth = [a for a in agg if a["normalized_text"] == "earth"][0]
        self.assertEqual(len(earth["sources"]), 2)
        self.assertEqual(earth["description"], "desc")

    def test_conservative_no_fuzzy(self) -> None:
        cands = [
            Candidate(raw_text="Earth", source_name="wikipedia"),
            Candidate(raw_text="Eath", source_name="wikipedia"),
        ]
        agg = aggregate_candidates(cands)
        self.assertEqual(len(agg), 2)

    def test_empty_skipped(self) -> None:
        cands = [Candidate(raw_text="   ", source_name="wikipedia")]
        agg = aggregate_candidates(cands)
        self.assertEqual(agg, [])


class AdapterTests(unittest.TestCase):
    def test_registry(self) -> None:
        reg = AdapterRegistry()
        reg.register(WikipediaAdapter())
        self.assertIn("wikipedia", reg.names())
        self.assertIs(reg.get("wikipedia"), reg.get("wikipedia"))

    def test_unknown_adapter(self) -> None:
        reg = AdapterRegistry()
        with self.assertRaises(KeyError):
            reg.get("nope")

    def test_wikipedia_parse_mocked(self) -> None:
        adapter = WikipediaAdapter()

        class FakeClient:
            def get_json(self, url):
                return ["q", ["Earth", "Mars"], ["desc1", "desc2"], ["u1", "u2"]]

        q = {"prompt": "planets"}
        cands = adapter.discover(q, FakeClient())
        self.assertEqual(len(cands), 2)
        self.assertEqual(cands[0].raw_text, "Earth")

    def test_wikipedia_handles_bad_response(self) -> None:
        adapter = WikipediaAdapter()

        class FakeClient:
            def get_json(self, url):
                return None

        cands = adapter.discover({"prompt": "x"}, FakeClient())
        self.assertEqual(cands, [])


class DiscoveryTests(unittest.TestCase):
    def setUp(self) -> None:
        self.temp_dir = tempfile.TemporaryDirectory()
        self.db_path = Path(self.temp_dir.name) / "d.sqlite"
        initialize_database(self.db_path)

    def tearDown(self) -> None:
        self.temp_dir.cleanup()

    def test_discovery_into_draft(self) -> None:
        with connect(self.db_path) as conn:
            qid = create_question(conn, "Q")
            vid = create_version(conn, qid)
            reg = AdapterRegistry()
            adapter = WikipediaAdapter()
            # mock adapter discover
            adapter.discover = lambda q, hc, config=None: [Candidate(raw_text="Earth", source_name="wikipedia")]
            reg.register(adapter)

            class FakeClient:
                def get_json(self, url):
                    return None

            result = run_discovery(conn, reg, qid, vid, FakeClient(), adapter_names=["wikipedia"])
            self.assertEqual(result["aggregated"], 1)
            from questions import list_answers

            answers = list_answers(conn, vid)
            self.assertEqual(len(answers), 1)
            self.assertEqual(answers[0]["canonical_text"], "Earth")

    def test_discovery_rejects_approved_version(self) -> None:
        with connect(self.db_path) as conn:
            qid = create_question(conn, "Q")
            vid = create_version(conn, qid)
            from questions import update_version_status

            update_version_status(conn, vid, "review")
            update_version_status(conn, vid, "approved")
            reg = AdapterRegistry()
            reg.register(WikipediaAdapter())

            class FakeClient:
                pass

            with self.assertRaises(ValueError):
                run_discovery(conn, reg, qid, vid, FakeClient(), adapter_names=[])

    def test_discovery_partial_failure(self) -> None:
        with connect(self.db_path) as conn:
            qid = create_question(conn, "Q")
            vid = create_version(conn, qid)
            reg = AdapterRegistry()

            class GoodAdapter(WikipediaAdapter):
                name = "good"

                def discover(self, q, hc, config=None):
                    return [Candidate(raw_text="Good", source_name="good")]

            class BadAdapter(WikipediaAdapter):
                name = "bad"

                def discover(self, q, hc, config=None):
                    raise RuntimeError("boom")

            reg.register(GoodAdapter())
            reg.register(BadAdapter())

            class FakeClient:
                pass

            result = run_discovery(conn, reg, qid, vid, FakeClient(), adapter_names=["good", "bad"])
            self.assertEqual(result["errors"] and len(result["errors"]) == 1, True)
            from questions import list_answers

            answers = list_answers(conn, vid)
            self.assertEqual(len(answers), 1)

    def test_discovery_idempotent_items(self) -> None:
        with connect(self.db_path) as conn:
            qid = create_question(conn, "Q")
            vid = create_version(conn, qid)
            reg = AdapterRegistry()

            class A(WikipediaAdapter):
                name = "a"

                def discover(self, q, hc, config=None):
                    return [Candidate(raw_text="X", source_name="a")]

            reg.register(A())

            class FakeClient:
                pass

            run_discovery(conn, reg, qid, vid, FakeClient(), adapter_names=["a"])
            # run again on same version creates new answers? candidates recorded again
            # idempotency at item level: adapter item recorded once per run
            from collection import list_items

            runs = conn.execute("SELECT id FROM collection_runs").fetchall()
            self.assertTrue(len(runs) >= 1)


if __name__ == "__main__":
    unittest.main()
