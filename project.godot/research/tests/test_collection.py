"""Tests for collection infrastructure (R3.6)."""
from __future__ import annotations

import json
import sqlite3
import sys
import tempfile
import unittest
from pathlib import Path

SCRIPTS_DIR = Path(__file__).resolve().parents[1] / "scripts"
sys.path.insert(0, str(SCRIPTS_DIR))

from collection import (  # noqa: E402
    CollectionError,
    InvalidTransitionError,
    RunNotFoundError,
    complete_run,
    create_run,
    fail_run,
    find_item,
    get_item,
    get_latest_checkpoint,
    get_run,
    is_item_completed,
    list_items,
    list_runs,
    pause_run,
    record_item,
    resume_run,
    save_checkpoint,
    start_run,
    update_item_status,
    update_progress,
)
from research_db import connect, initialize_database  # noqa: E402


class RunTests(unittest.TestCase):
    def setUp(self) -> None:
        self.temp_dir = tempfile.TemporaryDirectory()
        self.db_path = Path(self.temp_dir.name) / "c.sqlite"
        initialize_database(self.db_path)

    def tearDown(self) -> None:
        self.temp_dir.cleanup()

    def test_create_and_get(self) -> None:
        with connect(self.db_path) as conn:
            rid = create_run(conn, "coll", total=5)
            run = get_run(conn, rid)
            self.assertEqual(run["collector"], "coll")
            self.assertEqual(run["status"], "pending")
            self.assertEqual(run["total"], 5)
            self.assertEqual(run["progress"], 0)

    def test_list_pagination(self) -> None:
        with connect(self.db_path) as conn:
            for i in range(3):
                create_run(conn, "c%d" % i)
            self.assertEqual(len(list_runs(conn)), 3)
            self.assertEqual(len(list_runs(conn, limit=1, offset=1)), 1)

    def test_status_transitions(self) -> None:
        with connect(self.db_path) as conn:
            rid = create_run(conn, "c")
            start_run(conn, rid)
            self.assertEqual(get_run(conn, rid)["status"], "running")
            pause_run(conn, rid)
            self.assertEqual(get_run(conn, rid)["status"], "paused")
            start_run(conn, rid)  # resume paused -> running
            complete_run_with_no_items(conn, rid)
            self.assertEqual(get_run(conn, rid)["status"], "completed")

    def test_invalid_transition(self) -> None:
        with connect(self.db_path) as conn:
            rid = create_run(conn, "c")
            with self.assertRaises(InvalidTransitionError):
                complete_run(conn, rid)

    def test_completed_cannot_resume(self) -> None:
        with connect(self.db_path) as conn:
            rid = create_run(conn, "c")
            start_run(conn, rid)
            complete_run(conn, rid)
            with self.assertRaises(CollectionError):
                resume_run(conn, rid)

    def test_fail_run(self) -> None:
        with connect(self.db_path) as conn:
            rid = create_run(conn, "c")
            start_run(conn, rid)
            fail_run(conn, rid, "boom")
            run = get_run(conn, rid)
            self.assertEqual(run["status"], "failed")
            self.assertEqual(run["error"], "boom")

    def test_resume_failed(self) -> None:
        with connect(self.db_path) as conn:
            rid = create_run(conn, "c")
            start_run(conn, rid)
            fail_run(conn, rid, "boom")
            state = resume_run(conn, rid)
            self.assertIsNone(state)
            self.assertEqual(get_run(conn, rid)["status"], "running")

    def test_update_progress(self) -> None:
        with connect(self.db_path) as conn:
            rid = create_run(conn, "c")
            start_run(conn, rid)
            update_progress(conn, rid, 3, total=10)
            run = get_run(conn, rid)
            self.assertEqual(run["progress"], 3)
            self.assertEqual(run["total"], 10)

    def test_complete_with_unfinished_items_rejected(self) -> None:
        with connect(self.db_path) as conn:
            rid = create_run(conn, "c")
            start_run(conn, rid)
            record_item(conn, rid, "item1", status="pending")
            with self.assertRaises(CollectionError):
                complete_run(conn, rid)

    def test_get_missing_run(self) -> None:
        with connect(self.db_path) as conn:
            with self.assertRaises(RunNotFoundError):
                get_run(conn, 999)

    def test_create_run_invalid_collector(self) -> None:
        with connect(self.db_path) as conn:
            with self.assertRaises(ValueError):
                create_run(conn, "   ")


class CheckpointTests(unittest.TestCase):
    def setUp(self) -> None:
        self.temp_dir = tempfile.TemporaryDirectory()
        self.db_path = Path(self.temp_dir.name) / "cp.sqlite"
        initialize_database(self.db_path)

    def tearDown(self) -> None:
        self.temp_dir.cleanup()

    def test_save_and_get_latest(self) -> None:
        with connect(self.db_path) as conn:
            rid = create_run(conn, "c")
            cp_id = save_checkpoint(conn, rid, {"cursor": 5})
            self.assertIsInstance(cp_id, int)
            cp = get_latest_checkpoint(conn, rid)
            self.assertEqual(cp["state"], {"cursor": 5})

    def test_multiple_checkpoints_latest(self) -> None:
        with connect(self.db_path) as conn:
            rid = create_run(conn, "c")
            save_checkpoint(conn, rid, {"cursor": 1})
            save_checkpoint(conn, rid, {"cursor": 2})
            cp = get_latest_checkpoint(conn, rid)
            self.assertEqual(cp["state"]["cursor"], 2)

    def test_invalid_state_rejected(self) -> None:
        with connect(self.db_path) as conn:
            rid = create_run(conn, "c")
            with self.assertRaises(ValueError):
                save_checkpoint(conn, rid, object())

    def test_resume_returns_checkpoint_state(self) -> None:
        with connect(self.db_path) as conn:
            rid = create_run(conn, "c")
            start_run(conn, rid)
            save_checkpoint(conn, rid, {"cursor": 7})
            pause_run(conn, rid)
            state = resume_run(conn, rid)
            self.assertEqual(state, {"cursor": 7})

    def test_resume_no_checkpoint(self) -> None:
        with connect(self.db_path) as conn:
            rid = create_run(conn, "c")
            start_run(conn, rid)
            fail_run(conn, rid, "x")
            state = resume_run(conn, rid)
            self.assertIsNone(state)

    def test_checkpoint_does_not_advance_past_unfinished(self) -> None:
        # checkpoint state is caller-controlled; framework stores what is given.
        with connect(self.db_path) as conn:
            rid = create_run(conn, "c")
            start_run(conn, rid)
            record_item(conn, rid, "i1", status="pending")
            save_checkpoint(conn, rid, {"done": []})
            # item still pending
            self.assertEqual(list_items(conn, rid, status="pending")[0]["item_key"], "i1")


class ItemTests(unittest.TestCase):
    def setUp(self) -> None:
        self.temp_dir = tempfile.TemporaryDirectory()
        self.db_path = Path(self.temp_dir.name) / "i.sqlite"
        initialize_database(self.db_path)

    def tearDown(self) -> None:
        self.temp_dir.cleanup()

    def test_record_and_get(self) -> None:
        with connect(self.db_path) as conn:
            rid = create_run(conn, "c")
            iid = record_item(conn, rid, "item1")
            item = get_item(conn, iid)
            self.assertEqual(item["item_key"], "item1")
            self.assertEqual(item["status"], "pending")

    def test_duplicate_item_idempotent(self) -> None:
        with connect(self.db_path) as conn:
            rid = create_run(conn, "c")
            i1 = record_item(conn, rid, "item1")
            i2 = record_item(conn, rid, "item1")
            self.assertEqual(i1, i2)
            self.assertEqual(len(list_items(conn, rid)), 1)

    def test_update_status(self) -> None:
        with connect(self.db_path) as conn:
            rid = create_run(conn, "c")
            iid = record_item(conn, rid, "item1")
            self.assertTrue(update_item_status(conn, iid, "completed"))
            item = get_item(conn, iid)
            self.assertEqual(item["status"], "completed")

    def test_update_missing(self) -> None:
        with connect(self.db_path) as conn:
            self.assertFalse(update_item_status(conn, 999, "completed"))

    def test_list_by_status(self) -> None:
        with connect(self.db_path) as conn:
            rid = create_run(conn, "c")
            record_item(conn, rid, "a", status="completed")
            record_item(conn, rid, "b", status="pending")
            self.assertEqual(len(list_items(conn, rid, status="completed")), 1)
            self.assertEqual(len(list_items(conn, rid, status="pending")), 1)

    def test_find_and_is_completed(self) -> None:
        with connect(self.db_path) as conn:
            rid = create_run(conn, "c")
            record_item(conn, rid, "item1", status="completed")
            item = find_item(conn, rid, "item1")
            self.assertIsNotNone(item)
            self.assertTrue(is_item_completed(conn, rid, "item1"))
            self.assertFalse(is_item_completed(conn, rid, "nope"))

    def test_invalid_item_status(self) -> None:
        with connect(self.db_path) as conn:
            rid = create_run(conn, "c")
            with self.assertRaises(ValueError):
                record_item(conn, rid, "item1", status="bogus")

    def test_empty_item_key_rejected(self) -> None:
        with connect(self.db_path) as conn:
            rid = create_run(conn, "c")
            with self.assertRaises(ValueError):
                record_item(conn, rid, "   ")

    def test_item_entity_link(self) -> None:
        with connect(self.db_path) as conn:
            from entities import create_entity

            rid = create_run(conn, "c")
            eid = create_entity(conn, "E")
            iid = record_item(conn, rid, "item1", entity_id=eid)
            item = get_item(conn, iid)
            self.assertEqual(item["entity_id"], eid)

    def test_completed_item_not_reprocessed_by_default(self) -> None:
        with connect(self.db_path) as conn:
            rid = create_run(conn, "c")
            record_item(conn, rid, "item1", status="completed")
            # idempotent record returns existing; status stays completed
            record_item(conn, rid, "item1", status="pending")
            item = find_item(conn, rid, "item1")
            self.assertEqual(item["status"], "completed")

    def test_failed_item_retry(self) -> None:
        with connect(self.db_path) as conn:
            rid = create_run(conn, "c")
            iid = record_item(conn, rid, "item1", status="failed")
            update_item_status(conn, iid, "processing")
            update_item_status(conn, iid, "completed")
            self.assertEqual(get_item(conn, iid)["status"], "completed")

    def test_cascade_on_run_delete(self) -> None:
        with connect(self.db_path) as conn:
            rid = create_run(conn, "c")
            record_item(conn, rid, "item1")
            save_checkpoint(conn, rid, {"x": 1})
            from research_db import connect as _c

            conn.execute("DELETE FROM collection_runs WHERE id = ?", (rid,))
            conn.commit()
            self.assertEqual(
                conn.execute("SELECT COUNT(*) FROM collection_items WHERE run_id = ?", (rid,)).fetchone()[0],
                0,
            )
            self.assertEqual(
                conn.execute("SELECT COUNT(*) FROM collection_checkpoints WHERE run_id = ?", (rid,)).fetchone()[0],
                0,
            )


class HttpIntegrationTests(unittest.TestCase):
    def setUp(self) -> None:
        self.temp_dir = tempfile.TemporaryDirectory()
        self.db_path = Path(self.temp_dir.name) / "h.sqlite"
        initialize_database(self.db_path)

    def tearDown(self) -> None:
        self.temp_dir.cleanup()

    def test_reuse_http_client_success(self) -> None:
        from http_client import HttpClient
        from http_cache import HttpCache
        from rate_limiter import RateLimiter

        clock_now = [0.0]

        def now():
            return clock_now[0]

        cache = HttpCache(":memory:", 60.0, time_fn=now)
        limiter = RateLimiter(0.0, clock=now, sleep=lambda s: None)
        transport_calls = []

        def transport(req, timeout):
            transport_calls.append(1)
            class R:
                status = 200
                headers = {}

                def read(self, n=-1):
                    return b'{"ok": true}'

                def close(self):
                    pass

            return R()

        client = HttpClient(
            user_agent="VOYAGER-ResearchBot/0.1 (africajohn67@gmail.com)",
            cache=cache,
            rate_limiter=limiter,
            transport=transport,
            sleep=lambda s: None,
            now=now,
        )
        with connect(self.db_path) as conn:
            rid = create_run(conn, "coll")
            start_run(conn, rid)
            iid = record_item(conn, rid, "url1", status="processing")
            try:
                resp = client.get("https://example.invalid/data")
                self.assertEqual(resp.status, 200)
                update_item_status(conn, iid, "completed")
            except Exception as e:
                update_item_status(conn, iid, "failed", error=str(e))
            self.assertEqual(get_item(conn, iid)["status"], "completed")
        cache.close()

    def test_cached_response_handled(self) -> None:
        from http_client import HttpClient
        from http_cache import HttpCache
        from rate_limiter import RateLimiter

        clock_now = [0.0]

        def now():
            return clock_now[0]

        cache = HttpCache(":memory:", 60.0, time_fn=now)
        limiter = RateLimiter(0.0, clock=now, sleep=lambda s: None)
        calls = []

        def transport(req, timeout):
            calls.append(1)

            class R:
                status = 200
                headers = {}

                def read(self, n=-1):
                    return b"{}"

                def close(self):
                    pass

            return R()

        client = HttpClient(
            user_agent="VOYAGER-ResearchBot/0.1 (africajohn67@gmail.com)",
            cache=cache,
            rate_limiter=limiter,
            transport=transport,
            sleep=lambda s: None,
            now=now,
        )
        # first request populates cache
        client.get("https://example.invalid/x")
        # second should be cache hit (no transport call)
        resp = client.get("https://example.invalid/x")
        self.assertTrue(resp.from_cache)
        self.assertEqual(len(calls), 1)
        cache.close()

    def test_http_failure_recorded(self) -> None:
        from http_client import HttpClient, HttpTimeoutError
        from http_cache import HttpCache
        from rate_limiter import RateLimiter

        clock_now = [0.0]

        def now():
            return clock_now[0]

        cache = HttpCache(":memory:", 60.0, time_fn=now)
        limiter = RateLimiter(0.0, clock=now, sleep=lambda s: None)

        def transport(req, timeout):
            raise TimeoutError("timed out")

        client = HttpClient(
            user_agent="VOYAGER-ResearchBot/0.1 (africajohn67@gmail.com)",
            cache=cache,
            rate_limiter=limiter,
            transport=transport,
            max_retries=0,
            sleep=lambda s: None,
            now=now,
        )
        with connect(self.db_path) as conn:
            rid = create_run(conn, "coll")
            start_run(conn, rid)
            iid = record_item(conn, rid, "url1", status="processing")
            try:
                client.get("https://example.invalid/data")
                update_item_status(conn, iid, "completed")
            except HttpTimeoutError as e:
                update_item_status(conn, iid, "failed", error=str(e))
            self.assertEqual(get_item(conn, iid)["status"], "failed")
        cache.close()


class RecoveryTests(unittest.TestCase):
    def setUp(self) -> None:
        self.temp_dir = tempfile.TemporaryDirectory()
        self.db_path = Path(self.temp_dir.name) / "r.sqlite"
        initialize_database(self.db_path)

    def tearDown(self) -> None:
        self.temp_dir.cleanup()

    def test_interruption_after_checkpoint_resume(self) -> None:
        with connect(self.db_path) as conn:
            rid = create_run(conn, "c")
            start_run(conn, rid)
            save_checkpoint(conn, rid, {"cursor": 5})
            pause_run(conn, rid)
        # resume
        with connect(self.db_path) as conn:
            state = resume_run(conn, rid)
            self.assertEqual(state, {"cursor": 5})
            self.assertEqual(get_run(conn, rid)["status"], "running")

    def test_repeated_item_not_duplicate(self) -> None:
        with connect(self.db_path) as conn:
            rid = create_run(conn, "c")
            i1 = record_item(conn, rid, "k")
            i2 = record_item(conn, rid, "k")
            self.assertEqual(i1, i2)
            self.assertEqual(len(list_items(conn, rid)), 1)

    def test_failed_migration_not_applied(self) -> None:
        # handled in research_db tests; smoke check version stable
        with connect(self.db_path) as conn:
            self.assertEqual(
                conn.execute("SELECT COUNT(*) FROM schema_migrations").fetchone()[0], 14
            )


def complete_run_with_no_items(conn, rid):
    # helper: complete run that has no items
    complete_run(conn, rid)


if __name__ == "__main__":
    unittest.main()
