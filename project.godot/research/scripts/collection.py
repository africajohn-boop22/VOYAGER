"""Collection infrastructure for VOYAGER research (R3.6)."""
from __future__ import annotations

import json
import sqlite3
from datetime import datetime, timezone
from typing import Any, Optional

_UNSET = object()

VALID_STATUSES = {"pending", "running", "paused", "completed", "failed"}
ITEM_STATUSES = {"pending", "processing", "completed", "failed"}

_TRANSITIONS = {
    "pending": {"running"},
    "running": {"completed", "failed", "paused"},
    "paused": {"running"},
    "failed": {"running"},
    "completed": set(),
}


class CollectionError(Exception):
    """Base error for collection framework failures."""


class InvalidTransitionError(CollectionError):
    """Raised for an invalid run status transition."""


class RunNotFoundError(CollectionError):
    """Raised when a collection run does not exist."""


def _now_iso() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def _row_to_dict(row: sqlite3.Row) -> dict[str, Any]:
    return {key: row[key] for key in row.keys()}


def _get_run(conn, run_id):
    row = conn.execute(
        "SELECT id, collector, status, total, progress, error, checkpoint_state, "
        "started_at, updated_at, completed_at FROM collection_runs WHERE id = ?",
        (run_id,),
    ).fetchone()
    if row is None:
        raise RunNotFoundError("run %d does not exist" % run_id)
    return _row_to_dict(row)


def create_run(conn, collector: str, total: Optional[int] = None) -> int:
    if not isinstance(collector, str) or not collector.strip():
        raise ValueError("collector must be a non-empty string")
    cursor = conn.execute(
        "INSERT INTO collection_runs (collector, total, status) VALUES (?, ?, 'pending')",
        (collector.strip(), total),
    )
    return int(cursor.lastrowid)


def get_run(conn, run_id: int) -> dict[str, Any]:
    return _get_run(conn, run_id)


def list_runs(conn, *, limit: Optional[int] = None, offset: int = 0) -> list[dict[str, Any]]:
    if limit is None:
        rows = conn.execute(
            "SELECT id, collector, status, total, progress, error, checkpoint_state, "
            "started_at, updated_at, completed_at FROM collection_runs "
            "ORDER BY id ASC LIMIT -1 OFFSET ?",
            (offset,),
        ).fetchall()
    else:
        if limit < 0:
            raise ValueError("limit must be non-negative")
        rows = conn.execute(
            "SELECT id, collector, status, total, progress, error, checkpoint_state, "
            "started_at, updated_at, completed_at FROM collection_runs "
            "ORDER BY id ASC LIMIT ? OFFSET ?",
            (limit, offset),
        ).fetchall()
    return [_row_to_dict(r) for r in rows]


def _set_status(conn, run_id: int, new_status: str) -> None:
    if new_status not in VALID_STATUSES:
        raise ValueError("invalid status: %s" % new_status)
    run = _get_run(conn, run_id)
    current = run["status"]
    if new_status not in _TRANSITIONS.get(current, set()):
        raise InvalidTransitionError(
            "cannot transition run %d from %s to %s" % (run_id, current, new_status)
        )
    conn.execute(
        "UPDATE collection_runs SET status = ?, updated_at = ? WHERE id = ?",
        (new_status, _now_iso(), run_id),
    )


def start_run(conn, run_id: int) -> None:
    _set_status(conn, run_id, "running")


def pause_run(conn, run_id: int) -> None:
    _set_status(conn, run_id, "paused")


def fail_run(conn, run_id: int, error: str) -> None:
    run = _get_run(conn, run_id)
    if run["status"] not in ("running", "paused"):
        raise InvalidTransitionError(
            "cannot fail run %d from %s" % (run_id, run["status"])
        )
    conn.execute(
        "UPDATE collection_runs SET status = 'failed', error = ?, updated_at = ? WHERE id = ?",
        (error, _now_iso(), run_id),
    )


def complete_run(conn, run_id: int) -> None:
    run = _get_run(conn, run_id)
    if run["status"] != "running":
        raise InvalidTransitionError(
            "cannot complete run %d from %s" % (run_id, run["status"])
        )
    # ensure no pending/processing/failed items
    unfinished = conn.execute(
        "SELECT COUNT(*) FROM collection_items WHERE run_id = ? AND status IN ('pending','processing','failed')",
        (run_id,),
    ).fetchone()[0]
    if unfinished:
        raise CollectionError("run %d has %d unfinished items" % (run_id, unfinished))
    conn.execute(
        "UPDATE collection_runs SET status = 'completed', completed_at = ?, updated_at = ? WHERE id = ?",
        (_now_iso(), _now_iso(), run_id),
    )


def update_progress(conn, run_id: int, progress: int, total: Any = _UNSET) -> None:
    run = _get_run(conn, run_id)
    if run["status"] == "completed":
        raise CollectionError("cannot update progress on completed run %d" % run_id)
    if total is _UNSET:
        conn.execute(
            "UPDATE collection_runs SET progress = ?, updated_at = ? WHERE id = ?",
            (progress, _now_iso(), run_id),
        )
    else:
        conn.execute(
            "UPDATE collection_runs SET progress = ?, total = ?, updated_at = ? WHERE id = ?",
            (progress, total, _now_iso(), run_id),
        )


def resume_run(conn, run_id: int) -> Optional[dict[str, Any]]:
    run = _get_run(conn, run_id)
    if run["status"] == "completed":
        raise CollectionError("cannot resume completed run %d" % run_id)
    if run["status"] not in ("paused", "failed", "pending"):
        raise InvalidTransitionError("cannot resume run %d from %s" % (run_id, run["status"]))
    # set to running
    if run["status"] != "running":
        conn.execute(
            "UPDATE collection_runs SET status = 'running', updated_at = ? WHERE id = ?",
            (_now_iso(), run_id),
        )
    # return latest checkpoint state
    cp = get_latest_checkpoint(conn, run_id)
    return cp["state"] if cp else None


# ---------------------------------------------------------------------------
# Checkpoints
# ---------------------------------------------------------------------------


def save_checkpoint(conn, run_id: int, state: Any) -> int:
    _get_run(conn, run_id)
    try:
        payload = json.dumps(state)
    except (TypeError, ValueError) as exc:
        raise ValueError("checkpoint state must be JSON serializable") from exc
    cursor = conn.execute(
        "INSERT INTO collection_checkpoints (run_id, state) VALUES (?, ?)",
        (run_id, payload),
    )
    # mirror latest into run row
    conn.execute(
        "UPDATE collection_runs SET checkpoint_state = ?, updated_at = ? WHERE id = ?",
        (payload, _now_iso(), run_id),
    )
    return int(cursor.lastrowid)


def get_latest_checkpoint(conn, run_id: int) -> Optional[dict[str, Any]]:
    _get_run(conn, run_id)
    row = conn.execute(
        "SELECT id, run_id, state, created_at FROM collection_checkpoints "
        "WHERE run_id = ? ORDER BY id DESC LIMIT 1",
        (run_id,),
    ).fetchone()
    if row is None:
        return None
    d = _row_to_dict(row)
    d["state"] = json.loads(d["state"])
    return d


def list_checkpoints(conn, run_id: int) -> list[dict[str, Any]]:
    _get_run(conn, run_id)
    rows = conn.execute(
        "SELECT id, run_id, state, created_at FROM collection_checkpoints "
        "WHERE run_id = ? ORDER BY id ASC",
        (run_id,),
    ).fetchall()
    out = []
    for r in rows:
        d = _row_to_dict(r)
        d["state"] = json.loads(d["state"])
        out.append(d)
    return out


# ---------------------------------------------------------------------------
# Collection items
# ---------------------------------------------------------------------------


def record_item(
    conn, run_id: int, item_key: str, *, status: str = "pending", entity_id: Optional[int] = None
) -> int:
    _get_run(conn, run_id)
    if not isinstance(item_key, str) or not item_key.strip():
        raise ValueError("item_key must be a non-empty string")
    if status not in ITEM_STATUSES:
        raise ValueError("invalid item status: %s" % status)
    item_key = item_key.strip()
    existing = conn.execute(
        "SELECT id FROM collection_items WHERE run_id = ? AND item_key = ?",
        (run_id, item_key),
    ).fetchone()
    if existing is not None:
        return int(existing["id"])
    cursor = conn.execute(
        "INSERT INTO collection_items (run_id, item_key, status, entity_id) VALUES (?, ?, ?, ?)",
        (run_id, item_key, status, entity_id),
    )
    return int(cursor.lastrowid)


def get_item(conn, item_id: int) -> Optional[dict[str, Any]]:
    row = conn.execute(
        "SELECT id, run_id, item_key, status, error, entity_id, created_at, updated_at "
        "FROM collection_items WHERE id = ?",
        (item_id,),
    ).fetchone()
    if row is None:
        return None
    return _row_to_dict(row)


def list_items(conn, run_id: int, *, status: Optional[str] = None) -> list[dict[str, Any]]:
    _get_run(conn, run_id)
    if status is None:
        rows = conn.execute(
            "SELECT id, run_id, item_key, status, error, entity_id, created_at, updated_at "
            "FROM collection_items WHERE run_id = ? ORDER BY id ASC",
            (run_id,),
        ).fetchall()
    else:
        rows = conn.execute(
            "SELECT id, run_id, item_key, status, error, entity_id, created_at, updated_at "
            "FROM collection_items WHERE run_id = ? AND status = ? ORDER BY id ASC",
            (run_id, status),
        ).fetchall()
    return [_row_to_dict(r) for r in rows]


def update_item_status(
    conn, item_id: int, status: str, *, error: Optional[str] = None, entity_id: Any = _UNSET
) -> bool:
    if status not in ITEM_STATUSES:
        raise ValueError("invalid item status: %s" % status)
    row = conn.execute(
        "SELECT id FROM collection_items WHERE id = ?", (item_id,)
    ).fetchone()
    if row is None:
        return False
    fields = ["status = ?", "updated_at = ?"]
    params: list[Any] = [status, _now_iso()]
    if error is not _UNSET:
        fields.append("error = ?")
        params.append(error)
    if entity_id is not _UNSET:
        fields.append("entity_id = ?")
        params.append(entity_id)
    params.append(item_id)
    conn.execute(
        "UPDATE collection_items SET %s WHERE id = ?" % ", ".join(fields), params
    )
    return True


def find_item(conn, run_id: int, item_key: str) -> Optional[dict[str, Any]]:
    _get_run(conn, run_id)
    row = conn.execute(
        "SELECT id, run_id, item_key, status, error, entity_id, created_at, updated_at "
        "FROM collection_items WHERE run_id = ? AND item_key = ?",
        (run_id, item_key.strip()),
    ).fetchone()
    if row is None:
        return None
    return _row_to_dict(row)


def is_item_completed(conn, run_id: int, item_key: str) -> bool:
    item = find_item(conn, run_id, item_key)
    return item is not None and item["status"] == "completed"
