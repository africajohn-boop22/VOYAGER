"""Tests for data integrity and duplicate detection (R3.5)."""
from __future__ import annotations

import sqlite3
import sys
import tempfile
import unittest
from pathlib import Path

SCRIPTS_DIR = Path(__file__).resolve().parents[1] / "scripts"
sys.path.insert(0, str(SCRIPTS_DIR))

from entities import (  # noqa: E402
    add_alias,
    add_identifier,
    create_entity,
    delete_entity,
    get_entity,
)
from knowledge import create_category, create_relationship  # noqa: E402
from integrity import (  # noqa: E402
    IntegrityError,
    MergeConflictError,
    MergeError,
    find_duplicate_candidates,
    inspect_conflicts,
    merge_entities,
)
from knowledge import create_category, assign_category  # noqa: E402
from research_db import connect, initialize_database  # noqa: E402
from sources import associate_source, create_source  # noqa: E402


class DupTests(unittest.TestCase):
    def setUp(self) -> None:
        self.temp_dir = tempfile.TemporaryDirectory()
        self.db_path = Path(self.temp_dir.name) / "d.sqlite"
        initialize_database(self.db_path)

    def tearDown(self) -> None:
        self.temp_dir.cleanup()

    def test_exact_name_match(self) -> None:
        with connect(self.db_path) as conn:
            a = create_entity(conn, "Earth")
            b = create_entity(conn, "Earth")
            cands = find_duplicate_candidates(conn, a)
            ids = [c["entity_id"] for c in cands]
            self.assertIn(b, ids)

    def test_case_whitespace_normalization(self) -> None:
        with connect(self.db_path) as conn:
            a = create_entity(conn, "  Earth  ")
            b = create_entity(conn, "earth")
            cands = find_duplicate_candidates(conn, a)
            self.assertIn(b, [c["entity_id"] for c in cands])

    def test_alias_match(self) -> None:
        with connect(self.db_path) as conn:
            from entities import add_alias

            a = create_entity(conn, "A")
            b = create_entity(conn, "B")
            add_alias(conn, a, "shared")
            add_alias(conn, b, "shared")
            cands = find_duplicate_candidates(conn, a)
            self.assertIn(b, [c["entity_id"] for c in cands])
            self.assertTrue(any(e["kind"] == "alias" for c in cands if c["entity_id"] == b for e in c["evidence"]))

    def test_identifier_match_not_possible_by_schema(self) -> None:
        # UNIQUE(source, identifier) prevents shared identifiers; detection
        # still runs without error and excludes self.
        with connect(self.db_path) as conn:
            from entities import add_identifier

            a = create_entity(conn, "A")
            b = create_entity(conn, "B")
            add_identifier(conn, a, "src", "Q1")
            add_identifier(conn, b, "src", "Q2")
            cands = find_duplicate_candidates(conn, a)
            self.assertNotIn(a, [c["entity_id"] for c in cands])

    def test_same_value_different_source_no_match(self) -> None:
        with connect(self.db_path) as conn:
            from entities import add_identifier

            a = create_entity(conn, "A")
            b = create_entity(conn, "B")
            add_identifier(conn, a, "src1", "Q1")
            add_identifier(conn, b, "src2", "Q1")
            cands = find_duplicate_candidates(conn, a)
            self.assertNotIn(b, [c["entity_id"] for c in cands])

    def test_different_identifiers_no_match(self) -> None:
        with connect(self.db_path) as conn:
            from entities import add_identifier

            a = create_entity(conn, "A")
            b = create_entity(conn, "B")
            add_identifier(conn, a, "src", "Q1")
            add_identifier(conn, b, "src", "Q2")
            cands = find_duplicate_candidates(conn, a)
            self.assertNotIn(b, [c["entity_id"] for c in cands])

    def test_no_match(self) -> None:
        with connect(self.db_path) as conn:
            a = create_entity(conn, "A")
            create_entity(conn, "B")
            cands = find_duplicate_candidates(conn, a)
            self.assertEqual(cands, [])

    def test_self_exclusion(self) -> None:
        with connect(self.db_path) as conn:
            a = create_entity(conn, "A")
            cands = find_duplicate_candidates(conn, a)
            self.assertNotIn(a, [c["entity_id"] for c in cands])

    def test_multiple_candidates_deterministic(self) -> None:
        with connect(self.db_path) as conn:
            a = create_entity(conn, "X")
            b = create_entity(conn, "X")
            c = create_entity(conn, "X")
            cands = find_duplicate_candidates(conn, a)
            ids = [c["entity_id"] for c in cands]
            self.assertEqual(ids, sorted(ids))
            self.assertEqual(set(ids), {b, c})

    def test_does_not_modify(self) -> None:
        with connect(self.db_path) as conn:
            a = create_entity(conn, "A")
            b = create_entity(conn, "A")
            before = conn.execute("SELECT COUNT(*) FROM entities").fetchone()[0]
            find_duplicate_candidates(conn, a)
            after = conn.execute("SELECT COUNT(*) FROM entities").fetchone()[0]
            self.assertEqual(before, after)


class ConflictTests(unittest.TestCase):
    def setUp(self) -> None:
        self.temp_dir = tempfile.TemporaryDirectory()
        self.db_path = Path(self.temp_dir.name) / "c.sqlite"
        initialize_database(self.db_path)

    def tearDown(self) -> None:
        self.temp_dir.cleanup()

    def test_identical_names_match(self) -> None:
        with connect(self.db_path) as conn:
            a = create_entity(conn, "Earth")
            b = create_entity(conn, "Earth")
            r = inspect_conflicts(conn, a, b)
            self.assertEqual(r["canonical_name"]["status"], "match")

    def test_different_names_conflict(self) -> None:
        with connect(self.db_path) as conn:
            a = create_entity(conn, "Earth")
            b = create_entity(conn, "Mars")
            r = inspect_conflicts(conn, a, b)
            self.assertEqual(r["canonical_name"]["status"], "conflict")

    def test_conflicting_identifiers(self) -> None:
        with connect(self.db_path) as conn:
            from entities import add_identifier

            a = create_entity(conn, "A")
            b = create_entity(conn, "B")
            add_identifier(conn, a, "src", "Q1")
            add_identifier(conn, b, "src", "Q2")
            r = inspect_conflicts(conn, a, b)
            self.assertTrue(len(r["identifiers"]["conflicting"]) > 0)

    def test_matching_identifiers_not_possible_by_schema(self) -> None:
        # The schema enforces UNIQUE(source, identifier), so the same
        # identifier cannot exist on two entities. Conflict inspection still
        # reports identifiers present on only one side.
        with connect(self.db_path) as conn:
            a = create_entity(conn, "A")
            b = create_entity(conn, "B")
            add_identifier(conn, a, "src", "Q1")
            add_identifier(conn, b, "src", "Q2")
            r = inspect_conflicts(conn, a, b)
            self.assertEqual(r["identifiers"]["matching"], [])
            self.assertTrue(len(r["identifiers"]["only_a"]) > 0)
            self.assertTrue(len(r["identifiers"]["only_b"]) > 0)

    def test_aliases_only(self) -> None:
        with connect(self.db_path) as conn:
            from entities import add_alias

            a = create_entity(conn, "A")
            b = create_entity(conn, "B")
            add_alias(conn, a, "x")
            r = inspect_conflicts(conn, a, b)
            self.assertIn("x", r["aliases"]["only_a"])

    def test_categories_sources(self) -> None:
        with connect(self.db_path) as conn:
            a = create_entity(conn, "A")
            b = create_entity(conn, "B")
            ca = create_category(conn, "C")
            assign_category(conn, a, ca)
            sa = create_source(conn, "S")
            associate_source(conn, a, sa)
            r = inspect_conflicts(conn, a, b)
            self.assertIn(ca, r["categories"]["only_a"])
            self.assertIn(sa, r["sources"]["only_a"])

    def test_relationships_listed(self) -> None:
        with connect(self.db_path) as conn:
            a = create_entity(conn, "A")
            b = create_entity(conn, "B")
            c = create_entity(conn, "C")
            create_relationship(conn, a, c, "rel")
            r = inspect_conflicts(conn, a, b)
            self.assertTrue(len(r["relationships"]["a"]) >= 1)


class MergeTests(unittest.TestCase):
    def setUp(self) -> None:
        self.temp_dir = tempfile.TemporaryDirectory()
        self.db_path = Path(self.temp_dir.name) / "m.sqlite"
        initialize_database(self.db_path)

    def tearDown(self) -> None:
        self.temp_dir.cleanup()

    def test_requires_confirm(self) -> None:
        with connect(self.db_path) as conn:
            a = create_entity(conn, "A")
            b = create_entity(conn, "B")
            with self.assertRaises(MergeError):
                merge_entities(conn, a, b)

    def test_identical_ids_rejected(self) -> None:
        with connect(self.db_path) as conn:
            a = create_entity(conn, "A")
            with self.assertRaises(MergeError):
                merge_entities(conn, a, a, confirm=True)

    def test_missing_entities_rejected(self) -> None:
        with connect(self.db_path) as conn:
            a = create_entity(conn, "A")
            with self.assertRaises(Exception):
                merge_entities(conn, a, 999, confirm=True)
            with self.assertRaises(Exception):
                merge_entities(conn, 999, a, confirm=True)

    def test_conflicting_names_rejected(self) -> None:
        with connect(self.db_path) as conn:
            a = create_entity(conn, "A")
            b = create_entity(conn, "B")
            with self.assertRaises(MergeConflictError):
                merge_entities(conn, a, b, confirm=True)
            # both remain
            self.assertIsNotNone(get_entity(conn, a))
            self.assertIsNotNone(get_entity(conn, b))


    def test_successful_merge_transfers(self) -> None:
        with connect(self.db_path) as conn:
            from entities import add_alias, add_identifier

            a = create_entity(conn, "Same")
            b = create_entity(conn, "Same")
            add_identifier(conn, b, "src", "Q1")
            add_alias(conn, b, "aliasB")
            ca = create_category(conn, "C")
            assign_category(conn, b, ca)
            sa = create_source(conn, "S")
            associate_source(conn, b, sa)
            c = create_entity(conn, "C")
            rid = create_relationship(conn, b, c, "rel")

            result = merge_entities(conn, a, b, confirm=True)
            self.assertEqual(result["survivor_id"], a)
            self.assertEqual(result["merged_source_id"], b)

            # source entity deleted
            self.assertIsNone(get_entity(conn, b))
            # identifier transferred
            ids = conn.execute(
                "SELECT identifier FROM entity_identifiers WHERE entity_id = ?", (a,)
            ).fetchall()
            self.assertEqual([r[0] for r in ids], ["Q1"])
            # alias transferred
            als = conn.execute(
                "SELECT alias FROM entity_aliases WHERE entity_id = ?", (a,)
            ).fetchall()
            self.assertIn("aliasB", [r[0] for r in als])
            # category transferred
            cats = conn.execute(
                "SELECT category_id FROM entity_categories WHERE entity_id = ?", (a,)
            ).fetchall()
            self.assertIn(ca, [r[0] for r in cats])
            # source transferred
            srcs = conn.execute(
                "SELECT source_id FROM entity_sources WHERE entity_id = ?", (a,)
            ).fetchall()
            self.assertIn(sa, [r[0] for r in srcs])
            # relationship transferred
            rels = conn.execute(
                "SELECT id FROM entity_relationships WHERE from_entity_id = ?", (a,)
            ).fetchall()
            self.assertTrue(len(rels) >= 1)
            # survivor name unchanged
            self.assertEqual(get_entity(conn, a)["canonical_name"], "Same")

    def test_merge_rollback_on_failure(self) -> None:
        with connect(self.db_path) as conn:
            from entities import add_identifier

            a = create_entity(conn, "Same")
            b = create_entity(conn, "Same")
            add_identifier(conn, a, "src", "Q1")
            add_identifier(conn, b, "src", "Q2")  # conflicting
            before_a = get_entity(conn, a)
            before_b = get_entity(conn, b)
            with self.assertRaises(MergeConflictError):
                merge_entities(conn, a, b, confirm=True)
            # both unchanged
            self.assertIsNotNone(get_entity(conn, b))
            self.assertEqual(get_entity(conn, a)["canonical_name"], before_a["canonical_name"])

    def test_merge_survivor_name_unchanged(self) -> None:
        with connect(self.db_path) as conn:
            a = create_entity(conn, "SurvivorName")
            b = create_entity(conn, "SurvivorName")
            merge_entities(conn, a, b, confirm=True)
            self.assertEqual(get_entity(conn, a)["canonical_name"], "SurvivorName")

    def test_merge_duplicate_alias_skipped(self) -> None:
        with connect(self.db_path) as conn:
            from entities import add_alias

            a = create_entity(conn, "Same")
            b = create_entity(conn, "Same")
            add_alias(conn, a, "shared")
            add_alias(conn, b, "shared")
            merge_entities(conn, a, b, confirm=True)
            als = conn.execute(
                "SELECT COUNT(*) FROM entity_aliases WHERE entity_id = ? AND alias = 'shared'",
                (a,),
            ).fetchone()[0]
            self.assertEqual(als, 1)


class IntegrityTests(unittest.TestCase):
    def setUp(self) -> None:
        self.temp_dir = tempfile.TemporaryDirectory()
        self.db_path = Path(self.temp_dir.name) / "i.sqlite"
        initialize_database(self.db_path)

    def tearDown(self) -> None:
        self.temp_dir.cleanup()

    def test_foreign_keys_enforced(self) -> None:
        with connect(self.db_path) as conn:
            with self.assertRaises(sqlite3.IntegrityError):
                conn.execute(
                    "INSERT INTO entity_identifiers (entity_id, source, identifier) VALUES (999, 's', 'i')"
                )
                conn.commit()

    def test_connection_closes(self) -> None:
        conn = connect(self.db_path)
        conn.close()
        with self.assertRaises(sqlite3.ProgrammingError):
            conn.execute("SELECT 1")


if __name__ == "__main__":
    unittest.main()
