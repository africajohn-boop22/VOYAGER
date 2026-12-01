"""Tests for entity management (R3.2)."""
from __future__ import annotations

import sqlite3
import sys
import tempfile
import unittest
from pathlib import Path

SCRIPTS_DIR = Path(__file__).resolve().parents[1] / "scripts"
sys.path.insert(0, str(SCRIPTS_DIR))

from entities import (  # noqa: E402
    DuplicateAliasError,
    DuplicateIdentifierError,
    EntityNotFoundError,
    add_alias,
    add_identifier,
    create_entity,
    delete_entity,
    find_entity_by_identifier,
    get_aliases,
    get_entity,
    get_identifiers,
    list_entities,
    remove_alias,
    remove_identifier,
    update_entity,
)
from research_db import connect, initialize_database  # noqa: E402


class EntityTests(unittest.TestCase):
    def setUp(self) -> None:
        self.temp_dir = tempfile.TemporaryDirectory()
        self.db_path = Path(self.temp_dir.name) / "e.sqlite"
        initialize_database(self.db_path)

    def tearDown(self) -> None:
        self.temp_dir.cleanup()

    def test_create_and_get(self) -> None:
        with connect(self.db_path) as conn:
            eid = create_entity(conn, "  Earth  ", "  a planet  ")
            self.assertIsInstance(eid, int)
            entity = get_entity(conn, eid)
            self.assertEqual(entity["canonical_name"], "Earth")
            self.assertEqual(entity["description"], "a planet")
            self.assertIsNotNone(entity["created_at"])
            self.assertIsNotNone(entity["updated_at"])

    def test_create_requires_name(self) -> None:
        with connect(self.db_path) as conn:
            with self.assertRaises(ValueError):
                create_entity(conn, "   ")
            with self.assertRaises(ValueError):
                create_entity(conn, "")

    def test_get_missing_returns_none(self) -> None:
        with connect(self.db_path) as conn:
            self.assertIsNone(get_entity(conn, 999))

    def test_list_entities_ascending(self) -> None:
        with connect(self.db_path) as conn:
            a = create_entity(conn, "A")
            b = create_entity(conn, "B")
            ids = [e["id"] for e in list_entities(conn)]
            self.assertEqual(ids, sorted(ids))
            self.assertIn(a, ids)
            self.assertIn(b, ids)

    def test_list_empty(self) -> None:
        with connect(self.db_path) as conn:
            self.assertEqual(list_entities(conn), [])

    def test_list_pagination(self) -> None:
        with connect(self.db_path) as conn:
            for i in range(5):
                create_entity(conn, "E%d" % i)
            page = list_entities(conn, limit=2, offset=1)
            self.assertEqual(len(page), 2)

    def test_update_name_and_description(self) -> None:
        with connect(self.db_path) as conn:
            eid = create_entity(conn, "Old", "desc")
            before = get_entity(conn, eid)
            ok = update_entity(conn, eid, canonical_name="New", description="newdesc")
            self.assertTrue(ok)
            after = get_entity(conn, eid)
            self.assertEqual(after["canonical_name"], "New")
            self.assertEqual(after["description"], "newdesc")
            self.assertEqual(after["created_at"], before["created_at"])
            self.assertNotEqual(after["updated_at"], before["updated_at"])

    def test_update_independent_fields(self) -> None:
        with connect(self.db_path) as conn:
            eid = create_entity(conn, "Name", "desc")
            update_entity(conn, eid, description="only desc")
            e = get_entity(conn, eid)
            self.assertEqual(e["canonical_name"], "Name")
            self.assertEqual(e["description"], "only desc")

    def test_update_clear_description_with_none(self) -> None:
        with connect(self.db_path) as conn:
            eid = create_entity(conn, "Name", "desc")
            update_entity(conn, eid, description=None)
            self.assertIsNone(get_entity(conn, eid)["description"])

    def test_update_omitted_unchanged(self) -> None:
        with connect(self.db_path) as conn:
            eid = create_entity(conn, "Name", "desc")
            before = get_entity(conn, eid)
            update_entity(conn, eid)
            after = get_entity(conn, eid)
            self.assertEqual(after["canonical_name"], before["canonical_name"])
            self.assertEqual(after["description"], before["description"])

    def test_update_empty_name_rejected(self) -> None:
        with connect(self.db_path) as conn:
            eid = create_entity(conn, "Name")
            with self.assertRaises(ValueError):
                update_entity(conn, eid, canonical_name="   ")

    def test_update_missing_returns_false(self) -> None:
        with connect(self.db_path) as conn:
            self.assertFalse(update_entity(conn, 999, canonical_name="X"))

    def test_delete_entity(self) -> None:
        with connect(self.db_path) as conn:
            eid = create_entity(conn, "ToDelete")
            self.assertTrue(delete_entity(conn, eid))
            self.assertIsNone(get_entity(conn, eid))
            self.assertFalse(delete_entity(conn, eid))

    def test_timestamp_changes_without_sleep(self) -> None:
        with connect(self.db_path) as conn:
            eid = create_entity(conn, "T")
            update_entity(conn, eid, canonical_name="T2")
            e = get_entity(conn, eid)
            self.assertNotEqual(e["updated_at"], e["created_at"])


class IdentifierTests(unittest.TestCase):
    def setUp(self) -> None:
        self.temp_dir = tempfile.TemporaryDirectory()
        self.db_path = Path(self.temp_dir.name) / "i.sqlite"
        initialize_database(self.db_path)

    def tearDown(self) -> None:
        self.temp_dir.cleanup()

    def test_add_and_get_identifiers(self) -> None:
        with connect(self.db_path) as conn:
            eid = create_entity(conn, "E")
            iid = add_identifier(conn, eid, "  wikidata  ", "  Q1  ")
            self.assertIsInstance(iid, int)
            ids = get_identifiers(conn, eid)
            self.assertEqual(len(ids), 1)
            self.assertEqual(ids[0]["source"], "wikidata")
            self.assertEqual(ids[0]["identifier"], "Q1")

    def test_find_entity_by_identifier(self) -> None:
        with connect(self.db_path) as conn:
            eid = create_entity(conn, "E")
            add_identifier(conn, eid, "src", "id1")
            self.assertEqual(find_entity_by_identifier(conn, "src", "id1"), eid)
            self.assertIsNone(find_entity_by_identifier(conn, "src", "nope"))

    def test_remove_identifier(self) -> None:
        with connect(self.db_path) as conn:
            eid = create_entity(conn, "E")
            iid = add_identifier(conn, eid, "src", "id1")
            self.assertTrue(remove_identifier(conn, iid))
            self.assertFalse(remove_identifier(conn, iid))

    def test_duplicate_identifier_rejected(self) -> None:
        with connect(self.db_path) as conn:
            e1 = create_entity(conn, "E1")
            e2 = create_entity(conn, "E2")
            add_identifier(conn, e1, "src", "id1")
            with self.assertRaises(DuplicateIdentifierError):
                add_identifier(conn, e2, "src", "id1")

    def test_empty_source_or_identifier_rejected(self) -> None:
        with connect(self.db_path) as conn:
            eid = create_entity(conn, "E")
            with self.assertRaises(ValueError):
                add_identifier(conn, eid, "   ", "id1")
            with self.assertRaises(ValueError):
                add_identifier(conn, eid, "src", "   ")

    def test_identifier_nonexistent_entity_rejected(self) -> None:
        with connect(self.db_path) as conn:
            with self.assertRaises(EntityNotFoundError):
                add_identifier(conn, 999, "src", "id1")

    def test_find_invalid_raises(self) -> None:
        with connect(self.db_path) as conn:
            with self.assertRaises(ValueError):
                find_entity_by_identifier(conn, "  ", "id1")


class AliasTests(unittest.TestCase):
    def setUp(self) -> None:
        self.temp_dir = tempfile.TemporaryDirectory()
        self.db_path = Path(self.temp_dir.name) / "a.sqlite"
        initialize_database(self.db_path)

    def tearDown(self) -> None:
        self.temp_dir.cleanup()

    def test_add_and_get_aliases(self) -> None:
        with connect(self.db_path) as conn:
            eid = create_entity(conn, "E")
            aid = add_alias(conn, eid, "  alias1  ")
            self.assertIsInstance(aid, int)
            aliases = get_aliases(conn, eid)
            self.assertEqual(len(aliases), 1)
            self.assertEqual(aliases[0]["alias"], "alias1")

    def test_remove_alias(self) -> None:
        with connect(self.db_path) as conn:
            eid = create_entity(conn, "E")
            aid = add_alias(conn, eid, "alias1")
            self.assertTrue(remove_alias(conn, aid))
            self.assertFalse(remove_alias(conn, aid))

    def test_duplicate_alias_same_entity_rejected(self) -> None:
        with connect(self.db_path) as conn:
            eid = create_entity(conn, "E")
            add_alias(conn, eid, "alias1")
            with self.assertRaises(DuplicateAliasError):
                add_alias(conn, eid, "alias1")

    def test_same_alias_different_entities_allowed(self) -> None:
        with connect(self.db_path) as conn:
            e1 = create_entity(conn, "E1")
            e2 = create_entity(conn, "E2")
            add_alias(conn, e1, "shared")
            add_alias(conn, e2, "shared")
            self.assertEqual(len(get_aliases(conn, e1)), 1)
            self.assertEqual(len(get_aliases(conn, e2)), 1)

    def test_empty_alias_rejected(self) -> None:
        with connect(self.db_path) as conn:
            eid = create_entity(conn, "E")
            with self.assertRaises(ValueError):
                add_alias(conn, eid, "   ")

    def test_alias_nonexistent_entity_rejected(self) -> None:
        with connect(self.db_path) as conn:
            with self.assertRaises(EntityNotFoundError):
                add_alias(conn, 999, "alias1")


class IntegrityTests(unittest.TestCase):
    def setUp(self) -> None:
        self.temp_dir = tempfile.TemporaryDirectory()
        self.db_path = Path(self.temp_dir.name) / "int.sqlite"
        initialize_database(self.db_path)

    def tearDown(self) -> None:
        self.temp_dir.cleanup()

    def test_delete_cascades(self) -> None:
        with connect(self.db_path) as conn:
            eid = create_entity(conn, "E")
            add_identifier(conn, eid, "src", "id1")
            add_alias(conn, eid, "alias1")
            delete_entity(conn, eid)
            self.assertEqual(get_identifiers(conn, eid), [])
            self.assertEqual(get_aliases(conn, eid), [])

    def test_failed_operation_no_partial(self) -> None:
        with connect(self.db_path) as conn:
            eid = create_entity(conn, "E")
            add_identifier(conn, eid, "src", "id1")
            # duplicate should raise and not add
            with self.assertRaises(DuplicateIdentifierError):
                add_identifier(conn, eid, "src", "id1")
            self.assertEqual(len(get_identifiers(conn, eid)), 1)

    def test_foreign_keys_enforced(self) -> None:
        with connect(self.db_path) as conn:
            with self.assertRaises(sqlite3.IntegrityError):
                conn.execute(
                    "INSERT INTO entity_identifiers (entity_id, source, identifier) "
                    "VALUES (999, 's', 'i')"
                )
                conn.commit()

    def test_connection_closes(self) -> None:
        conn = connect(self.db_path)
        conn.close()
        with self.assertRaises(sqlite3.ProgrammingError):
            conn.execute("SELECT 1")


if __name__ == "__main__":
    unittest.main()
