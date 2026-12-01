"""Tests for sources and provenance (R3.4)."""
from __future__ import annotations

import sqlite3
import sys
import tempfile
import unittest
from pathlib import Path

SCRIPTS_DIR = Path(__file__).resolve().parents[1] / "scripts"
sys.path.insert(0, str(SCRIPTS_DIR))

from entities import create_entity  # noqa: E402
from research_db import connect, initialize_database  # noqa: E402
from sources import (  # noqa: E402
    DuplicateSourceAssociationError,
    DuplicateSourceError,
    create_source,
    delete_source,
    get_entities_for_source,
    get_entity_with_sources,
    get_source,
    get_sources_for_entity,
    associate_source,
    list_sources,
    remove_source_association,
    update_source,
)


class SourceTests(unittest.TestCase):
    def setUp(self) -> None:
        self.temp_dir = tempfile.TemporaryDirectory()
        self.db_path = Path(self.temp_dir.name) / "s.sqlite"
        initialize_database(self.db_path)

    def tearDown(self) -> None:
        self.temp_dir.cleanup()

    def test_create_and_get(self) -> None:
        with connect(self.db_path) as conn:
            sid = create_source(conn, "  Wikidata  ", "api", "  https://x  ")
            src = get_source(conn, sid)
            self.assertEqual(src["name"], "Wikidata")
            self.assertEqual(src["kind"], "api")
            self.assertEqual(src["uri"], "https://x")

    def test_create_empty_name_rejected(self) -> None:
        with connect(self.db_path) as conn:
            with self.assertRaises(ValueError):
                create_source(conn, "   ")

    def test_duplicate_name_rejected(self) -> None:
        with connect(self.db_path) as conn:
            create_source(conn, "S")
            with self.assertRaises(DuplicateSourceError):
                create_source(conn, "S")

    def test_list_ordering_pagination(self) -> None:
        with connect(self.db_path) as conn:
            for n in ["b", "a", "c"]:
                create_source(conn, n)
            ids = [s["id"] for s in list_sources(conn)]
            self.assertEqual(ids, sorted(ids))
            self.assertEqual(len(list_sources(conn, limit=1, offset=1)), 1)

    def test_update_independent_fields(self) -> None:
        with connect(self.db_path) as conn:
            sid = create_source(conn, "S", "k", "u")
            self.assertTrue(update_source(conn, sid, kind="k2"))
            src = get_source(conn, sid)
            self.assertEqual(src["name"], "S")
            self.assertEqual(src["kind"], "k2")
            self.assertEqual(src["uri"], "u")

    def test_update_clear_nullable(self) -> None:
        with connect(self.db_path) as conn:
            sid = create_source(conn, "S", "k", "u")
            update_source(conn, sid, kind=None, uri=None)
            src = get_source(conn, sid)
            self.assertIsNone(src["kind"])
            self.assertIsNone(src["uri"])

    def test_update_missing(self) -> None:
        with connect(self.db_path) as conn:
            self.assertFalse(update_source(conn, 999, name="X"))

    def test_update_duplicate_rejected(self) -> None:
        with connect(self.db_path) as conn:
            create_source(conn, "A")
            sid = create_source(conn, "B")
            with self.assertRaises(DuplicateSourceError):
                update_source(conn, sid, name="A")

    def test_delete(self) -> None:
        with connect(self.db_path) as conn:
            sid = create_source(conn, "S")
            self.assertTrue(delete_source(conn, sid))
            self.assertIsNone(get_source(conn, sid))
            self.assertFalse(delete_source(conn, sid))

    def test_get_missing(self) -> None:
        with connect(self.db_path) as conn:
            self.assertIsNone(get_source(conn, 999))


class AssociationTests(unittest.TestCase):
    def setUp(self) -> None:
        self.temp_dir = tempfile.TemporaryDirectory()
        self.db_path = Path(self.temp_dir.name) / "a.sqlite"
        initialize_database(self.db_path)

    def tearDown(self) -> None:
        self.temp_dir.cleanup()

    def test_associate_and_retrieve_both_directions(self) -> None:
        with connect(self.db_path) as conn:
            eid = create_entity(conn, "E")
            sid = create_source(conn, "S")
            associate_source(conn, eid, sid)
            srcs = get_sources_for_entity(conn, eid)
            self.assertEqual(len(srcs), 1)
            self.assertEqual(srcs[0]["id"], sid)
            ents = get_entities_for_source(conn, sid)
            self.assertEqual(len(ents), 1)
            self.assertEqual(ents[0]["id"], eid)

    def test_duplicate_association_rejected(self) -> None:
        with connect(self.db_path) as conn:
            eid = create_entity(conn, "E")
            sid = create_source(conn, "S")
            associate_source(conn, eid, sid)
            with self.assertRaises(DuplicateSourceAssociationError):
                associate_source(conn, eid, sid)

    def test_remove_association(self) -> None:
        with connect(self.db_path) as conn:
            eid = create_entity(conn, "E")
            sid = create_source(conn, "S")
            associate_source(conn, eid, sid)
            self.assertTrue(remove_source_association(conn, eid, sid))
            self.assertFalse(remove_source_association(conn, eid, sid))
            self.assertEqual(get_sources_for_entity(conn, eid), [])

    def test_invalid_ids_rejected(self) -> None:
        with connect(self.db_path) as conn:
            eid = create_entity(conn, "E")
            sid = create_source(conn, "S")
            with self.assertRaises(Exception):
                associate_source(conn, 999, sid)
            with self.assertRaises(Exception):
                associate_source(conn, eid, 999)

    def test_cascade_on_entity_delete(self) -> None:
        with connect(self.db_path) as conn:
            eid = create_entity(conn, "E")
            sid = create_source(conn, "S")
            associate_source(conn, eid, sid)
            from entities import delete_entity

            delete_entity(conn, eid)
            self.assertEqual(get_entities_for_source(conn, sid), [])

    def test_cascade_on_source_delete(self) -> None:
        with connect(self.db_path) as conn:
            eid = create_entity(conn, "E")
            sid = create_source(conn, "S")
            associate_source(conn, eid, sid)
            delete_source(conn, sid)
            self.assertEqual(get_sources_for_entity(conn, eid), [])

    def test_entity_with_no_sources(self) -> None:
        with connect(self.db_path) as conn:
            eid = create_entity(conn, "E")
            self.assertEqual(get_sources_for_entity(conn, eid), [])

    def test_entity_with_multiple_sources(self) -> None:
        with connect(self.db_path) as conn:
            eid = create_entity(conn, "E")
            s1 = create_source(conn, "S1")
            s2 = create_source(conn, "S2")
            associate_source(conn, eid, s1)
            associate_source(conn, eid, s2)
            srcs = get_sources_for_entity(conn, eid)
            self.assertEqual(len(srcs), 2)

    def test_source_with_multiple_entities(self) -> None:
        with connect(self.db_path) as conn:
            e1 = create_entity(conn, "E1")
            e2 = create_entity(conn, "E2")
            sid = create_source(conn, "S")
            associate_source(conn, e1, sid)
            associate_source(conn, e2, sid)
            ents = get_entities_for_source(conn, sid)
            self.assertEqual(len(ents), 2)

    def test_deterministic_ordering(self) -> None:
        with connect(self.db_path) as conn:
            eid = create_entity(conn, "E")
            s1 = create_source(conn, "S1")
            s2 = create_source(conn, "S2")
            associate_source(conn, eid, s2)
            associate_source(conn, eid, s1)
            srcs = get_sources_for_entity(conn, eid)
            ids = [s["id"] for s in srcs]
            self.assertEqual(ids, sorted(ids))

    def test_provenance_helper(self) -> None:
        with connect(self.db_path) as conn:
            eid = create_entity(conn, "E")
            sid = create_source(conn, "S", "k", "u")
            associate_source(conn, eid, sid)
            prov = get_entity_with_sources(conn, eid)
            self.assertEqual(prov["entity"]["id"], eid)
            self.assertEqual(len(prov["sources"]), 1)
            self.assertEqual(prov["sources"][0]["kind"], "k")

    def test_provenance_missing_entity(self) -> None:
        with connect(self.db_path) as conn:
            self.assertIsNone(get_entity_with_sources(conn, 999))

    def test_foreign_keys_enforced(self) -> None:
        with connect(self.db_path) as conn:
            with self.assertRaises(sqlite3.IntegrityError):
                conn.execute(
                    "INSERT INTO entity_sources (entity_id, source_id) VALUES (999, 999)"
                )
                conn.commit()

    def test_failed_operation_no_partial(self) -> None:
        with connect(self.db_path) as conn:
            eid = create_entity(conn, "E")
            sid = create_source(conn, "S")
            associate_source(conn, eid, sid)
            with self.assertRaises(DuplicateSourceAssociationError):
                associate_source(conn, eid, sid)
            self.assertEqual(len(get_sources_for_entity(conn, eid)), 1)

    def test_connection_closes(self) -> None:
        conn = connect(self.db_path)
        conn.close()
        with self.assertRaises(sqlite3.ProgrammingError):
            conn.execute("SELECT 1")


if __name__ == "__main__":
    unittest.main()
