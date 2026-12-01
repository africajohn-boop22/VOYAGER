"""Tests for Wikidata integration (R4.4)."""
from __future__ import annotations

import json
import sys
import tempfile
import unittest
from pathlib import Path

SCRIPTS_DIR = Path(__file__).resolve().parents[1] / "scripts"
sys.path.insert(0, str(SCRIPTS_DIR))

from research_db import connect, initialize_database  # noqa: E402
from questions import create_question, create_version, create_answer, create_alias  # noqa: E402
from sources import create_source  # noqa: E402
from wikidata import (  # noqa: E402
    WIKIDATA_TEMPLATES,
    associate_wikidata_results,
    parse_sparql_results,
    template_by_id,
    template_for_question,
)


class WikidataTests(unittest.TestCase):
    def setUp(self) -> None:
        self.temp_dir = tempfile.TemporaryDirectory()
        self.db_path = Path(self.temp_dir.name) / "w.sqlite"
        initialize_database(self.db_path)

    def tearDown(self) -> None:
        self.temp_dir.cleanup()

    def test_template_count(self) -> None:
        self.assertEqual(len(WIKIDATA_TEMPLATES), 12)

    def test_template_by_id(self) -> None:
        t = template_by_id("wd-chemical-elements")
        self.assertEqual(t["localId"], "elements")

    def test_template_for_question(self) -> None:
        with connect(self.db_path) as conn:
            qid = create_question(conn, "Name any chemical element from the Periodic Table.")
            q = conn.execute("SELECT * FROM questions WHERE id = ?", (qid,)).fetchone()
            t = template_for_question(dict(q))
            self.assertIsNotNone(t)
            self.assertEqual(t["id"], "wd-chemical-elements")

    def test_parse_sparql_results(self) -> None:
        data = {
            "results": {
                "bindings": [
                    {
                        "item": {"type": "uri", "value": "http://www.wikidata.org/entity/Q629"},
                        "itemLabel": {"type": "literal", "value": "Oxygen"},
                        "sitelinks": {"type": "literal", "value": "215"},
                    }
                ]
            }
        }
        res = parse_sparql_results(data)
        self.assertEqual(len(res), 1)
        self.assertEqual(res[0]["qid"], "Q629")
        self.assertEqual(res[0]["label"], "Oxygen")
        self.assertEqual(res[0]["sitelinks"], 215)

    def test_parse_malformed(self) -> None:
        self.assertEqual(parse_sparql_results(None), [])
        self.assertEqual(parse_sparql_results({"results": {}}), [])

    def test_associate_matches_by_label(self) -> None:
        with connect(self.db_path) as conn:
            qid = create_question(conn, "Q")
            vid = create_version(conn, qid)
            aid = create_answer(conn, vid, "Oxygen")
            create_alias(conn, aid, "O")
            template = template_by_id("wd-chemical-elements")
            results = [{"qid": "Q629", "label": "Oxygen", "sitelinks": 215}]
            r = associate_wikidata_results(conn, vid, template, results)
            self.assertEqual(r["matched"], 1)
            self.assertEqual(r["unmatched"], [])
            srcs = conn.execute(
                "SELECT COUNT(*) FROM answer_sources WHERE answer_id = ?", (aid,)
            ).fetchone()[0]
            self.assertEqual(srcs, 1)

    def test_associate_unmatched_reported(self) -> None:
        with connect(self.db_path) as conn:
            qid = create_question(conn, "Q")
            vid = create_version(conn, qid)
            create_answer(conn, vid, "Oxygen")
            template = template_by_id("wd-chemical-elements")
            results = [{"qid": "Q999", "label": "Unobtanium", "sitelinks": 1}]
            r = associate_wikidata_results(conn, vid, template, results)
            self.assertEqual(r["matched"], 0)
            self.assertEqual(len(r["unmatched"]), 1)

    def test_duplicate_provenance_prevented(self) -> None:
        with connect(self.db_path) as conn:
            qid = create_question(conn, "Q")
            vid = create_version(conn, qid)
            aid = create_answer(conn, vid, "Oxygen")
            template = template_by_id("wd-chemical-elements")
            results = [{"qid": "Q629", "label": "Oxygen", "sitelinks": 215}]
            associate_wikidata_results(conn, vid, template, results)
            r2 = associate_wikidata_results(conn, vid, template, results)
            # second call should not create duplicate (matched 0 due to duplicate provenance)
            srcs = conn.execute(
                "SELECT COUNT(*) FROM answer_sources WHERE answer_id = ?", (aid,)
            ).fetchone()[0]
            self.assertEqual(srcs, 1)

    def test_match_by_alias(self) -> None:
        with connect(self.db_path) as conn:
            qid = create_question(conn, "Q")
            vid = create_version(conn, qid)
            aid = create_answer(conn, vid, "Oxygen")
            create_alias(conn, aid, "O")
            template = template_by_id("wd-chemical-elements")
            results = [{"qid": "Q1", "label": "O", "sitelinks": 1}]
            r = associate_wikidata_results(conn, vid, template, results)
            self.assertEqual(r["matched"], 1)

    def test_no_new_answers_created(self) -> None:
        with connect(self.db_path) as conn:
            qid = create_question(conn, "Q")
            vid = create_version(conn, qid)
            create_answer(conn, vid, "Oxygen")
            template = template_by_id("wd-chemical-elements")
            results = [{"qid": "Q999", "label": "Unobtanium", "sitelinks": 1}]
            associate_wikidata_results(conn, vid, template, results)
            count = conn.execute("SELECT COUNT(*) FROM answers WHERE version_id = ?", (vid,)).fetchone()[0]
            self.assertEqual(count, 1)

    def test_identifier_first_matching(self) -> None:
        with connect(self.db_path) as conn:
            from entities import create_entity, add_identifier

            eid = create_entity(conn, "Oxygen")
            add_identifier(conn, eid, "wikidata", "Q629")
            qid = create_question(conn, "Q")
            vid = create_version(conn, qid)
            aid = create_answer(conn, vid, "Oxygen", entity_id=eid)
            template = template_by_id("wd-chemical-elements")
            # label differs but QID matches entity
            results = [{"qid": "Q629", "label": "O2", "sitelinks": 215}]
            r = associate_wikidata_results(conn, vid, template, results)
            self.assertEqual(r["matched"], 1)

    def test_identifier_conflict_reported(self) -> None:
        with connect(self.db_path) as conn:
            from entities import create_entity, add_identifier

            eid = create_entity(conn, "Oxygen")
            add_identifier(conn, eid, "wikidata", "Q629")
            qid = create_question(conn, "Q")
            vid = create_version(conn, qid)
            aid = create_answer(conn, vid, "Oxygen", entity_id=eid)
            template = template_by_id("wd-chemical-elements")
            results = [{"qid": "Q999", "label": "Oxygen", "sitelinks": 215}]
            r = associate_wikidata_results(conn, vid, template, results)
            self.assertTrue(len(r["conflicts"]) >= 1)


if __name__ == "__main__":
    unittest.main()
