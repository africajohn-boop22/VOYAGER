"""Review queue and decision management for VOYAGER research (R6.5)."""
from __future__ import annotations

import sqlite3
from datetime import datetime, timezone
from typing import Any, Optional

from audit import audit_question  # noqa: E402
from verification import get_verification_result, assess_completeness  # noqa: E402
from integrity import find_duplicate_candidates  # noqa: E402


def _now_iso() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


VALID_DECISIONS = {"approve", "reject", "defer", "request_evidence", "identity_clarification"}


def build_review_queue(conn) -> list[dict[str, Any]]:
    """Build a deterministic review queue from existing records."""
    items = []
    # candidates pending
    rows = conn.execute(
        "SELECT id, version_id, qid, label, status, created_at FROM answer_candidates WHERE status IN ('pending','deferred') ORDER BY id ASC"
    ).fetchall()
    for r in rows:
        # priority: conflicted verification -> high
        vr = conn.execute("SELECT outcome FROM verification_results WHERE candidate_id = ?", (r["id"],)).fetchone()
        outcome = vr["outcome"] if vr else None
        priority = 1
        if outcome == "conflicted":
            priority = 0
        elif outcome in ("insufficient_evidence", "unverifiable"):
            priority = 2
        items.append({
            "target_type": "candidate",
            "target_id": r["id"],
            "version_id": r["version_id"],
            "label": r["label"],
            "status": r["status"],
            "verification_outcome": outcome,
            "priority": priority,
            "reason": "candidate %s (%s)" % (r["status"], outcome or "unverified"),
        })
    # potential duplicate entities
    entities = conn.execute("SELECT id FROM entities ORDER BY id ASC").fetchall()
    for e in entities:
        cands = find_duplicate_candidates(conn, e["id"])
        for c in cands:
            items.append({
                "target_type": "entity",
                "target_id": e["id"],
                "related_id": c["entity_id"],
                "priority": 1,
                "reason": "potential duplicate entity",
                "evidence": c["evidence"],
            })
    # answer sets with completeness issues
    versions = conn.execute("SELECT id, question_id, status FROM answer_set_versions ORDER BY id ASC").fetchall()
    for v in versions:
        comp = assess_completeness(conn, v["id"])
        if comp["status"] != "complete" or comp["issues"]:
            items.append({
                "target_type": "answer_set",
                "target_id": v["id"],
                "question_id": v["question_id"],
                "status": v["status"],
                "priority": 2,
                "reason": "answer set %s: %s" % (comp["status"], "; ".join(comp["issues"]) if comp["issues"] else "review"),
                "completeness": comp["status"],
            })
    # sort by priority then target_id
    items.sort(key=lambda x: (x.get("priority", 9), x.get("target_id", 0)))
    return items


def record_decision(conn, target_type, target_id, decision, *, reviewer=None, reason=None, previous_status=None, resulting_status=None) -> int:
    if decision not in VALID_DECISIONS:
        raise ValueError("invalid decision: %s" % decision)
    cursor = conn.execute(
        "INSERT INTO review_decisions (target_type, target_id, decision, reviewer, reason, previous_status, resulting_status) VALUES (?,?,?,?,?,?,?)",
        (target_type, target_id, decision, reviewer, reason, previous_status, resulting_status),
    )
    return int(cursor.lastrowid)


def list_decisions(conn, *, target_type=None, target_id=None) -> list[dict[str, Any]]:
    clauses = []
    params = []
    if target_type:
        clauses.append("target_type = ?")
        params.append(target_type)
    if target_id is not None:
        clauses.append("target_id = ?")
        params.append(target_id)
    where = (" WHERE " + " AND ".join(clauses)) if clauses else ""
    rows = conn.execute(
        "SELECT * FROM review_decisions%s ORDER BY id ASC" % where, params
    ).fetchall()
    return [{k: r[k] for k in r.keys()} for r in rows]


def answer_set_review(conn, version_id: int) -> dict[str, Any]:
    v = conn.execute("SELECT id, question_id, status FROM answer_set_versions WHERE id = ?", (version_id,)).fetchone()
    if v is None:
        return {"error": "version not found"}
    comp = assess_completeness(conn, version_id)
    # conflicts count
    conflicts = conn.execute(
        "SELECT COUNT(*) FROM verification_results vr JOIN answer_candidates ac ON ac.id = vr.candidate_id "
        "WHERE ac.version_id = ? AND vr.outcome = 'conflicted'", (version_id,)
    ).fetchone()[0]
    return {
        "version_id": version_id,
        "question_id": v["question_id"],
        "status": v["status"],
        "completeness": comp["status"],
        "issues": comp["issues"],
        "conflicts": conflicts,
        "ready_for_approval": comp["status"] == "complete" and conflicts == 0 and v["status"] in ("draft", "review"),
    }


def review_summary(conn) -> dict[str, Any]:
    total = conn.execute("SELECT COUNT(*) FROM review_decisions").fetchone()[0]
    by_decision = {}
    for r in conn.execute("SELECT decision, COUNT(*) c FROM review_decisions GROUP BY decision").fetchall():
        by_decision[r["decision"]] = r["c"]
    queue = build_review_queue(conn)
    return {
        "decisions_recorded": total,
        "by_decision": by_decision,
        "queue_size": len(queue),
    }
