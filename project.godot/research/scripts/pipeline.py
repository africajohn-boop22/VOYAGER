"""Orchestrated research pipeline for VOYAGER (R6.8.4)."""
from __future__ import annotations

import sqlite3
from typing import Any, Optional

from generation import create_specification, run_generation, AnswerSetSpec  # noqa: E402
from verification import verify_candidate, assess_completeness  # noqa: E402
from audit import audit_question  # noqa: E402
from quality import assess_quality  # noqa: E402
from review import build_review_queue  # noqa: E402
from acquisition import normalise_records, acquire_json  # noqa: E402
# source_pipeline is imported lazily to avoid circular imports
from collection import create_run, start_run, complete_run, fail_run, get_run, save_checkpoint, get_latest_checkpoint  # noqa: E402


def _create_source_candidate(conn, run_id, name, ref=None, stype=None):
    cur = conn.execute(
        "INSERT INTO source_candidates (run_id, source_name, source_ref, source_type, status) VALUES (?,?,?,?,?)",
        (run_id, name, ref, stype, "discovered"),
    )
    return int(cur.lastrowid)


def get_source_candidates(conn, run_id: int) -> list[dict[str, Any]]:
    rows = conn.execute("SELECT * FROM source_candidates WHERE run_id = ? ORDER BY id ASC", (run_id,)).fetchall()
    return [{k: r[k] for k in r.keys()} for r in rows]


def evaluate_source(conn, sc_id: int, notes: str = "") -> None:
    row = conn.execute("SELECT id FROM source_candidates WHERE id = ?", (sc_id,)).fetchone()
    if row is None:
        raise ValueError("source candidate %d not found" % sc_id)
    conn.execute(
        "UPDATE source_candidates SET status = 'evaluated', evaluation_notes = ? WHERE id = ?",
        (notes, sc_id),
    )


def approve_source(conn, sc_id: int) -> None:
    row = conn.execute("SELECT id FROM source_candidates WHERE id = ?", (sc_id,)).fetchone()
    if row is None:
        raise ValueError("source candidate %d not found" % sc_id)
    conn.execute("UPDATE source_candidates SET status = 'approved' WHERE id = ?", (sc_id,))


def reject_source(conn, sc_id: int, reason: str = "") -> None:
    row = conn.execute("SELECT id FROM source_candidates WHERE id = ?", (sc_id,)).fetchone()
    if row is None:
        raise ValueError("source candidate %d not found" % sc_id)
    conn.execute("UPDATE source_candidates SET status = 'rejected', evaluation_notes = ? WHERE id = ?", (reason, sc_id))


def run_pipeline(conn, spec, acquired_records=None, field_map=None, *, source_name="source",
                 mode="import", sources=None, discovery_fn=None, run_id=None,
                 auto_approve_sources=False) -> dict[str, Any]:
    """Orchestrate research pipeline.

    mode='import': caller-supplied records (existing behaviour).
    mode='full': source discovery -> evaluation -> approval checkpoint -> acquisition -> ...
    If run_id is provided, resume that run instead of creating a new one.
    """
    report = {"stages": {}, "status": "completed", "mode": mode}

    # Resume existing run
    if run_id is not None:
        return resume_pipeline(conn, run_id)
        # find spec from run? We need spec_id. Store in checkpoint.
        cp = get_latest_checkpoint(conn, run_id)
        if cp and cp.get("state", {}).get("spec_id"):
            spec_id = cp["state"]["spec_id"]
            vid = cp["state"]["version_id"]
            qid = cp["state"]["question_id"]
        else:
            # can't resume without spec info
            report["status"] = "failed"
            report["stages"]["resume"] = {"error": "no spec info in checkpoint"}
            return report
        # update report
        report["run_id"] = run_id
        report["stages"]["specification"] = {"question_id": qid, "version_id": vid}
    else:
        # validate spec
        errs = spec.validate()
        if errs:
            report["status"] = "failed"
            report["stages"]["spec"] = {"ok": False, "errors": errs}
            return report
        report["stages"]["spec"] = {"ok": True}
        spec_res = create_specification(conn, spec)
        qid = spec_res["question_id"]
        vid = spec_res["version_id"]
        report["stages"]["specification"] = {"question_id": qid, "version_id": vid}
        run_id = create_run(conn, "pipeline:%s" % (spec.subject if hasattr(spec, "subject") else "run"))
        start_run(conn, run_id)
        report["run_id"] = run_id
        save_checkpoint(conn, run_id, {"stage": "spec_created", "spec_id": spec.id if hasattr(spec, "id") else None, "question_id": qid, "version_id": vid})
        # Actually store spec_id as run_id? We'll store question_id/version_id only.
        save_checkpoint(conn, run_id, {"stage": "spec_created", "question_id": qid, "version_id": vid})

    if mode == "import":
        records = acquired_records or []
        fm = field_map or {}
        candidates_raw = normalise_records(records, fm) if records else []
        report["stages"]["normalise"] = {"records": len(records), "candidates": len(candidates_raw)}
        gen = run_generation(conn, vid, candidates_raw, run_label="pipeline:%s" % (spec.subject if hasattr(spec, "subject") else "import"))
        report["stages"]["generation"] = gen
        cands = conn.execute("SELECT id FROM answer_candidates WHERE version_id = ?", (vid,)).fetchall()
        outcomes = {}
        for c in cands:
            r = verify_candidate(conn, c["id"])
            outcomes[r["outcome"]] = outcomes.get(r["outcome"], 0) + 1
        report["stages"]["verification"] = outcomes
        comp = assess_completeness(conn, vid)
        report["stages"]["completeness"] = comp
        queue = build_review_queue(conn)
        report["stages"]["review_queue"] = {"size": len(queue)}
        report["stages"]["quality"] = {"note": "quality assessment requires approved version; skipped pre-approval"}
        if comp["status"] in ("partial",) and comp["issues"]:
            report["status"] = "completed_with_warnings"
        try:
            complete_run(conn, run_id)
        except Exception:
            pass
        return report

    # full mode
    run = get_run(conn, run_id)
    cp = get_latest_checkpoint(conn, run_id)
    stage = cp["state"].get("stage") if cp else None

    from source_pipeline import discover_sources
    # Discovery
    scs = get_source_candidates(conn, run_id)
    if not scs and sources:
        for s in sources:
            sc_id = _create_source_candidate(conn, run_id, s.get("name", "unknown"), s.get("ref"), s.get("type"))
            if s.get("evaluation_notes"):
                evaluate_source(conn, sc_id, s["evaluation_notes"])
            if s.get("approved"):
                approve_source(conn, sc_id)
            if s.get("rejected"):
                reject_source(conn, sc_id, s.get("reason", ""))
        scs = get_source_candidates(conn, run_id)
    if not scs:
        discovery_fn = discovery_fn or (lambda spec=None: [])
        try:
            discovered_list = discovery_fn(spec) or []
            scs = discover_sources(conn, run_id, lambda: discovered_list)
            for sc in scs:
                if sc["status"] == "discovered":
                    evaluate_source(conn, sc["id"], "auto-evaluated")
            # store records in checkpoint for acquisition
            save_checkpoint(conn, run_id, {"stage": "discovery_complete", "question_id": qid, "version_id": vid, "discovered": discovered_list})
            stage = "discovery_complete"
        except Exception as exc:
            conn.execute("UPDATE collection_runs SET status = 'failed', error = ? WHERE id = ?", (str(exc), run_id))
            report["status"] = "failed"
            report["stages"]["discovery"] = {"error": str(exc)}
            return report

    scs = get_source_candidates(conn, run_id)
    report["stages"]["discovery"] = {"sources": len(scs)}

    # Approval check
    approved_scs = [s for s in scs if s["status"] == "approved"]
    pending_scs = [s for s in scs if s["status"] in ("discovered", "evaluated", "awaiting_approval")]

    # auto-approve if requested
    if auto_approve_sources and pending_scs:
        for s in pending_scs:
            approve_source(conn, s["id"])
        approved_scs = [s for s in get_source_candidates(conn, run_id) if s["status"] == "approved"]
        pending_scs = []

    if pending_scs:
        # set awaiting approval
        conn.execute("UPDATE collection_runs SET status = 'paused', updated_at = datetime('now') WHERE id = ?", (run_id,))
        save_checkpoint(conn, run_id, {"stage": "awaiting_source_approval", "question_id": qid, "version_id": vid})
        report["status"] = "awaiting_source_approval"
        report["stages"]["source_approval"] = {"approved": len(approved_scs), "pending": len(pending_scs)}
        return report

    if not approved_scs:
        conn.execute("UPDATE collection_runs SET status = 'failed', error = 'no approved sources' WHERE id = ?", (run_id,))
        report["status"] = "failed"
        report["stages"]["source_approval"] = {"approved": 0, "pending": 0, "error": "no approved sources"}
        return report

    report["stages"]["source_approval"] = {"approved": len(approved_scs)}

    # Acquisition: use records from checkpoint (discovered) or provided sources
    all_records = []
    all_field_maps = {}
    cp_state = (get_latest_checkpoint(conn, run_id) or {}).get("state", {})
    discovered_list = cp_state.get("discovered", [])
    approved_names = {s["source_name"] for s in get_source_candidates(conn, run_id) if s["status"] == "approved"}
    for src in discovered_list:
        if src.get("name") in approved_names or src.get("approved"):
            all_records.extend(src.get("records", []))
            all_field_maps.update(src.get("field_map", {}))
    # also use provided sources
    for src in (sources or []):
        if src.get("approved"):
            all_records.extend(src.get("records", []))
            all_field_maps.update(src.get("field_map", {}))

    if all_records:
        acq = acquire_json(conn, "pipeline", all_records, required_fields=[], run_label="acquire:pipeline")
        report["stages"]["acquisition"] = acq
    else:
        report["stages"]["acquisition"] = {"status": "no_records"}

    # normalise
    fm = all_field_maps if all_field_maps else (field_map or {})
    candidates_raw = normalise_records(all_records, fm) if all_records else []
    report["stages"]["normalise"] = {"records": len(all_records), "candidates": len(candidates_raw)}

    # generate
    gen = run_generation(conn, vid, candidates_raw, run_label="pipeline:%s" % spec.subject)
    report["stages"]["generation"] = gen

    # verify
    cands = conn.execute("SELECT id FROM answer_candidates WHERE version_id = ?", (vid,)).fetchall()
    outcomes = {}
    for c in cands:
        r = verify_candidate(conn, c["id"])
        outcomes[r["outcome"]] = outcomes.get(r["outcome"], 0) + 1
    report["stages"]["verification"] = outcomes

    # completeness
    comp = assess_completeness(conn, vid)
    report["stages"]["completeness"] = comp

    # review queue
    queue = build_review_queue(conn)
    report["stages"]["review_queue"] = {"size": len(queue)}

    # quality (pre-approval skipped)
    report["stages"]["quality"] = {"note": "quality assessment requires approved version; skipped pre-approval"}

    # complete run
    try:
        complete_run(conn, run_id)
    except Exception:
        pass
    save_checkpoint(conn, run_id, {"stage": "completed", "question_id": qid, "version_id": vid})

    if comp["status"] in ("partial",) and comp["issues"]:
        report["status"] = "completed_with_warnings"
    return report


def resume_pipeline(conn, run_id: int) -> dict[str, Any]:
    """Resume an existing pipeline run. Returns report."""
    run = get_run(conn, run_id)
    cp = get_latest_checkpoint(conn, run_id)
    cp_state = cp["state"] if cp else {}

    if run["status"] == "completed":
        return {"run_id": run_id, "status": "completed", "stage": "completed", "note": "already completed"}

    qid = cp_state.get("question_id")
    vid = cp_state.get("version_id")
    if qid is None or vid is None:
        return {"run_id": run_id, "status": "failed", "stage": "resume", "error": "missing spec info in checkpoint"}

    scs = get_source_candidates(conn, run_id)
    approved = [s for s in scs if s["status"] == "approved"]
    pending = [s for s in scs if s["status"] in ("discovered", "evaluated")]

    if pending:
        conn.execute("UPDATE collection_runs SET status = 'paused' WHERE id = ?", (run_id,))
        return {"run_id": run_id, "status": "awaiting_source_approval", "stage": "source_approval", "pending": len(pending), "approved": len(approved)}

    if not approved and scs:
        conn.execute("UPDATE collection_runs SET status = 'failed', error = 'no approved sources' WHERE id = ?", (run_id,))
        return {"run_id": run_id, "status": "failed", "stage": "source_approval", "error": "no approved sources"}

    # Acquisition: use records from checkpoint discovered list or approved sources
    discovered_list = cp_state.get("discovered", [])
    all_records = []
    all_field_maps = {}
    approved_names = {s["source_name"] for s in scs if s["status"] == "approved"}
    for src in discovered_list:
        if src.get("name") in approved_names or src.get("approved"):
            all_records.extend(src.get("records", []))
            all_field_maps.update(src.get("field_map", {}))

    # idempotency: if candidates already exist, skip generation
    existing_cands = conn.execute("SELECT COUNT(*) FROM answer_candidates WHERE version_id = ?", (vid,)).fetchone()[0]
    if existing_cands == 0 and all_records:
        acq = acquire_json(conn, "pipeline", all_records, required_fields=[], run_label="acquire:pipeline")
        candidates_raw = normalise_records(all_records, all_field_maps)
        gen = run_generation(conn, vid, candidates_raw, run_label="pipeline:resume")
    else:
        acq = {"status": "already_acquired"}
        gen = {"status": "already_generated"}

    cands = conn.execute("SELECT id FROM answer_candidates WHERE version_id = ?", (vid,)).fetchall()
    outcomes = {}
    for c in cands:
        r = verify_candidate(conn, c["id"])
        outcomes[r["outcome"]] = outcomes.get(r["outcome"], 0) + 1

    comp = assess_completeness(conn, vid)
    queue = build_review_queue(conn)

    try:
        complete_run(conn, run_id)
    except Exception:
        pass
    save_checkpoint(conn, run_id, {"stage": "completed", "question_id": qid, "version_id": vid})

    status = "completed_with_warnings" if (comp["status"] == "partial" and comp["issues"]) else "completed"
    conn.execute("UPDATE collection_runs SET status = ? WHERE id = ?", (status, run_id))
    return {"run_id": run_id, "status": status, "stage": "completed", "acquisition": acq, "generation": gen, "verification": outcomes, "completeness": comp, "review_queue": {"size": len(queue)}}
