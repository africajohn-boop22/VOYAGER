"""Tests for gem selection (R4.7)."""
from __future__ import annotations

import sqlite3
import sys
import tempfile
import unittest
from pathlib import Path

SCRIPTS_DIR = Path(__file__).resolve().parents[1] / "scripts"
sys.path.insert(0, str(SCRIPTS_DIR))

from gem_selection import (  # noqa: E402
    GemConflictError,
    auto_select_gem,
    deselect_gem,
    gem_history,
    list_gems,
    preview_auto_select,
    select_gem,
)
from questions import create_question, create_version, create_answer, update_version_status  # noqa: E402
from rarity import score_version  # noqa: E402
from research_db import connect, initialize_database  # noqa: E402


class GemTests(unittest.TestCase):
    def setUp(self) -> None:
        self.temp_dir = tempfile.TemporaryDirectory()
        self.db_path = Path(self.temp_dir.name) / "g.sqlite"
        initialize_database(self.db_path)

    def tearDown(self) -> None:
        self.temp_dir.cleanup()

    def _setup(self, conn):
        qid = create_question(conn, "Q")
        vid = create_version(conn, qid)
        a1 = create_answer(conn, vid, "A", description="sitelinks: 100")
        a2 = create_answer(conn, vid, "B", description="sitelinks: 10")
        score_version(conn, vid)
        return vid, a1, a2

    def test_manual_select_deselect(self) -> None:
        with connect(self.db_path) as conn:
            vid, a1, a2 = self._setup(conn)
            select_gem(conn, vid, a1, method="manual", rationale="because")
            gems = list_gems(conn, vid)
            self.assertEqual(len(gems), 1)
            self.assertEqual(gems[0]["id"], a1)
            deselect_gem(conn, vid)
            self.assertEqual(list_gems(conn, vid), [])

    def test_invalid_answer_rejected(self) -> None:
        with connect(self.db_path) as conn:
            vid, a1, a2 = self._setup(conn)
            with self.assertRaises(ValueError):
                select_gem(conn, vid, 999)

    def test_approved_version_immutable(self) -> None:
        with connect(self.db_path) as conn:
            vid, a1, a2 = self._setup(conn)
            update_version_status(conn, vid, "review")
            update_version_status(conn, vid, "approved")
            with self.assertRaises(Exception):
                select_gem(conn, vid, a1)

    def test_preview_auto_select(self) -> None:
        with connect(self.db_path) as conn:
            vid, a1, a2 = self._setup(conn)
            aid = preview_auto_select(conn, vid)
            self.assertIsNotNone(aid)
            # preview makes no changes
            self.assertEqual(list_gems(conn, vid), [])

    def test_auto_select(self) -> None:
        with connect(self.db_path) as conn:
            vid, a1, a2 = self._setup(conn)
            aid = auto_select_gem(conn, vid)
            self.assertIsNotNone(aid)
            gems = list_gems(conn, vid)
            self.assertEqual(len(gems), 1)

    def test_auto_select_preserves_manual(self) -> None:
        with connect(self.db_path) as conn:
            vid, a1, a2 = self._setup(conn)
            select_gem(conn, vid, a1, method="manual")
            with self.assertRaises(GemConflictError):
                auto_select_gem(conn, vid)

    def test_auto_select_force(self) -> None:
        with connect(self.db_path) as conn:
            vid, a1, a2 = self._setup(conn)
            select_gem(conn, vid, a1, method="manual")
            aid = auto_select_gem(conn, vid, force=True)
            self.assertIsNotNone(aid)

    def test_missing_rarity_returns_none(self) -> None:
        with connect(self.db_path) as conn:
            qid = create_question(conn, "Q")
            vid = create_version(conn, qid)
            a1 = create_answer(conn, vid, "A")
            self.assertIsNone(preview_auto_select(conn, vid))

    def test_history_recorded(self) -> None:
        with connect(self.db_path) as conn:
            vid, a1, a2 = self._setup(conn)
            select_gem(conn, vid, a1, rationale="r")
            h = gem_history(conn, vid)
            self.assertTrue(len(h) >= 1)

    def test_deterministic(self) -> None:
        with connect(self.db_path) as conn:
            vid, a1, a2 = self._setup(conn)
            p1 = preview_auto_select(conn, vid)
            p2 = preview_auto_select(conn, vid)
            self.assertEqual(p1, p2)

    def test_foreign_keys(self) -> None:
        with connect(self.db_path) as conn:
            with self.assertRaises(sqlite3.IntegrityError):
                conn.execute("INSERT INTO gem_selections (version_id, answer_id, method) VALUES (999, 999, 'manual')")
                conn.commit()

    def test_connection_closes(self) -> None:
        conn = connect(self.db_path)
        conn.close()
        with self.assertRaises(sqlite3.ProgrammingError):
            conn.execute("SELECT 1")


if __name__ == "__main__":
    unittest.main()
