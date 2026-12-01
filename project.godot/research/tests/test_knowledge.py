"""Tests for knowledge organisation (R3.3)."""
from __future__ import annotations

import sqlite3
import sys
import tempfile
import unittest
from pathlib import Path

SCRIPTS_DIR = Path(__file__).resolve().parents[1] / "scripts"
sys.path.insert(0, str(SCRIPTS_DIR))

from entities import create_entity  # noqa: E402
from knowledge import (  # noqa: E402
    DuplicateAssignmentError,
    DuplicateCategoryError,
    DuplicateRelationshipError,
    KnowledgeError as _k,
    assign_category,
    create_category,
    create_relationship,
    delete_category,
    delete_relationship,
    get_categories_for_entity,
    get_category,
    get_entities_for_category,
    get_relationship,
    get_relationships_for_entity,
    list_categories,
    list_relationships,
    remove_category,
    update_category,
)
from research_db import connect, initialize_database  # noqa: E402


class CategoryTests(unittest.TestCase):
    def setUp(self) -> None:
        self.temp_dir = tempfile.TemporaryDirectory()
        self.db_path = Path(self.temp_dir.name) / "k.sqlite"
        initialize_database(self.db_path)

    def tearDown(self) -> None:
        self.temp_dir.cleanup()

    def test_create_and_get(self) -> None:
        with connect(self.db_path) as conn:
            cid = create_category(conn, "  Geo  ", "  desc  ")
            cat = get_category(conn, cid)
            self.assertEqual(cat["name"], "Geo")
            self.assertEqual(cat["description"], "desc")

    def test_create_empty_rejected(self) -> None:
        with connect(self.db_path) as conn:
            with self.assertRaises(ValueError):
                create_category(conn, "   ")

    def test_duplicate_rejected(self) -> None:
        with connect(self.db_path) as conn:
            create_category(conn, "Geo")
            with self.assertRaises(DuplicateCategoryError):
                create_category(conn, "Geo")

    def test_list_ordering_pagination(self) -> None:
        with connect(self.db_path) as conn:
            for n in ["b", "a", "c"]:
                create_category(conn, n)
            ids = [c["id"] for c in list_categories(conn)]
            self.assertEqual(ids, sorted(ids))
            page = list_categories(conn, limit=1, offset=1)
            self.assertEqual(len(page), 1)

    def test_update(self) -> None:
        with connect(self.db_path) as conn:
            cid = create_category(conn, "Geo", "d")
            self.assertTrue(update_category(conn, cid, name="Geography", description=None))
            cat = get_category(conn, cid)
            self.assertEqual(cat["name"], "Geography")
            self.assertIsNone(cat["description"])

    def test_update_missing(self) -> None:
        with connect(self.db_path) as conn:
            self.assertFalse(update_category(conn, 999, name="X"))

    def test_update_duplicate_rejected(self) -> None:
        with connect(self.db_path) as conn:
            create_category(conn, "A")
            cid = create_category(conn, "B")
            with self.assertRaises(DuplicateCategoryError):
                update_category(conn, cid, name="A")

    def test_delete(self) -> None:
        with connect(self.db_path) as conn:
            cid = create_category(conn, "Geo")
            self.assertTrue(delete_category(conn, cid))
            self.assertIsNone(get_category(conn, cid))
            self.assertFalse(delete_category(conn, cid))

    def test_get_missing(self) -> None:
        with connect(self.db_path) as conn:
            self.assertIsNone(get_category(conn, 999))


class AssignmentTests(unittest.TestCase):
    def setUp(self) -> None:
        self.temp_dir = tempfile.TemporaryDirectory()
        self.db_path = Path(self.temp_dir.name) / "a.sqlite"
        initialize_database(self.db_path)

    def tearDown(self) -> None:
        self.temp_dir.cleanup()

    def test_assign_and_retrieve_both_directions(self) -> None:
        with connect(self.db_path) as conn:
            eid = create_entity(conn, "E")
            cid = create_category(conn, "C")
            assign_category(conn, eid, cid)
            cats = get_categories_for_entity(conn, eid)
            self.assertEqual(len(cats), 1)
            self.assertEqual(cats[0]["id"], cid)
            ents = get_entities_for_category(conn, cid)
            self.assertEqual(len(ents), 1)
            self.assertEqual(ents[0]["id"], eid)

    def test_duplicate_assignment_rejected(self) -> None:
        with connect(self.db_path) as conn:
            eid = create_entity(conn, "E")
            cid = create_category(conn, "C")
            assign_category(conn, eid, cid)
            with self.assertRaises(DuplicateAssignmentError):
                assign_category(conn, eid, cid)

    def test_remove_assignment(self) -> None:
        with connect(self.db_path) as conn:
            eid = create_entity(conn, "E")
            cid = create_category(conn, "C")
            assign_category(conn, eid, cid)
            self.assertTrue(remove_category(conn, eid, cid))
            self.assertFalse(remove_category(conn, eid, cid))
            self.assertEqual(get_categories_for_entity(conn, eid), [])

    def test_invalid_ids_rejected(self) -> None:
        with connect(self.db_path) as conn:
            eid = create_entity(conn, "E")
            cid = create_category(conn, "C")
            with self.assertRaises(Exception):
                assign_category(conn, 999, cid)
            with self.assertRaises(Exception):
                assign_category(conn, eid, 999)

    def test_cascade_on_entity_delete(self) -> None:
        with connect(self.db_path) as conn:
            eid = create_entity(conn, "E")
            cid = create_category(conn, "C")
            assign_category(conn, eid, cid)
            from entities import delete_entity

            delete_entity(conn, eid)
            self.assertEqual(get_entities_for_category(conn, cid), [])

    def test_cascade_on_category_delete(self) -> None:
        with connect(self.db_path) as conn:
            eid = create_entity(conn, "E")
            cid = create_category(conn, "C")
            assign_category(conn, eid, cid)
            delete_category(conn, cid)
            self.assertEqual(get_categories_for_entity(conn, eid), [])


class RelationshipTests(unittest.TestCase):
    def setUp(self) -> None:
        self.temp_dir = tempfile.TemporaryDirectory()
        self.db_path = Path(self.temp_dir.name) / "r.sqlite"
        initialize_database(self.db_path)

    def tearDown(self) -> None:
        self.temp_dir.cleanup()

    def test_create_and_get(self) -> None:
        with connect(self.db_path) as conn:
            a = create_entity(conn, "A")
            b = create_entity(conn, "B")
            rid = create_relationship(conn, a, b, "  related  ")
            rel = get_relationship(conn, rid)
            self.assertEqual(rel["from_entity_id"], a)
            self.assertEqual(rel["to_entity_id"], b)
            self.assertEqual(rel["relationship_type"], "related")

    def test_invalid_type_rejected(self) -> None:
        with connect(self.db_path) as conn:
            a = create_entity(conn, "A")
            b = create_entity(conn, "B")
            with self.assertRaises(ValueError):
                create_relationship(conn, a, b, "   ")

    def test_invalid_entity_rejected(self) -> None:
        with connect(self.db_path) as conn:
            a = create_entity(conn, "A")
            with self.assertRaises(Exception):
                create_relationship(conn, a, 999, "rel")
            with self.assertRaises(Exception):
                create_relationship(conn, 999, a, "rel")

    def test_duplicate_rejected(self) -> None:
        with connect(self.db_path) as conn:
            a = create_entity(conn, "A")
            b = create_entity(conn, "B")
            create_relationship(conn, a, b, "rel")
            with self.assertRaises(DuplicateRelationshipError):
                create_relationship(conn, a, b, "rel")

    def test_self_referential_allowed(self) -> None:
        with connect(self.db_path) as conn:
            a = create_entity(conn, "A")
            rid = create_relationship(conn, a, a, "self")
            self.assertIsInstance(rid, int)

    def test_list_and_pagination(self) -> None:
        with connect(self.db_path) as conn:
            a = create_entity(conn, "A")
            b = create_entity(conn, "B")
            create_relationship(conn, a, b, "rel1")
            create_relationship(conn, a, b, "rel2")
            rels = list_relationships(conn)
            self.assertEqual(len(rels), 2)
            page = list_relationships(conn, limit=1, offset=0)
            self.assertEqual(len(page), 1)

    def test_get_relationships_directions(self) -> None:
        with connect(self.db_path) as conn:
            a = create_entity(conn, "A")
            b = create_entity(conn, "B")
            create_relationship(conn, a, b, "rel")
            out_a = get_relationships_for_entity(conn, a, direction="outgoing")
            in_b = get_relationships_for_entity(conn, b, direction="incoming")
            both_a = get_relationships_for_entity(conn, a, direction="both")
            self.assertEqual(len(out_a), 1)
            self.assertEqual(len(in_b), 1)
            self.assertEqual(len(both_a), 1)
            in_a = get_relationships_for_entity(conn, a, direction="incoming")
            self.assertEqual(len(in_a), 0)

    def test_filter_by_type(self) -> None:
        with connect(self.db_path) as conn:
            a = create_entity(conn, "A")
            b = create_entity(conn, "B")
            create_relationship(conn, a, b, "r1")
            create_relationship(conn, a, b, "r2") if False else None
            # create second distinct by reversing? instead create another entity
            c = create_entity(conn, "C")
            create_relationship(conn, a, c, "r2")
            filtered = get_relationships_for_entity(
                conn, a, direction="outgoing", relationship_type="r2"
            )
            self.assertEqual(len(filtered), 1)
            self.assertEqual(filtered[0]["relationship_type"], "r2")

    def test_delete_relationship(self) -> None:
        with connect(self.db_path) as conn:
            a = create_entity(conn, "A")
            b = create_entity(conn, "B")
            rid = create_relationship(conn, a, b, "rel")
            self.assertTrue(delete_relationship(conn, rid))
            self.assertIsNone(get_relationship(conn, rid))
            self.assertFalse(delete_relationship(conn, rid))

    def test_missing_entity_for_relationships_raises(self) -> None:
        with connect(self.db_path) as conn:
            with self.assertRaises(Exception):
                get_relationships_for_entity(conn, 999)

    def test_cascade_on_entity_delete(self) -> None:
        with connect(self.db_path) as conn:
            a = create_entity(conn, "A")
            b = create_entity(conn, "B")
            rid = create_relationship(conn, a, b, "rel")
            from entities import delete_entity

            delete_entity(conn, a)
            self.assertIsNone(get_relationship(conn, rid))

    def test_get_missing_relationship(self) -> None:
        with connect(self.db_path) as conn:
            self.assertIsNone(get_relationship(conn, 999))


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
                    "INSERT INTO entity_categories (entity_id, category_id) VALUES (999, 999)"
                )
                conn.commit()

    def test_failed_operation_no_partial(self) -> None:
        with connect(self.db_path) as conn:
            a = create_entity(conn, "A")
            b = create_entity(conn, "B")
            create_relationship(conn, a, b, "rel")
            with self.assertRaises(DuplicateRelationshipError):
                create_relationship(conn, a, b, "rel")
            rels = list_relationships(conn)
            self.assertEqual(len(rels), 1)

    def test_connection_closes(self) -> None:
        conn = connect(self.db_path)
        conn.close()
        with self.assertRaises(sqlite3.ProgrammingError):
            conn.execute("SELECT 1")


if __name__ == "__main__":
    unittest.main()
