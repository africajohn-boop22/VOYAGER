"""Tests for offline export (R4.8)."""
from __future__ import annotations

import hashlib
import json
import sqlite3
import sys
import tempfile
import unittest
from pathlib import Path

SCRIPTS_DIR = Path(__file__).resolve().parents[1] / "scripts"
sys.path.insert(0, str(SCRIPTS_DIR))

from export import (  # noqa: E402
    export,
    preview_export,
    validate_export,
    verify_export,
)
from questions import (  # noqa: E402
    create_answer,
    create_question,
    create_version,
    update_version_status,
)
from rarity import score_version  # noqa: E402
from research_db import connect, initialize_database  # noqa: E402


class ExportTests(unittest.TestCase):
    def setUp(self) -> None:
        self.temp_dir = tempfile.TemporaryDirectory()
        self.db_path = Path(self.temp_dir.name) / "e.sqlite"
        initialize_database(self.db_path)
        self.out_dir = Path(self.temp_dir.name) / "out"

    def tearDown(self) -> None:
        self.temp_dir.cleanup()

    def _make_approved(self, conn):
        qid = create_question(conn, "Q")
        vid = create_version(conn, qid)
        aid = create_answer(conn, vid, "A", description="sitelinks: 10")
        score_version(conn, vid)
        # select gem
        conn.execute("UPDATE answers SET is_selected_gem = 1 WHERE id = ?", (aid,))
        update_version_status(conn, vid, "review")
        update_version_status(conn, vid, "approved")
        return qid, vid, aid

    def test_no_approved(self) -> None:
        with connect(self.db_path) as conn:
            create_question(conn, "Q")
            create_version(conn, create_question(conn, "Q2"))
            res = export(conn, str(self.out_dir))
            self.assertFalse(res["ok"])
            self.assertTrue(len(res["errors"]) > 0 or res["exported"] == 0)

    def test_export_approved(self) -> None:
        with connect(self.db_path) as conn:
            qid, vid, aid = self._make_approved(conn)
            res = export(conn, str(self.out_dir))
            self.assertTrue(res["ok"])
            self.assertEqual(res["exported"], 1)
            # files exist
            self.assertTrue((self.out_dir / "questions.json").exists())
            self.assertTrue((self.out_dir / "manifest.json").exists())
            data = json.loads((self.out_dir / "questions.json").read_text())
            self.assertEqual(len(data["questions"]), 1)
            self.assertEqual(data["questions"][0]["answers"][0]["text"], "A")
            self.assertTrue(data["questions"][0]["answers"][0]["is_gem"])

    def test_draft_excluded(self) -> None:
        with connect(self.db_path) as conn:
            qid = create_question(conn, "Q")
            vid = create_version(conn, qid)
            create_answer(conn, vid, "A")
            # leave draft
            res = export(conn, str(self.out_dir))
            self.assertEqual(res["exported"], 0)

    def test_preview_export(self) -> None:
        with connect(self.db_path) as conn:
            qid, vid, aid = self._make_approved(conn)
            prev = preview_export(conn)
            self.assertEqual(len(prev), 1)
            self.assertEqual(prev[0]["version_id"], vid)

    def test_validate_export(self) -> None:
        with connect(self.db_path) as conn:
            qid, vid, aid = self._make_approved(conn)
            errs = validate_export(conn, [vid])
            self.assertEqual(errs, [])

    def test_deterministic_checksum(self) -> None:
        with connect(self.db_path) as conn:
            qid, vid, aid = self._make_approved(conn)
            export(conn, str(self.out_dir))
            r1 = json.loads((self.out_dir / "manifest.json").read_text())["content_checksum"]
            # re-export to new dir
            out2 = Path(self.temp_dir.name) / "out2"
            export(conn, str(out2))
            r2 = json.loads((out2 / "manifest.json").read_text())["content_checksum"]
            self.assertEqual(r1, r2)

    def test_verify_export(self) -> None:
        with connect(self.db_path) as conn:
            qid, vid, aid = self._make_approved(conn)
            export(conn, str(self.out_dir))
            vr = verify_export(str(self.out_dir))
            self.assertTrue(vr["ok"])

    def test_dry_run(self) -> None:
        with connect(self.db_path) as conn:
            qid, vid, aid = self._make_approved(conn)
            res = export(conn, str(self.out_dir), dry_run=True)
            self.assertTrue(res["ok"])
            self.assertTrue(res["dry_run"])
            self.assertFalse((self.out_dir / "questions.json").exists())

    def test_db_not_modified(self) -> None:
        with connect(self.db_path) as conn:
            qid, vid, aid = self._make_approved(conn)
            before = conn.execute("SELECT COUNT(*) FROM answers").fetchone()[0]
            export(conn, str(self.out_dir))
            after = conn.execute("SELECT COUNT(*) FROM answers").fetchone()[0]
            self.assertEqual(before, after)

    def test_multiple_versions(self) -> None:
        with connect(self.db_path) as conn:
            qid, vid, aid = self._make_approved(conn)
            # second question
            qid2 = create_question(conn, "Q2")
            vid2 = create_version(conn, qid2)
            aid2 = create_answer(conn, vid2, "B")
            score_version(conn, vid2)
            update_version_status(conn, vid2, "review")
            update_version_status(conn, vid2, "approved")
            res = export(conn, str(self.out_dir))
            self.assertEqual(res["exported"], 2)

    def test_missing_rarity_reported(self) -> None:
        with connect(self.db_path) as conn:
            qid = create_question(conn, "Q")
            vid = create_version(conn, qid)
            create_answer(conn, vid, "A")
            update_version_status(conn, vid, "review")
            update_version_status(conn, vid, "approved")
            errs = validate_export(conn, [vid])
            self.assertTrue(any("missing rarity" in e for e in errs))


if __name__ == "__main__":
    unittest.main()
