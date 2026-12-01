"""R6.10.2 migration-safety and version/collection integrity tests.

Every test here runs against a disposable temporary database.  The active
research database is never opened, upgraded, or modified.
"""
from __future__ import annotations

import sqlite3
import sys
import tempfile
import unittest
from pathlib import Path

SCRIPTS_DIR = Path(__file__).resolve().parents[1] / "scripts"
sys.path.insert(0, str(SCRIPTS_DIR))

from research_db import (  # noqa: E402
    DatabaseError,
    MIGRATIONS,
    Migration,
    _apply_one,
    _assert_counts_unchanged,
    _ensure_migration_table,
    _foreign_keys_enabled,
    _set_foreign_keys,
    apply_migration,
    connect,
    current_schema_version,
    initialize_database,
    upgrade_database,
)
from questions import (  # noqa: E402
    create_question,
    create_version,
    get_question,
    get_version,
    list_versions,
)
from collection_identity import (  # noqa: E402
    create_collection,
    create_edition,
    validate_collection_consistency,
)

LATEST_VERSION = max(m.version for m in MIGRATIONS)
V6_MIGRATIONS = [m for m in MIGRATIONS if m.version <= 6]
V12_MIGRATIONS = [m for m in MIGRATIONS if m.version <= 12]
V13_MIGRATIONS = [m for m in MIGRATIONS if m.version <= 13]

DEPENDENT_TABLES = (
    "questions",
    "answer_set_versions",
    "answers",
    "answer_aliases",
    "answer_rarity",
    "gem_selections",
)


def _counts(conn, tables=DEPENDENT_TABLES):
    result = {}
    for table in tables:
        try:
            result[table] = int(
                conn.execute("SELECT COUNT(*) FROM %s" % table).fetchone()[0]
            )
        except sqlite3.OperationalError:
            result[table] = None
    return result


def seed_v6(conn, question_count=3, answers_per_version=3):
    """Populate a v6 database with rows that cascade from answer_set_versions."""
    for qi in range(question_count):
        cursor = conn.execute(
            "INSERT INTO questions (prompt, description, status) VALUES (?, ?, ?)",
            ("Question %d" % qi, "desc", "draft"),
        )
        qid = int(cursor.lastrowid)
        cursor = conn.execute(
            "INSERT INTO answer_set_versions (question_id, version_number, status) "
            "VALUES (?, ?, ?)",
            (qid, 1, "draft"),
        )
        vid = int(cursor.lastrowid)
        first_aid = None
        for ai in range(answers_per_version):
            cursor = conn.execute(
                "INSERT INTO answers (version_id, canonical_text, normalized_text) "
                "VALUES (?, ?, ?)",
                (vid, "Answer %d-%d" % (qi, ai), "answer %d-%d" % (qi, ai)),
            )
            aid = int(cursor.lastrowid)
            if first_aid is None:
                first_aid = aid
            conn.execute(
                "INSERT INTO answer_aliases (answer_id, alias_text, normalized_alias) "
                "VALUES (?, ?, ?)",
                (aid, "alias %d-%d" % (qi, ai), "alias %d-%d" % (qi, ai)),
            )
            conn.execute(
                "INSERT INTO answer_rarity "
                "(answer_id, scoring_method, tier_level, tier_name, pct, rank, total) "
                "VALUES (?, ?, ?, ?, ?, ?, ?)",
                (aid, "test", 1, "common", 0.5, 1, 10),
            )
        if first_aid is not None:
            conn.execute(
                "INSERT INTO gem_selections (version_id, answer_id, method) "
                "VALUES (?, ?, ?)",
                (vid, first_aid, "test"),
            )
    conn.commit()


class MigrationSafetyTests(unittest.TestCase):
    def setUp(self) -> None:
        self.temp_dir = tempfile.TemporaryDirectory()
        self.root = Path(self.temp_dir.name)
        self.db_path = self.root / "research.sqlite"
        self.backup_dir = self.root / "backups"

    def tearDown(self) -> None:
        self.temp_dir.cleanup()

    def _make_v6_with_data(self):
        initialize_database(self.db_path, migrations=V6_MIGRATIONS)
        with connect(self.db_path) as conn:
            seed_v6(conn)
            before = _counts(conn)
            versions = conn.execute(
                "SELECT id, version_number FROM answer_set_versions"
            ).fetchall()
        return before, versions

    def test_v6_to_latest_preserves_all_dependent_rows(self) -> None:
        before, legacy_versions = self._make_v6_with_data()
        self.assertEqual(before["questions"], 3)
        self.assertEqual(before["answers"], 9)
        self.assertEqual(before["answer_aliases"], 9)
        self.assertEqual(before["answer_rarity"], 9)
        self.assertEqual(before["gem_selections"], 3)

        report = upgrade_database(self.db_path, backup_dir=self.backup_dir)

        self.assertTrue(report["ok"], report)
        self.assertEqual(report["pre_version"], 6)
        self.assertEqual(report["post_version"], LATEST_VERSION)
        self.assertEqual(report["post_integrity"], "ok")
        self.assertEqual(report["post_fk_violations"], 0)
        self.assertTrue(report["row_counts_preserved"], report)
        self.assertTrue(report["backup_validated"])
        self.assertTrue(Path(report["backup_path"]).exists())

        with connect(self.db_path) as conn:
            after = _counts(conn)
            self.assertEqual(after, before)
            self.assertEqual(current_schema_version(conn), LATEST_VERSION)
            self.assertTrue(_foreign_keys_enabled(conn))
            self.assertEqual(
                conn.execute("PRAGMA integrity_check").fetchone()[0], "ok"
            )
            self.assertEqual(conn.execute("PRAGMA foreign_key_check").fetchall(), [])
            # Legacy versions stay legacy (both identities NULL); the migration
            # must not invent collection/edition assignments.
            rows = conn.execute(
                "SELECT id, version_number, collection_id, edition_id "
                "FROM answer_set_versions ORDER BY id"
            ).fetchall()
            self.assertEqual(len(rows), len(legacy_versions))
            for row in rows:
                self.assertIsNone(row["collection_id"])
                self.assertIsNone(row["edition_id"])
                self.assertEqual(row["version_number"], 1)

    def test_upgrade_is_idempotent_after_success(self) -> None:
        self._make_v6_with_data()
        first = upgrade_database(self.db_path, backup_dir=self.backup_dir)
        self.assertTrue(first["ok"], first)
        second = upgrade_database(self.db_path, backup_dir=self.backup_dir)
        self.assertTrue(second["ok"], second)
        self.assertFalse(second["upgraded"])
        self.assertEqual(second["post_version"], LATEST_VERSION)
        self.assertEqual(second["message"], "no pending migrations")

    def test_fresh_database_is_latest_and_integrity_clean(self) -> None:
        version = initialize_database(self.db_path)
        self.assertEqual(version, LATEST_VERSION)
        with connect(self.db_path) as conn:
            self.assertTrue(_foreign_keys_enabled(conn))
            self.assertEqual(
                conn.execute("PRAGMA integrity_check").fetchone()[0], "ok"
            )
            self.assertEqual(conn.execute("PRAGMA foreign_key_check").fetchall(), [])
            triggers = {
                row["name"]
                for row in conn.execute(
                    "SELECT name FROM sqlite_master WHERE type='trigger'"
                ).fetchall()
            }
            self.assertIn("trg_assigned_question_version_insert", triggers)
            self.assertIn("trg_assigned_question_version_update", triggers)

    def test_v12_database_upgrades_to_latest(self) -> None:
        initialize_database(self.db_path, migrations=V12_MIGRATIONS)
        with connect(self.db_path) as conn:
            self.assertEqual(current_schema_version(conn), 12)
        version = initialize_database(self.db_path)
        self.assertEqual(version, LATEST_VERSION)
        with connect(self.db_path) as conn:
            self.assertTrue(_foreign_keys_enabled(conn))

    def test_v13_database_upgrades_to_latest(self) -> None:
        initialize_database(self.db_path, migrations=V13_MIGRATIONS)
        with connect(self.db_path) as conn:
            self.assertEqual(current_schema_version(conn), 13)
        version = initialize_database(self.db_path)
        self.assertEqual(version, LATEST_VERSION)

    def test_rebuild_keeps_dependent_rows_with_fk_disabled(self) -> None:
        """The v12/v13 rebuild must not cascade-delete dependent rows."""
        before, _ = self._make_v6_with_data()
        initialize_database(self.db_path)
        with connect(self.db_path) as conn:
            self.assertEqual(_counts(conn), before)

    def test_foreign_keys_are_restored_even_when_rebuild_fails(self) -> None:
        self._make_v6_with_data()
        bad = Migration(
            version=12,
            name="broken_rebuild",
            statements=(
                "DROP TABLE answer_set_versions",
                "CREATE TABLE answer_set_versions_v12_fail (id INTEGER PRIMARY KEY)",
                "INSERT INTO missing_table (x) VALUES (1)",
            ),
        )
        conn = connect(self.db_path)
        try:
            with self.assertRaises(DatabaseError):
                apply_migration(conn, bad)
        finally:
            conn.close()

        with connect(self.db_path) as conn:
            self.assertEqual(current_schema_version(conn), 6)
            self.assertTrue(_foreign_keys_enabled(conn))
            self.assertEqual(
                conn.execute("PRAGMA integrity_check").fetchone()[0], "ok"
            )
            self.assertIsNotNone(
                conn.execute(
                    "SELECT name FROM sqlite_master WHERE type='table' "
                    "AND name='answer_set_versions'"
                ).fetchone()
            )

    def test_rebuild_refuses_to_start_inside_transaction(self) -> None:
        self._make_v6_with_data()
        bad = Migration(
            version=12,
            name="in_transaction",
            statements=("SELECT 1",),
        )
        conn = connect(self.db_path)
        try:
            conn.execute("BEGIN")
            with self.assertRaises(DatabaseError):
                _apply_one(conn, bad)
            conn.rollback()
        finally:
            conn.close()

    def test_set_foreign_keys_inside_transaction_raises(self) -> None:
        initialize_database(self.db_path)
        conn = connect(self.db_path)
        try:
            conn.execute("BEGIN")
            with self.assertRaises(DatabaseError):
                _set_foreign_keys(conn, False)
            conn.rollback()
            self.assertTrue(_foreign_keys_enabled(conn))
        finally:
            conn.close()

    def test_synthetic_rebuild_preserves_children(self) -> None:
        conn = connect(self.db_path)
        try:
            _ensure_migration_table(conn)
            conn.execute(
                "CREATE TABLE parent (id INTEGER PRIMARY KEY, name TEXT NOT NULL)"
            )
            conn.execute(
                "CREATE TABLE child (id INTEGER PRIMARY KEY, "
                "parent_id INTEGER NOT NULL REFERENCES parent (id) ON DELETE CASCADE)"
            )
            conn.execute("INSERT INTO parent (id, name) VALUES (1, 'p')")
            for i in range(5):
                conn.execute(
                    "INSERT INTO child (id, parent_id) VALUES (?, 1)", (i + 1,)
                )
            conn.execute(
                "INSERT INTO schema_migrations (version, name, applied_at) "
                "VALUES (11, 'synthetic', datetime('now'))"
            )
            conn.commit()
        finally:
            conn.close()

        rebuild = Migration(
            version=12,
            name="synthetic_rebuild",
            statements=(
                "CREATE TABLE parent_new (id INTEGER PRIMARY KEY, name TEXT NOT NULL)",
                "INSERT INTO parent_new (id, name) SELECT id, name FROM parent",
                "DROP TABLE parent",
                "ALTER TABLE parent_new RENAME TO parent",
                "INSERT INTO schema_migrations (version, name, applied_at) "
                "VALUES (12, 'synthetic_rebuild', ?)",
            ),
        )
        conn = connect(self.db_path)
        try:
            self.assertTrue(apply_migration(conn, rebuild))
            self.assertTrue(_foreign_keys_enabled(conn))
            self.assertEqual(
                conn.execute("SELECT COUNT(*) FROM child").fetchone()[0], 5
            )
            self.assertEqual(
                conn.execute("PRAGMA integrity_check").fetchone()[0], "ok"
            )
            self.assertEqual(conn.execute("PRAGMA foreign_key_check").fetchall(), [])
        finally:
            conn.close()

    def test_assert_counts_unchanged_detects_loss(self) -> None:
        migration = Migration(version=12, name="x", statements=())
        with self.assertRaises(DatabaseError):
            _assert_counts_unchanged(
                {"answers": 4}, {"answers": 0}, migration
            )

    def test_failed_guard_migration_leaves_previous_version_intact(self) -> None:
        initialize_database(self.db_path, migrations=V13_MIGRATIONS)
        bad = Migration(
            version=14,
            name="bad_guard",
            statements=(
                "INSERT INTO missing_table (x) VALUES (1)",
                "INSERT INTO schema_migrations (version, name, applied_at) "
                "VALUES (14, 'bad_guard', ?)",
            ),
        )
        with self.assertRaises(DatabaseError):
            initialize_database(
                self.db_path, migrations=tuple(V13_MIGRATIONS) + (bad,)
            )
        with connect(self.db_path) as conn:
            self.assertEqual(current_schema_version(conn), 13)
            self.assertTrue(_foreign_keys_enabled(conn))
            self.assertEqual(
                conn.execute("PRAGMA integrity_check").fetchone()[0], "ok"
            )
            self.assertIsNone(
                conn.execute(
                    "SELECT name FROM sqlite_master WHERE type='trigger' "
                    "AND name='trg_assigned_question_version_insert'"
                ).fetchone()
            )


class VersionCounterRepairTests(unittest.TestCase):
    def setUp(self) -> None:
        self.temp_dir = tempfile.TemporaryDirectory()
        self.db_path = Path(self.temp_dir.name) / "versions.sqlite"

    def tearDown(self) -> None:
        self.temp_dir.cleanup()

    def test_v14_repairs_stale_counter_from_persisted_versions(self) -> None:
        initialize_database(self.db_path, migrations=V13_MIGRATIONS)
        with connect(self.db_path) as conn:
            cursor = conn.execute(
                "INSERT INTO questions (prompt, next_version_number) VALUES ('Q', 1)"
            )
            qid = int(cursor.lastrowid)
            conn.execute(
                "INSERT INTO answer_set_versions (question_id, version_number) "
                "VALUES (?, 1)",
                (qid,),
            )
            conn.execute(
                "INSERT INTO answer_set_versions (question_id, version_number) "
                "VALUES (?, 2)",
                (qid,),
            )

        initialize_database(self.db_path)
        with connect(self.db_path) as conn:
            self.assertEqual(current_schema_version(conn), LATEST_VERSION)
            counter = conn.execute(
                "SELECT next_version_number FROM questions WHERE id = ?", (qid,)
            ).fetchone()[0]
            self.assertEqual(counter, 3)
            self.assertEqual(
                conn.execute(
                    "SELECT COUNT(*) FROM answer_set_versions WHERE question_id = ?",
                    (qid,),
                ).fetchone()[0],
                2,
            )
            vid = create_version(conn, qid)
            self.assertEqual(get_version(conn, vid)["version_number"], 3)

    def test_stale_counter_repaired_at_runtime(self) -> None:
        initialize_database(self.db_path)
        with connect(self.db_path) as conn:
            qid = create_question(conn, "Q")
            v1 = create_version(conn, qid)
            self.assertEqual(get_version(conn, v1)["version_number"], 1)
            conn.execute(
                "UPDATE questions SET next_version_number = 1 WHERE id = ?", (qid,)
            )
            v2 = create_version(conn, qid)
            self.assertEqual(get_version(conn, v2)["version_number"], 2)
            self.assertEqual(get_question(conn, qid)["next_version_number"], 3)

    def test_sequential_versions_across_reopened_connection(self) -> None:
        initialize_database(self.db_path)
        with connect(self.db_path) as conn:
            qid = create_question(conn, "Q")
            self.assertEqual(get_version(conn, create_version(conn, qid))["version_number"], 1)
        with connect(self.db_path) as conn:
            self.assertEqual(get_version(conn, create_version(conn, qid))["version_number"], 2)
        with connect(self.db_path) as conn:
            self.assertEqual(get_version(conn, create_version(conn, qid))["version_number"], 3)
            self.assertEqual([v["version_number"] for v in list_versions(conn, qid)], [1, 2, 3])
            self.assertEqual(get_question(conn, qid)["next_version_number"], 4)

    def test_deleted_version_number_is_not_reused(self) -> None:
        initialize_database(self.db_path)
        with connect(self.db_path) as conn:
            qid = create_question(conn, "Q")
            create_version(conn, qid)
            v2 = create_version(conn, qid)
            conn.execute("DELETE FROM answer_set_versions WHERE id = ?", (v2,))
            v3 = create_version(conn, qid)
            self.assertEqual(get_version(conn, v3)["version_number"], 3)
            self.assertEqual(
                [v["version_number"] for v in list_versions(conn, qid)], [1, 3]
            )

    def test_legacy_v6_question_and_version_functions_still_work(self) -> None:
        initialize_database(self.db_path, migrations=V6_MIGRATIONS)
        with connect(self.db_path) as conn:
            qid = create_question(conn, "Legacy Q")
            v1 = create_version(conn, qid)
            v2 = create_version(conn, qid)
            first = get_version(conn, v1)
            self.assertEqual(first["version_number"], 1)
            self.assertNotIn("collection_id", first)
            self.assertEqual(get_version(conn, v2)["version_number"], 2)

    def test_existing_history_is_not_overwritten(self) -> None:
        initialize_database(self.db_path)
        with connect(self.db_path) as conn:
            qid = create_question(conn, "Q")
            first = create_version(conn, qid, change_note="first")
            before = get_version(conn, first)
            create_version(conn, qid, change_note="second")
            after = get_version(conn, first)
            self.assertEqual(before, after)
            self.assertEqual(after["change_note"], "first")


class VersionCollectionInheritanceTests(unittest.TestCase):
    def setUp(self) -> None:
        self.temp_dir = tempfile.TemporaryDirectory()
        self.db_path = Path(self.temp_dir.name) / "inherit.sqlite"
        initialize_database(self.db_path)

    def tearDown(self) -> None:
        self.temp_dir.cleanup()

    def test_version_inherits_collection_and_edition(self) -> None:
        with connect(self.db_path) as conn:
            cid = create_collection(conn, "C", "fixed")
            eid = create_edition(conn, cid, "v1", "current")
            qid = create_question(conn, "Q", collection_id=cid)
            vid = create_version(conn, qid)
            version = get_version(conn, vid)
            self.assertEqual(version["collection_id"], cid)
            self.assertEqual(version["edition_id"], eid)
            self.assertTrue(validate_collection_consistency(conn, vid))

    def test_current_edition_preferred_when_several_exist(self) -> None:
        with connect(self.db_path) as conn:
            cid = create_collection(conn, "C", "annual")
            create_edition(conn, cid, "2024", "annual_event")
            current = create_edition(conn, cid, "current", "current")
            qid = create_question(conn, "Q", collection_id=cid)
            vid = create_version(conn, qid)
            self.assertEqual(get_version(conn, vid)["edition_id"], current)

    def test_ambiguous_editions_require_explicit_choice(self) -> None:
        with connect(self.db_path) as conn:
            cid = create_collection(conn, "C", "annual")
            create_edition(conn, cid, "2024", "annual_event")
            create_edition(conn, cid, "2025", "annual_event")
            qid = create_question(conn, "Q", collection_id=cid)
            with self.assertRaises(ValueError):
                create_version(conn, qid)

    def test_explicit_edition_resolves_ambiguity(self) -> None:
        with connect(self.db_path) as conn:
            cid = create_collection(conn, "C", "annual")
            create_edition(conn, cid, "2024", "annual_event")
            eid = create_edition(conn, cid, "2025", "annual_event")
            qid = create_question(conn, "Q", collection_id=cid)
            vid = create_version(conn, qid, edition_id=eid)
            self.assertEqual(get_version(conn, vid)["edition_id"], eid)

    def test_edition_from_another_collection_is_rejected(self) -> None:
        with connect(self.db_path) as conn:
            c1 = create_collection(conn, "C1", "fixed")
            c2 = create_collection(conn, "C2", "fixed")
            foreign = create_edition(conn, c2, "v1", "current")
            qid = create_question(conn, "Q", collection_id=c1)
            with self.assertRaises(ValueError):
                create_version(conn, qid, edition_id=foreign)

    def test_missing_edition_is_rejected(self) -> None:
        with connect(self.db_path) as conn:
            cid = create_collection(conn, "C", "fixed")
            qid = create_question(conn, "Q", collection_id=cid)
            with self.assertRaises(ValueError):
                create_version(conn, qid)

    def test_edition_on_unassigned_question_is_rejected(self) -> None:
        with connect(self.db_path) as conn:
            cid = create_collection(conn, "C", "fixed")
            eid = create_edition(conn, cid, "v1", "current")
            qid = create_question(conn, "Q")
            with self.assertRaises(ValueError):
                create_version(conn, qid, edition_id=eid)

    def test_create_question_validates_collection(self) -> None:
        with connect(self.db_path) as conn:
            with self.assertRaises(ValueError):
                create_question(conn, "Q", collection_id=999999)
            qid = create_question(conn, "Q")
            self.assertIsNone(get_question(conn, qid)["collection_id"])

    def test_legacy_question_versions_remain_allowed(self) -> None:
        with connect(self.db_path) as conn:
            qid = create_question(conn, "Legacy")
            vid = create_version(conn, qid)
            self.assertIsNone(get_version(conn, vid)["collection_id"])
            self.assertIsNone(get_version(conn, vid)["edition_id"])
            self.assertTrue(validate_collection_consistency(conn, vid))
            # Direct legacy insert (both identities NULL) stays valid.
            cursor = conn.execute(
                "INSERT INTO answer_set_versions (question_id, version_number) "
                "VALUES (?, ?)",
                (qid, 2),
            )
            self.assertIsNotNone(cursor.lastrowid)

    def test_guard_blocks_assigned_question_null_version(self) -> None:
        with connect(self.db_path) as conn:
            cid = create_collection(conn, "C", "fixed")
            create_edition(conn, cid, "v1", "current")
            qid = create_question(conn, "Q", collection_id=cid)
            with self.assertRaises(sqlite3.IntegrityError):
                conn.execute(
                    "INSERT INTO answer_set_versions (question_id, version_number) "
                    "VALUES (?, 1)",
                    (qid,),
                )

    def test_guard_allows_explicit_assignment(self) -> None:
        with connect(self.db_path) as conn:
            cid = create_collection(conn, "C", "fixed")
            eid = create_edition(conn, cid, "v1", "current")
            qid = create_question(conn, "Q", collection_id=cid)
            cursor = conn.execute(
                "INSERT INTO answer_set_versions "
                "(question_id, version_number, collection_id, edition_id) "
                "VALUES (?, 1, ?, ?)",
                (qid, cid, eid),
            )
            self.assertIsNotNone(cursor.lastrowid)

    def test_guard_blocks_update_to_null_identity(self) -> None:
        with connect(self.db_path) as conn:
            cid = create_collection(conn, "C", "fixed")
            create_edition(conn, cid, "v1", "current")
            qid = create_question(conn, "Q", collection_id=cid)
            vid = create_version(conn, qid)
            with self.assertRaises(sqlite3.IntegrityError):
                conn.execute(
                    "UPDATE answer_set_versions SET collection_id = NULL, "
                    "edition_id = NULL WHERE id = ?",
                    (vid,),
                )


class ValidatorTests(unittest.TestCase):
    def setUp(self) -> None:
        self.temp_dir = tempfile.TemporaryDirectory()
        self.db_path = Path(self.temp_dir.name) / "validator.sqlite"

    def tearDown(self) -> None:
        self.temp_dir.cleanup()

    def _v13_bad_state(self):
        """Build an invalid assigned-question/NULL-version state before v14."""
        initialize_database(self.db_path, migrations=V13_MIGRATIONS)
        conn = connect(self.db_path)
        try:
            cid = create_collection(conn, "C", "fixed")
            create_edition(conn, cid, "v1", "current")
            qid = create_question(conn, "Q", collection_id=cid)
            cursor = conn.execute(
                "INSERT INTO answer_set_versions (question_id, version_number) "
                "VALUES (?, 1)",
                (qid,),
            )
            vid = int(cursor.lastrowid)
        finally:
            conn.close()
        return vid

    def test_validator_rejects_assigned_question_null_version(self) -> None:
        vid = self._v13_bad_state()
        initialize_database(self.db_path)
        with connect(self.db_path) as conn:
            self.assertFalse(validate_collection_consistency(conn, vid))

    def test_validator_rejects_missing_version(self) -> None:
        initialize_database(self.db_path)
        with connect(self.db_path) as conn:
            self.assertFalse(validate_collection_consistency(conn, 99999))

    def test_validator_rejects_wrong_edition_collection(self) -> None:
        initialize_database(self.db_path, migrations=V13_MIGRATIONS)
        conn = connect(self.db_path)
        try:
            # The v13 insert trigger would reject this deliberately invalid
            # row; drop it so the validator itself can be exercised.
            conn.execute("DROP TRIGGER trg_version_collection_insert")
            c1 = create_collection(conn, "C1", "fixed")
            c2 = create_collection(conn, "C2", "fixed")
            e2 = create_edition(conn, c2, "v2", "current")
            qid = create_question(conn, "Q", collection_id=c1)
            cursor = conn.execute(
                "INSERT INTO answer_set_versions "
                "(question_id, version_number, collection_id, edition_id) "
                "VALUES (?, 1, ?, ?)",
                (qid, c1, e2),
            )
            vid = int(cursor.lastrowid)
        finally:
            conn.close()
        initialize_database(self.db_path)
        with connect(self.db_path) as conn:
            self.assertFalse(validate_collection_consistency(conn, vid))


if __name__ == "__main__":
    unittest.main()
