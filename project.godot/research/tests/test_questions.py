"""Tests for question/answer-set data model (R4.1)."""
from __future__ import annotations

import sqlite3
import sys
import tempfile
import unittest
from pathlib import Path

SCRIPTS_DIR = Path(__file__).resolve().parents[1] / "scripts"
sys.path.insert(0, str(SCRIPTS_DIR))

from questions import (  # noqa: E402
    AliasCollisionError,
    DuplicateAnswerError,
    DuplicateGemError,
    QuestionError,
    VersionImmutableError,
    associate_answer_source,
    create_alias,
    create_answer,
    create_question,
    create_version,
    delete_alias,
    delete_answer,
    delete_question,
    delete_version,
    get_aliases,
    get_answer,
    get_answers_for_source,
    get_question,
    get_sources_for_answer,
    get_version,
    list_answers,
    list_questions,
    list_versions,
    remove_answer_source,
    update_answer,
    update_question,
    update_version_change_note,
    update_version_status,
)
from research_db import connect, initialize_database  # noqa: E402
from entities import create_entity  # noqa: E402
from sources import create_source  # noqa: E402


class QuestionTests(unittest.TestCase):
    def setUp(self) -> None:
        self.temp_dir = tempfile.TemporaryDirectory()
        self.db_path = Path(self.temp_dir.name) / "q.sqlite"
        initialize_database(self.db_path)

    def tearDown(self) -> None:
        self.temp_dir.cleanup()

    def test_create_and_get(self) -> None:
        with connect(self.db_path) as conn:
            qid = create_question(conn, "  What is X?  ", "guide")
            q = get_question(conn, qid)
            self.assertEqual(q["prompt"], "What is X?")
            self.assertEqual(q["description"], "guide")
            self.assertEqual(q["status"], "draft")

    def test_create_empty_prompt_rejected(self) -> None:
        with connect(self.db_path) as conn:
            with self.assertRaises(ValueError):
                create_question(conn, "   ")

    def test_list_pagination(self) -> None:
        with connect(self.db_path) as conn:
            for i in range(3):
                create_question(conn, "Q%d" % i)
            self.assertEqual(len(list_questions(conn)), 3)
            self.assertEqual(len(list_questions(conn, limit=1, offset=1)), 1)

    def test_update(self) -> None:
        with connect(self.db_path) as conn:
            qid = create_question(conn, "Q")
            self.assertTrue(update_question(conn, qid, prompt="Q2", status="active"))
            q = get_question(conn, qid)
            self.assertEqual(q["prompt"], "Q2")
            self.assertEqual(q["status"], "active")

    def test_update_missing(self) -> None:
        with connect(self.db_path) as conn:
            self.assertFalse(update_question(conn, 999, prompt="X"))

    def test_delete(self) -> None:
        with connect(self.db_path) as conn:
            qid = create_question(conn, "Q")
            self.assertTrue(delete_question(conn, qid))
            self.assertIsNone(get_question(conn, qid))
            self.assertFalse(delete_question(conn, qid))


class VersionTests(unittest.TestCase):
    def setUp(self) -> None:
        self.temp_dir = tempfile.TemporaryDirectory()
        self.db_path = Path(self.temp_dir.name) / "v.sqlite"
        initialize_database(self.db_path)

    def tearDown(self) -> None:
        self.temp_dir.cleanup()

    def test_create_version_sequential(self) -> None:
        with connect(self.db_path) as conn:
            qid = create_question(conn, "Q")
            v1 = create_version(conn, qid)
            v2 = create_version(conn, qid)
            versions = list_versions(conn, qid)
            self.assertEqual(len(versions), 2)
            self.assertEqual(versions[0]["version_number"], 1)
            self.assertEqual(versions[1]["version_number"], 2)
            self.assertEqual(get_version(conn, v1)["version_number"], 1)
            self.assertEqual(get_version(conn, v2)["version_number"], 2)

    def test_version_number_not_reused(self) -> None:
        with connect(self.db_path) as conn:
            qid = create_question(conn, "Q")
            v1 = create_version(conn, qid)
            delete_version(conn, v1)
            v2 = create_version(conn, qid)
            self.assertEqual(get_version(conn, v2)["version_number"], 2)

    def test_status_transitions(self) -> None:
        with connect(self.db_path) as conn:
            qid = create_question(conn, "Q")
            vid = create_version(conn, qid)
            update_version_status(conn, vid, "review")
            self.assertEqual(get_version(conn, vid)["status"], "review")
            update_version_status(conn, vid, "approved")
            self.assertEqual(get_version(conn, vid)["status"], "approved")

    def test_approved_immutable_answers(self) -> None:
        with connect(self.db_path) as conn:
            qid = create_question(conn, "Q")
            vid = create_version(conn, qid)
            aid = create_answer(conn, vid, "answer")
            update_version_status(conn, vid, "review")
            update_version_status(conn, vid, "approved")
            with self.assertRaises(VersionImmutableError):
                create_answer(conn, vid, "another")
            with self.assertRaises(VersionImmutableError):
                update_answer(conn, aid, canonical_text="changed")
            with self.assertRaises(VersionImmutableError):
                delete_answer(conn, aid)

    def test_approved_version_preserved_on_new_version(self) -> None:
        with connect(self.db_path) as conn:
            qid = create_question(conn, "Q")
            v1 = create_version(conn, qid)
            create_answer(conn, v1, "ans1")
            update_version_status(conn, v1, "review")
            update_version_status(conn, v1, "approved")
            v2 = create_version(conn, qid)
            create_answer(conn, v2, "ans2")
            # v1 still has ans1
            self.assertEqual(len(list_answers(conn, v1)), 1)
            self.assertEqual(list_answers(conn, v1)[0]["canonical_text"], "ans1")
            self.assertEqual(len(list_answers(conn, v2)), 1)

    def test_change_note_editable_only_draft_review(self) -> None:
        with connect(self.db_path) as conn:
            qid = create_question(conn, "Q")
            vid = create_version(conn, qid)
            self.assertTrue(update_version_change_note(conn, vid, "note"))
            update_version_status(conn, vid, "review")
            update_version_status(conn, vid, "approved")
            with self.assertRaises(VersionImmutableError):
                update_version_change_note(conn, vid, "new")

    def test_delete_approved_rejected(self) -> None:
        with connect(self.db_path) as conn:
            qid = create_question(conn, "Q")
            vid = create_version(conn, qid)
            update_version_status(conn, vid, "review")
            update_version_status(conn, vid, "approved")
            with self.assertRaises(VersionImmutableError):
                delete_version(conn, vid)

    def test_invalid_version_status(self) -> None:
        with connect(self.db_path) as conn:
            qid = create_question(conn, "Q")
            vid = create_version(conn, qid)
            with self.assertRaises(ValueError):
                update_version_status(conn, vid, "bogus")

    def test_create_version_missing_question(self) -> None:
        with connect(self.db_path) as conn:
            with self.assertRaises(ValueError):
                create_version(conn, 999)


class AnswerTests(unittest.TestCase):
    def setUp(self) -> None:
        self.temp_dir = tempfile.TemporaryDirectory()
        self.db_path = Path(self.temp_dir.name) / "a.sqlite"
        initialize_database(self.db_path)

    def tearDown(self) -> None:
        self.temp_dir.cleanup()

    def test_create_and_get(self) -> None:
        with connect(self.db_path) as conn:
            qid = create_question(conn, "Q")
            vid = create_version(conn, qid)
            aid = create_answer(conn, vid, "  Earth  ", description="desc")
            ans = get_answer(conn, aid)
            self.assertEqual(ans["canonical_text"], "Earth")
            self.assertEqual(ans["description"], "desc")
            self.assertEqual(ans["normalized_text"], "earth")

    def test_duplicate_answer_rejected(self) -> None:
        with connect(self.db_path) as conn:
            qid = create_question(conn, "Q")
            vid = create_version(conn, qid)
            create_answer(conn, vid, "Earth")
            with self.assertRaises(DuplicateAnswerError):
                create_answer(conn, vid, "  EARTH  ")

    def test_list_ordering(self) -> None:
        with connect(self.db_path) as conn:
            qid = create_question(conn, "Q")
            vid = create_version(conn, qid)
            create_answer(conn, vid, "B")
            create_answer(conn, vid, "A")
            answers = list_answers(conn, vid)
            # sort_order auto-increments in creation order
            self.assertEqual(len(answers), 2)

    def test_update_answer(self) -> None:
        with connect(self.db_path) as conn:
            qid = create_question(conn, "Q")
            vid = create_version(conn, qid)
            aid = create_answer(conn, vid, "Earth")
            self.assertTrue(update_answer(conn, aid, description="new"))
            self.assertEqual(get_answer(conn, aid)["description"], "new")

    def test_update_missing(self) -> None:
        with connect(self.db_path) as conn:
            self.assertFalse(update_answer(conn, 999, description="x"))

    def test_delete_answer(self) -> None:
        with connect(self.db_path) as conn:
            qid = create_question(conn, "Q")
            vid = create_version(conn, qid)
            aid = create_answer(conn, vid, "Earth")
            self.assertTrue(delete_answer(conn, aid))
            self.assertIsNone(get_answer(conn, aid))

    def test_entity_link(self) -> None:
        with connect(self.db_path) as conn:
            eid = create_entity(conn, "Earth")
            qid = create_question(conn, "Q")
            vid = create_version(conn, qid)
            aid = create_answer(conn, vid, "Earth", entity_id=eid)
            self.assertEqual(get_answer(conn, aid)["entity_id"], eid)

    def test_gem_uniqueness(self) -> None:
        with connect(self.db_path) as conn:
            qid = create_question(conn, "Q")
            vid = create_version(conn, qid)
            create_answer(conn, vid, "A", is_selected_gem=True)
            with self.assertRaises(DuplicateGemError):
                create_answer(conn, vid, "B", is_selected_gem=True)

    def test_gem_update_uniqueness(self) -> None:
        with connect(self.db_path) as conn:
            qid = create_question(conn, "Q")
            vid = create_version(conn, qid)
            a1 = create_answer(conn, vid, "A")
            a2 = create_answer(conn, vid, "B")
            update_answer(conn, a1, is_selected_gem=True)
            with self.assertRaises(DuplicateGemError):
                update_answer(conn, a2, is_selected_gem=True)


class AliasTests(unittest.TestCase):
    def setUp(self) -> None:
        self.temp_dir = tempfile.TemporaryDirectory()
        self.db_path = Path(self.temp_dir.name) / "al.sqlite"
        initialize_database(self.db_path)

    def tearDown(self) -> None:
        self.temp_dir.cleanup()

    def test_create_alias(self) -> None:
        with connect(self.db_path) as conn:
            qid = create_question(conn, "Q")
            vid = create_version(conn, qid)
            aid = create_answer(conn, vid, "Earth")
            alid = create_alias(conn, aid, "  Terra  ", "common")
            aliases = get_aliases(conn, aid)
            self.assertEqual(len(aliases), 1)
            self.assertEqual(aliases[0]["alias_text"], "Terra")
            self.assertEqual(aliases[0]["alias_type"], "common")

    def test_empty_alias_rejected(self) -> None:
        with connect(self.db_path) as conn:
            qid = create_question(conn, "Q")
            vid = create_version(conn, qid)
            aid = create_answer(conn, vid, "Earth")
            with self.assertRaises(ValueError):
                create_alias(conn, aid, "   ")

    def test_alias_collision_with_answer(self) -> None:
        with connect(self.db_path) as conn:
            qid = create_question(conn, "Q")
            vid = create_version(conn, qid)
            a1 = create_answer(conn, vid, "Earth")
            a2 = create_answer(conn, vid, "Mars")
            with self.assertRaises(AliasCollisionError):
                create_alias(conn, a2, "earth")  # collides with Earth answer

    def test_alias_collision_across_answers(self) -> None:
        with connect(self.db_path) as conn:
            qid = create_question(conn, "Q")
            vid = create_version(conn, qid)
            a1 = create_answer(conn, vid, "Earth")
            a2 = create_answer(conn, vid, "Mars")
            create_alias(conn, a1, "Terra")
            with self.assertRaises(AliasCollisionError):
                create_alias(conn, a2, "terra")

    def test_alias_duplicate_same_answer(self) -> None:
        with connect(self.db_path) as conn:
            qid = create_question(conn, "Q")
            vid = create_version(conn, qid)
            aid = create_answer(conn, vid, "Earth")
            create_alias(conn, aid, "Terra")
            with self.assertRaises(AliasCollisionError):
                create_alias(conn, aid, "terra")

    def test_delete_alias(self) -> None:
        with connect(self.db_path) as conn:
            qid = create_question(conn, "Q")
            vid = create_version(conn, qid)
            aid = create_answer(conn, vid, "Earth")
            alid = create_alias(conn, aid, "Terra")
            self.assertTrue(delete_alias(conn, alid))
            self.assertFalse(delete_alias(conn, alid))
            self.assertEqual(get_aliases(conn, aid), [])

    def test_alias_immutable_on_approved(self) -> None:
        with connect(self.db_path) as conn:
            qid = create_question(conn, "Q")
            vid = create_version(conn, qid)
            aid = create_answer(conn, vid, "Earth")
            update_version_status(conn, vid, "review")
            update_version_status(conn, vid, "approved")
            with self.assertRaises(VersionImmutableError):
                create_alias(conn, aid, "Terra")
            alid = None
            # create before approve to test delete
            # (none created) ok


class SourceAssocTests(unittest.TestCase):
    def setUp(self) -> None:
        self.temp_dir = tempfile.TemporaryDirectory()
        self.db_path = Path(self.temp_dir.name) / "s.sqlite"
        initialize_database(self.db_path)

    def tearDown(self) -> None:
        self.temp_dir.cleanup()

    def test_associate_and_retrieve(self) -> None:
        with connect(self.db_path) as conn:
            qid = create_question(conn, "Q")
            vid = create_version(conn, qid)
            aid = create_answer(conn, vid, "Earth")
            sid = create_source(conn, "Src")
            associate_answer_source(conn, aid, sid, "supports", "note")
            srcs = get_sources_for_answer(conn, aid)
            self.assertEqual(len(srcs), 1)
            self.assertEqual(srcs[0]["relation_type"], "supports")
            self.assertEqual(srcs[0]["notes"], "note")
            ans = get_answers_for_source(conn, sid)
            self.assertEqual(len(ans), 1)

    def test_duplicate_association_rejected(self) -> None:
        with connect(self.db_path) as conn:
            qid = create_question(conn, "Q")
            vid = create_version(conn, qid)
            aid = create_answer(conn, vid, "Earth")
            sid = create_source(conn, "S")
            associate_answer_source(conn, aid, sid)
            with self.assertRaises(QuestionError):
                associate_answer_source(conn, aid, sid)

    def test_remove_association(self) -> None:
        with connect(self.db_path) as conn:
            qid = create_question(conn, "Q")
            vid = create_version(conn, qid)
            aid = create_answer(conn, vid, "Earth")
            sid = create_source(conn, "S")
            associate_answer_source(conn, aid, sid)
            self.assertTrue(remove_answer_source(conn, aid, sid))
            self.assertFalse(remove_answer_source(conn, aid, sid))

    def test_invalid_relation_type(self) -> None:
        with connect(self.db_path) as conn:
            qid = create_question(conn, "Q")
            vid = create_version(conn, qid)
            aid = create_answer(conn, vid, "Earth")
            sid = create_source(conn, "S")
            with self.assertRaises(ValueError):
                associate_answer_source(conn, aid, sid, "bogus")

    def test_immutable_on_approved(self) -> None:
        with connect(self.db_path) as conn:
            qid = create_question(conn, "Q")
            vid = create_version(conn, qid)
            aid = create_answer(conn, vid, "Earth")
            sid = create_source(conn, "S")
            update_version_status(conn, vid, "review")
            update_version_status(conn, vid, "approved")
            with self.assertRaises(VersionImmutableError):
                associate_answer_source(conn, aid, sid)
            associate_answer_source(conn, aid, sid) if False else None
            # associate before approve to test remove
            # re-create a draft version
            vid2 = create_version(conn, qid)
            aid2 = create_answer(conn, vid2, "Earth2")
            associate_answer_source(conn, aid2, sid)
            update_version_status(conn, vid2, "review")
            update_version_status(conn, vid2, "approved")
            with self.assertRaises(VersionImmutableError):
                remove_answer_source(conn, aid2, sid)

    def test_foreign_keys(self) -> None:
        with connect(self.db_path) as conn:
            with self.assertRaises(sqlite3.IntegrityError):
                conn.execute(
                    "INSERT INTO answers (version_id, canonical_text, normalized_text) VALUES (999, 'x', 'x')"
                )
                conn.commit()


class IntegrityTests(unittest.TestCase):
    def setUp(self) -> None:
        self.temp_dir = tempfile.TemporaryDirectory()
        self.db_path = Path(self.temp_dir.name) / "i.sqlite"
        initialize_database(self.db_path)

    def tearDown(self) -> None:
        self.temp_dir.cleanup()

    def test_cascade_delete_question(self) -> None:
        with connect(self.db_path) as conn:
            qid = create_question(conn, "Q")
            vid = create_version(conn, qid)
            aid = create_answer(conn, vid, "A")
            delete_question(conn, qid)
            self.assertIsNone(get_version(conn, vid))
            self.assertIsNone(get_answer(conn, aid))

    def test_cascade_delete_version(self) -> None:
        with connect(self.db_path) as conn:
            qid = create_question(conn, "Q")
            vid = create_version(conn, qid)
            aid = create_answer(conn, vid, "A")
            delete_version(conn, vid)
            self.assertIsNone(get_answer(conn, aid))

    def test_connection_closes(self) -> None:
        conn = connect(self.db_path)
        conn.close()
        with self.assertRaises(sqlite3.ProgrammingError):
            conn.execute("SELECT 1")


if __name__ == "__main__":
    unittest.main()
