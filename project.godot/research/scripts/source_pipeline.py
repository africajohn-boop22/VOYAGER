"""Source discovery and resumable pipeline extensions for R6.8.3."""
from __future__ import annotations

import json
import sqlite3
from typing import Any, Optional

# pipeline imported lazily to avoid circular imports
from collection import (  # noqa: E402
    get_run,
    save_checkpoint,
    get_latest_checkpoint,
)
from research_db import connect  # noqa: E402


def discover_sources(conn, run_id: int, discovery_fn: Any, *args, **kwargs) -> list[dict[str, Any]]:
    """Run a discovery function and persist results as source_candidates.

    discovery_fn should return list of dicts with keys: name, ref, type, evaluation_notes.
    Returns list of source_candidate dicts.
    """
    run = get_run(conn, run_id)
    scs = []
    try:
        results = discovery_fn(*args, **kwargs) or []
    except Exception as exc:
        conn.execute(
            "UPDATE collection_runs SET status = 'failed', error = ? WHERE id = ?",
            (str(exc), run_id),
        )
        raise
    for r in results:
        # avoid duplicates
        existing = conn.execute(
            "SELECT id FROM source_candidates WHERE run_id = ? AND source_name = ?",
            (run_id, r.get("name")),
        ).fetchone()
        if existing:
            scs.append(dict(conn.execute("SELECT * FROM source_candidates WHERE id = ?", (existing["id"],)).fetchone()))
            continue
        cur = conn.execute(
            "INSERT INTO source_candidates (run_id, source_name, source_ref, source_type, status) VALUES (?,?,?,?,?)",
            (run_id, r.get("name"), r.get("ref"), r.get("type"), "discovered"),
        )
        sc_id = int(cur.lastrowid)
        if r.get("evaluation_notes"):
            from pipeline import evaluate_source
            evaluate_source(conn, sc_id, r["evaluation_notes"])
        sc = dict(conn.execute("SELECT * FROM source_candidates WHERE id = ?", (sc_id,)).fetchone())
        scs.append(sc)
    # checkpoint
    save_checkpoint(conn, run_id, {"discovered": len(scs), "stage": "discovery_complete"})
    return scs


def resume_pipeline(conn, run_id: int, *, auto_approve: bool = False) -> dict[str, Any]:
    """Resume an existing pipeline run from persisted state.

    Returns a report dict with current stage and status.
    """
    run = get_run(conn, run_id)
    cp = get_latest_checkpoint(conn, run_id)
    stage = cp["state"].get("stage") if cp else None

    # If run already completed, return status without re-running
    if run["status"] == "completed":
        return {"run_id": run_id, "status": "completed", "stage": "completed", "note": "already completed"}

    from pipeline import get_source_candidates
    scs = get_source_candidates(conn, run_id)
    approved = [s for s in scs if s["status"] == "approved"]
    pending = [s for s in scs if s["status"] in ("discovered", "evaluated", "awaiting_approval")]

    if pending and not auto_approve:
        # set awaiting approval
        conn.execute("UPDATE collection_runs SET status = 'paused', updated_at = datetime('now') WHERE id = ?", (run_id,))
        return {"run_id": run_id, "status": "awaiting_source_approval", "stage": "source_approval", "pending": len(pending), "approved": len(approved)}

    if auto_approve:
        for s in pending:
            approve_source(conn, s["id"])
        approved = [s for s in get_source_candidates(conn, run_id) if s["status"] == "approved"]
        pending = []

    if not approved and not pending:
        # no sources at all
        conn.execute("UPDATE collection_runs SET status = 'failed', error = 'no approved sources' WHERE id = ?", (run_id,))
        return {"run_id": run_id, "status": "failed", "stage": "source_approval", "error": "no approved sources"}

    if pending:
        return {"run_id": run_id, "status": "awaiting_source_approval", "stage": "source_approval", "pending": len(pending)}

    # All approved -> need to acquire. But we don't have records here; return ready for acquisition
    save_checkpoint(conn, run_id, {"stage": "ready_for_acquisition", "approved": len(approved)})
    return {"run_id": run_id, "status": "ready_for_acquisition", "stage": "ready_for_acquisition", "approved": len(approved)}
