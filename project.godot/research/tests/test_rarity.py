"""Tests for rarity scoring (R4.6)."""
from __future__ import annotations

import sys
import tempfile
import unittest
from pathlib import Path

SCRIPTS_DIR = Path(__file__).resolve().parents[1] / "scripts"
sys.path.insert(0, str(SCRIPTS_DIR))

from questions import create_question, create_version, create_answer  # noqa: E402
from rarity import (  # noqa: E402
    classify_entity,
    get_rarity,
    list_unscored,
    score_version,
    survey_pct_for_rank,
    tier_for_pct,
)
from research_db import connect, initialize_database  # noqa: E402


class RarityMathTests(unittest.TestCase):
    def test_tier_boundaries(self) -> None:
        self.assertEqual(tier_for_pct(45), 1)
        self.assertEqual(tier_for_pct(44.9), 2)
        self.assertEqual(tier_for_pct(20), 2)
        self.assertEqual(tier_for_pct(19.9), 3)
        self.assertEqual(tier_for_pct(8), 3)
        self.assertEqual(tier_for_pct(7.9), 4)
        self.assertEqual(tier_for_pct(2), 4)
        self.assertEqual(tier_for_pct(1.9), 5)

    def test_survey_pct_small_pool(self) -> None:
        # total=8 (world cup), index 7 -> deep cut-ish
        pct = survey_pct_for_rank(7, 8)
        self.assertTrue(pct > 0)

    def test_classify_entity(self) -> None:
        entities = [{"label": "A", "sitelinks": 10}, {"label": "B", "sitelinks": 5}]
        # sort not required; classify uses index in given list
        r = classify_entity("A", entities)
        self.assertIn("tier_level", r)
        self.assertIn("pct", r)


class RarityScoringTests(unittest.TestCase):
    def setUp(self) -> None:
        self.temp_dir = tempfile.TemporaryDirectory()
        self.db_path = Path(self.temp_dir.name) / "r.sqlite"
        initialize_database(self.db_path)

    def tearDown(self) -> None:
        self.temp_dir.cleanup()

    def test_score_version(self) -> None:
        with connect(self.db_path) as conn:
            qid = create_question(conn, "Q")
            vid = create_version(conn, qid)
            a1 = create_answer(conn, vid, "A", description="sitelinks: 100")
            a2 = create_answer(conn, vid, "B", description="sitelinks: 10")
            n = score_version(conn, vid)
            self.assertEqual(n, 2)
            r1 = get_rarity(conn, a1)
            r2 = get_rarity(conn, a2)
            self.assertIsNotNone(r1)
            self.assertIsNotNone(r2)
            self.assertEqual(r1["rank"], 1)
            self.assertEqual(r2["rank"], 2)

    def test_unscored(self) -> None:
        with connect(self.db_path) as conn:
            qid = create_question(conn, "Q")
            vid = create_version(conn, qid)
            a1 = create_answer(conn, vid, "A")
            self.assertEqual(list_unscored(conn, vid), [a1])

    def test_empty_pool(self) -> None:
        with connect(self.db_path) as conn:
            qid = create_question(conn, "Q")
            vid = create_version(conn, qid)
            n = score_version(conn, vid)
            self.assertEqual(n, 0)

    def test_score_does_not_modify_answers(self) -> None:
        with connect(self.db_path) as conn:
            qid = create_question(conn, "Q")
            vid = create_version(conn, qid)
            aid = create_answer(conn, vid, "A", description="desc")
            score_version(conn, vid)
            ans = conn.execute("SELECT canonical_text, description FROM answers WHERE id = ?", (aid,)).fetchone()
            self.assertEqual(ans["canonical_text"], "A")
            self.assertEqual(ans["description"], "desc")

    def test_version_specific(self) -> None:
        with connect(self.db_path) as conn:
            qid = create_question(conn, "Q")
            v1 = create_version(conn, qid)
            v2 = create_version(conn, qid)
            a1 = create_answer(conn, v1, "A", description="sitelinks: 100")
            score_version(conn, v1)
            # v2 has no answers
            score_version(conn, v2)
            self.assertIsNotNone(get_rarity(conn, a1))


if __name__ == "__main__":
    unittest.main()
