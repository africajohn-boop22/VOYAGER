"""Tests for collection/edition management (R6.9.4)."""
from __future__ import annotations

import sqlite3
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

SCRIPTS_DIR = Path(__file__).resolve().parents[1] / "scripts"
sys.path.insert(0, str(SCRIPTS_DIR))

from collection_identity import (  # noqa: E402
    backfill_collections,
    create_collection,
    create_edition,
    cycle_check_editions,
    get_collection,
    list_collections,
    list_editions,
    release_with_lineage,
    update_edition_predecessor,
    validate_collection_consistency,
)
from questions import create_question, create_version, create_answer, update_version_status  # noqa: E402
from rarity import score_version  # noqa: E402
from quality import withdraw_release  # noqa: E402
from research_db import connect, initialize_database  # noqa: E402


class CollectionTests(unittest.TestCase):
    def setUp(self) -> None:
        self.temp_dir = tempfile.TemporaryDirectory()
        self.db_path = Path(self.temp_dir.name) / "c.sqlite"
        initialize_database(self.db_path)

    def tearDown(self) -> None:
        self.temp_dir.cleanup()

    def test_create_and_get_collection(self) -> None:
        with connect(self.db_path) as conn:
            cid = create_collection(conn, "Test Collection", "fixed", source_question_id=1)
            self.assertIsInstance(cid, int)
            c = get_collection(conn, cid)
            self.assertEqual(c["name"], "Test Collection")
            self.assertEqual(c["family"], "fixed")

    def test_create_collection_idempotent(self) -> None:
        with connect(self.db_path) as conn:
            c1 = create_collection(conn, "C", "fixed", source_question_id=1)
            c2 = create_collection(conn, "C", "fixed", source_question_id=1)
            self.assertEqual(c1, c2)

    def test_create_edition(self) -> None:
        with connect(self.db_path) as conn:
            cid = create_collection(conn, "C", "fixed")
            eid = create_edition(conn, cid, "current", "current")
            self.assertIsInstance(eid, int)
            eds = list_editions(conn, cid)
            self.assertEqual(len(eds), 1)

    def test_edition_unique_key(self) -> None:
        with connect(self.db_path) as conn:
            cid = create_collection(conn, "C", "fixed")
            create_edition(conn, cid, "current", "current")
            with self.assertRaises(sqlite3.IntegrityError):
                create_edition(conn, cid, "current", "current")
                conn.commit()

    def test_edition_predecessor_same_collection(self) -> None:
        with connect(self.db_path) as conn:
            cid = create_collection(conn, "C", "fixed")
            e1 = create_edition(conn, cid, "v1", "current")
            e2 = create_edition(conn, cid, "v2", "current", predecessor_edition_id=e1)
            self.assertIsInstance(e2, int)

    def test_edition_predecessor_cross_collection_rejected(self) -> None:
        with connect(self.db_path) as conn:
            c1 = create_collection(conn, "C1", "fixed")
            c2 = create_collection(conn, "C2", "fixed")
            e1 = create_edition(conn, c1, "v1", "current")
            with self.assertRaises(ValueError):
                create_edition(conn, c2, "v2", "current", predecessor_edition_id=e1)

    def test_edition_self_reference_rejected(self) -> None:
        with connect(self.db_path) as conn:
            cid = create_collection(conn, "C", "fixed")
            eid = create_edition(conn, cid, "v1", "current")
            # can't self-ref on insert (id unknown), test cycle detection
            self.assertTrue(cycle_check_editions(conn, eid, eid))

    def test_cycle_detection(self) -> None:
        with connect(self.db_path) as conn:
            cid = create_collection(conn, "C", "fixed")
            e1 = create_edition(conn, cid, "v1", "current")
            e2 = create_edition(conn, cid, "v2", "current", predecessor_edition_id=e1)
            # e1's predecessor = e2 would create cycle
            self.assertTrue(cycle_check_editions(conn, e1, e2))

    def test_backfill(self) -> None:
        with connect(self.db_path) as conn:
            qid = create_question(conn, "Q")
            vid = create_version(conn, qid)
            create_answer(conn, vid, "A", description="sitelinks: 5")
            score_version(conn, vid)
            mapping = {qid: {
                "family": "fixed",
                "family_approved": True,
                "edition_approved": True,
                "edition_scope": {"edition_key": "current", "edition_type": "current"},
            }}
            res = backfill_collections(conn, mapping)
            self.assertEqual(res["assigned"], 1)
            self.assertEqual(res["skipped"], 0)
            self.assertEqual(res["conflicts"], 0)
            # verify
            q = conn.execute("SELECT collection_id FROM questions WHERE id = ?", (qid,)).fetchone()
            self.assertIsNotNone(q["collection_id"])
            v = conn.execute("SELECT edition_id, collection_id FROM answer_set_versions WHERE id = ?", (vid,)).fetchone()
            self.assertIsNotNone(v["edition_id"])
            self.assertIsNotNone(v["collection_id"])
            self.assertTrue(validate_collection_consistency(conn, vid))

    def test_backfill_idempotent(self) -> None:
        with connect(self.db_path) as conn:
            qid = create_question(conn, "Q")
            vid = create_version(conn, qid)
            mapping = {qid: {
                "family": "fixed",
                "family_approved": True,
                "edition_approved": True,
                "edition_scope": {"edition_key": "current", "edition_type": "current"},
            }}
            r1 = backfill_collections(conn, mapping)
            r2 = backfill_collections(conn, mapping)
            self.assertEqual(r1["assigned"], 1)
            self.assertEqual(r2["assigned"], 0)
            self.assertEqual(r2["skipped"], 1)

    def test_backfill_unauthorized(self) -> None:
        with connect(self.db_path) as conn:
            qid = create_question(conn, "Q")
            vid = create_version(conn, qid)
            mapping = {qid: {
                "family": "fixed",
                "family_approved": False,
                "edition_approved": False,
                "edition_scope": None,
            }}
            res = backfill_collections(conn, mapping)
            self.assertEqual(res["assigned"], 0)
            self.assertGreater(res["skipped"], 0)

    def test_backfill_unapproved_family_blocked(self) -> None:
        with connect(self.db_path) as conn:
            qid = create_question(conn, "Q")
            vid = create_version(conn, qid)
            mapping = {qid: {
                "family": "bogus",
                "family_approved": False,
                "edition_approved": False,
                "edition_scope": None,
            }}
            res = backfill_collections(conn, mapping)
            self.assertEqual(res["assigned"], 0)

    def test_backfill_preserves_data(self) -> None:
        with connect(self.db_path) as conn:
            qid = create_question(conn, "Q")
            vid = create_version(conn, qid)
            aid = create_answer(conn, vid, "A")
            mapping = {qid: {
                "family": "fixed",
                "family_approved": True,
                "edition_approved": True,
                "edition_scope": {"edition_key": "current", "edition_type": "current"},
            }}
            backfill_collections(conn, mapping)
            # answer still exists
            a = conn.execute("SELECT canonical_text FROM answers WHERE id = ?", (aid,)).fetchone()
            self.assertEqual(a["canonical_text"], "A")

    def test_foreign_keys(self) -> None:
        with connect(self.db_path) as conn:
            with self.assertRaises(sqlite3.IntegrityError):
                conn.execute("INSERT INTO editions (collection_id, edition_key, edition_type) VALUES (999, 'k', 'current')")
                conn.commit()

    def test_connection_closes(self) -> None:
        conn = connect(self.db_path)
        conn.close()
        with self.assertRaises(sqlite3.ProgrammingError):
            conn.execute("SELECT 1")

    def test_assigned_version_rejects_unassigned_question(self) -> None:
        with connect(self.db_path) as conn:
            cid = create_collection(conn, "C", "fixed")
            eid = create_edition(conn, cid, "v1", "current")
            qid = create_question(conn, "Q")
            with self.assertRaises(sqlite3.IntegrityError):
                conn.execute(
                    "INSERT INTO answer_set_versions "
                    "(question_id, version_number, collection_id, edition_id) VALUES (?,?,?,?)",
                    (qid, 1, cid, eid),
                )

    def test_partial_insert_combinations_rejected(self) -> None:
        with connect(self.db_path) as conn:
            qid = create_question(conn, "Q")
            cid = create_collection(conn, "C", "fixed")
            eid = create_edition(conn, cid, "v1", "current")
            for values in ((cid, None), (None, eid)):
                with self.assertRaises(sqlite3.IntegrityError):
                    conn.execute(
                        "INSERT INTO answer_set_versions "
                        "(question_id, version_number, collection_id, edition_id) VALUES (?,?,?,?)",
                        (qid, 1, values[0], values[1]),
                    )

    def test_partial_update_combinations_rejected(self) -> None:
        with connect(self.db_path) as conn:
            qid = create_question(conn, "Q")
            cid = create_collection(conn, "C", "fixed")
            eid = create_edition(conn, cid, "v1", "current")
            conn.execute("UPDATE questions SET collection_id = ? WHERE id = ?", (cid, qid))
            vid = create_version(conn, qid)
            conn.execute(
                "UPDATE answer_set_versions SET collection_id = ?, edition_id = ? WHERE id = ?",
                (cid, eid, vid),
            )
            with self.assertRaises(sqlite3.IntegrityError):
                conn.execute("UPDATE answer_set_versions SET edition_id = NULL WHERE id = ?", (vid,))
            with self.assertRaises(sqlite3.IntegrityError):
                conn.execute("UPDATE answer_set_versions SET collection_id = NULL WHERE id = ?", (vid,))

    def test_cross_collection_question_version_edition_rejected(self) -> None:
        with connect(self.db_path) as conn:
            c1 = create_collection(conn, "C1", "fixed")
            c2 = create_collection(conn, "C2", "fixed")
            e1 = create_edition(conn, c1, "v1", "current")
            e2 = create_edition(conn, c2, "v2", "current")
            qid = create_question(conn, "Q")
            conn.execute("UPDATE questions SET collection_id = ? WHERE id = ?", (c1, qid))
            vid = create_version(conn, qid)
            with self.assertRaises(sqlite3.IntegrityError):
                conn.execute(
                    "UPDATE answer_set_versions SET collection_id = ?, edition_id = ? WHERE id = ?",
                    (c2, e2, vid),
                )

    def test_invalid_collection_foreign_key_rejected(self) -> None:
        with connect(self.db_path) as conn:
            qid = create_question(conn, "Q")
            vid = create_version(conn, qid)
            eid = create_edition(conn, create_collection(conn, "C", "fixed"), "v1", "current")
            with self.assertRaises(sqlite3.IntegrityError):
                conn.execute(
                    "UPDATE answer_set_versions SET collection_id = 999999, edition_id = ? WHERE id = ?",
                    (eid, vid),
                )

    def test_invalid_edition_foreign_key_rejected(self) -> None:
        with connect(self.db_path) as conn:
            qid = create_question(conn, "Q")
            vid = create_version(conn, qid)
            cid = create_collection(conn, "C", "fixed")
            conn.execute("UPDATE questions SET collection_id = ? WHERE id = ?", (cid, qid))
            with self.assertRaises(sqlite3.IntegrityError):
                conn.execute(
                    "UPDATE answer_set_versions SET collection_id = ?, edition_id = 999999 WHERE id = ?",
                    (cid, vid),
                )

    def test_valid_legacy_and_assigned_states(self) -> None:
        with connect(self.db_path) as conn:
            qid = create_question(conn, "Q")
            legacy_vid = create_version(conn, qid)
            conn.execute(
                "UPDATE answer_set_versions SET collection_id = NULL, edition_id = NULL WHERE id = ?",
                (legacy_vid,),
            )
            cid = create_collection(conn, "C", "fixed")
            eid = create_edition(conn, cid, "v1", "current")
            conn.execute("UPDATE questions SET collection_id = ? WHERE id = ?", (cid, qid))
            conn.execute(
                "UPDATE answer_set_versions SET collection_id = ?, edition_id = ? WHERE id = ?",
                (cid, eid, legacy_vid),
            )
            self.assertTrue(validate_collection_consistency(conn, legacy_vid))

    def test_backfill_conflicting_assignment_rolls_back(self) -> None:
        with connect(self.db_path) as conn:
            qid = create_question(conn, "Q")
            c1 = create_collection(conn, "C1", "fixed", source_question_id=qid)
            c2 = create_collection(conn, "C2", "fixed")
            conn.execute("UPDATE questions SET collection_id = ? WHERE id = ?", (c1, qid))
            conn.execute("UPDATE questions SET collection_id = ? WHERE id = ?", (c2, qid))
            mapping = {qid: {
                "family": "fixed",
                "family_approved": True,
                "edition_approved": True,
                "edition_scope": {"edition_key": "v1", "edition_type": "current"},
            }}
            with self.assertRaises(ValueError):
                backfill_collections(conn, mapping)

    def test_backfill_mid_operation_failure_rolls_back_and_retry_succeeds(self) -> None:
        with connect(self.db_path) as conn:
            q1 = create_question(conn, "Q1")
            q2 = create_question(conn, "Q2")
            mapping = {
                q1: {"family": "fixed", "family_approved": True, "edition_approved": True,
                      "edition_scope": {"edition_key": "v1", "edition_type": "current"}},
                q2: {"family": "fixed", "family_approved": True, "edition_approved": True,
                      "edition_scope": {"edition_key": "v1", "edition_type": "current"}},
            }
            original = __import__("collection_identity").create_collection
            calls = 0
            def fail_second(*args, **kwargs):
                nonlocal calls
                calls += 1
                if calls == 2:
                    raise RuntimeError("injected failure")
                return original(*args, **kwargs)
            with patch("collection_identity.create_collection", side_effect=fail_second):
                with self.assertRaises(RuntimeError):
                    backfill_collections(conn, mapping)
            self.assertIsNone(get_collection(conn, 1))
            res = backfill_collections(conn, mapping)
            self.assertEqual(res["assigned"], 2)

    def test_approved_family_with_unresolved_scope_is_skipped(self) -> None:
        with connect(self.db_path) as conn:
            qid = create_question(conn, "Q")
            mapping = {qid: {"family": "fixed", "family_approved": True,
                             "edition_approved": True, "edition_scope": None}}
            res = backfill_collections(conn, mapping)
            self.assertEqual(res["assigned"], 0)
            self.assertIn("unresolved edition scope", res["skipped_mappings"][0]["reason"])

    def test_public_edition_predecessor_cycle_rejected(self) -> None:
        with connect(self.db_path) as conn:
            cid = create_collection(conn, "C", "fixed")
            e1 = create_edition(conn, cid, "v1", "current")
            e2 = create_edition(conn, cid, "v2", "current", predecessor_edition_id=e1)
            with self.assertRaises(ValueError):
                update_edition_predecessor(conn, e1, e2)

    def test_correction_rejects_wrong_edition(self) -> None:
        with connect(self.db_path) as conn:
            cid = create_collection(conn, "C", "fixed")
            e1 = create_edition(conn, cid, "2024", "annual_event")
            e2 = create_edition(conn, cid, "2025", "annual_event", predecessor_edition_id=e1)
            qid = create_question(conn, "Q")
            conn.execute("UPDATE questions SET collection_id = ? WHERE id = ?", (cid, qid))
            v1 = create_version(conn, qid, edition_id=e1)
            conn.execute("UPDATE answer_set_versions SET collection_id = ?, edition_id = ? WHERE id = ?", (cid, e1, v1))
            aid1 = create_answer(conn, v1, "A", description="sitelinks: 10")
            score_version(conn, v1)
            conn.execute("UPDATE answers SET is_selected_gem = 1 WHERE id = ?", (aid1,))
            update_version_status(conn, v1, "review")
            update_version_status(conn, v1, "approved")
            out_dir = str(Path(self.temp_dir.name) / "release1")
            first = release_with_lineage(
                conn, v1, "r1", out_dir, release_type="successor",
                parent_release_id=None,
            )
            v2 = create_version(conn, qid, edition_id=e2)
            conn.execute("UPDATE answer_set_versions SET collection_id = ?, edition_id = ? WHERE id = ?", (cid, e2, v2))
            aid2 = create_answer(conn, v2, "B", description="sitelinks: 10")
            score_version(conn, v2)
            conn.execute("UPDATE answers SET is_selected_gem = 1 WHERE id = ?", (aid2,))
            update_version_status(conn, v2, "review")
            update_version_status(conn, v2, "approved")
            with self.assertRaises(ValueError):
                release_with_lineage(
                    conn, v2, "r2", str(Path(self.temp_dir.name) / "release2"),
                    release_type="correction",
                    parent_release_id=first["release_id"],
                )

    def test_restoration_uses_original_version_and_is_not_repeatable(self) -> None:
        with connect(self.db_path) as conn:
            cid = create_collection(conn, "C", "fixed")
            eid = create_edition(conn, cid, "v1", "current")
            qid = create_question(conn, "Q")
            conn.execute("UPDATE questions SET collection_id = ? WHERE id = ?", (cid, qid))
            vid = create_version(conn, qid)
            conn.execute("UPDATE answer_set_versions SET collection_id = ?, edition_id = ? WHERE id = ?", (cid, eid, vid))
            aid = create_answer(conn, vid, "A", description="sitelinks: 10")
            score_version(conn, vid)
            conn.execute("UPDATE answers SET is_selected_gem = 1 WHERE id = ?", (aid,))
            update_version_status(conn, vid, "review")
            update_version_status(conn, vid, "approved")
            out_dir = str(Path(self.temp_dir.name) / "restore")
            original = release_with_lineage(conn, vid, "r1", out_dir, release_type="successor")
            rid = original["release_id"]
            self.assertTrue(withdraw_release(conn, rid))

            restored = release_with_lineage(
                conn, vid + 999999, "r1-restored", out_dir,
                release_type="restoration", restored_from=rid,
            )
            self.assertTrue(restored["ok"])
            release_row = conn.execute(
                "SELECT version_id FROM answer_set_releases WHERE id = ?", (restored["release_id"],)
            ).fetchone()
            self.assertEqual(release_row["version_id"], vid)

            with self.assertRaises(ValueError):
                release_with_lineage(
                    conn, vid, "r1-restored-2", out_dir,
                    release_type="restoration", restored_from=rid,
                )

    def test_active_release_restoration_rejected(self) -> None:
        with connect(self.db_path) as conn:
            cid = create_collection(conn, "C", "fixed")
            eid = create_edition(conn, cid, "v1", "current")
            qid = create_question(conn, "Q")
            conn.execute("UPDATE questions SET collection_id = ? WHERE id = ?", (cid, qid))
            vid = create_version(conn, qid)
            conn.execute("UPDATE answer_set_versions SET collection_id = ?, edition_id = ? WHERE id = ?", (cid, eid, vid))
            aid = create_answer(conn, vid, "A", description="sitelinks: 10")
            score_version(conn, vid)
            conn.execute("UPDATE answers SET is_selected_gem = 1 WHERE id = ?", (aid,))
            update_version_status(conn, vid, "review")
            update_version_status(conn, vid, "approved")
            original = release_with_lineage(
                conn, vid, "r1", str(Path(self.temp_dir.name) / "active"),
                release_type="successor",
            )
            with self.assertRaises(ValueError):
                release_with_lineage(
                    conn, vid, "bad-restore", str(Path(self.temp_dir.name) / "active"),
                    release_type="restoration", restored_from=original["release_id"],
                )


if __name__ == "__main__":
    unittest.main()
