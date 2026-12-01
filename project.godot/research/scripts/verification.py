"""Evidence-based factual verification for VOYAGER research (R6.3)."""
from __future__ import annotations

import sqlite3
from datetime import datetime, timezone
from typing import Any, Optional

VALID_EVIDENCE_TYPES = {"supports", "contradicts", "irrelevant", "outdated"}
VALID_OUTCOMES = {"supported", "corroborated", "conflicted", "insufficient_evidence", "outdated", "unverifiable"}


def _now_iso() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def add_evidence(conn, candidate_id, claim, *, source_id=None, source_url=None, source_title=None,
                  excerpt=None, evidence_type="supports", published_at=None,
                  independence_group=None, assessment=None) -> int:
    if evidence_type not in VALID_EVIDENCE_TYPES:
        raise ValueError("invalid evidence_type: %s" % evidence_type)
    cursor = conn.execute(
        "INSERT INTO candidate_evidence (candidate_id, source_id, source_url, source_title, claim, excerpt, "
        "evidence_type, published_at, independence_group, assessment) VALUES (?,?,?,?,?,?,?,?,?,?)",
        (candidate_id, source_id, source_url, source_title, claim, excerpt, evidence_type, published_at,
         independence_group, assessment),
    )
    return int(cursor.lastrowid)


def get_evidence(conn, candidate_id: int) -> list[dict[str, Any]]:
    rows = conn.execute(
        "SELECT * FROM candidate_evidence WHERE candidate_id = ? ORDER BY id ASC", (candidate_id,)
    ).fetchall()
    return [{k: r[k] for k in r.keys()} for r in rows]


def assess_independence(evidence_list: list[dict[str, Any]]) -> dict[str, Any]:
    """Assess source independence among evidence records.

    Returns groups of supporters, unknown-count, and dependent pairs.
    Different URLs/publishers are NOT automatically independent; group must be set.
    """
    supporters = [e for e in evidence_list if e.get("evidence_type") == "supports"]
    groups: dict[str, list[dict]] = {}
    unknown = []
    for e in supporters:
        g = e.get("independence_group")
        if not g:
            unknown.append(e)
        else:
            groups.setdefault(g, []).append(e)
    independent_groups = len(groups)
    return {
        "supporter_count": len(supporters),
        "independent_groups": independent_groups,
        "unknown_independence_count": len(unknown),
        "groups": {k: len(v) for k, v in groups.items()},
    }


def verify_candidate(conn, candidate_id: int) -> dict[str, Any]:
    evs = get_evidence(conn, candidate_id)
    if not evs:
        outcome = "insufficient_evidence"
        explanation = "no evidence recorded"
    else:
        supports = [e for e in evs if e["evidence_type"] == "supports"]
        contradicts = [e for e in evs if e["evidence_type"] == "contradicts"]
        outdated = [e for e in evs if e["evidence_type"] == "outdated"]
        indep = assess_independence(evs)
        if outdated:
            outcome = "outdated"
            explanation = "outdated evidence present"
        elif contradicts:
            outcome = "conflicted"
            explanation = "contradictory evidence present (%d contradicting vs %d supporting)" % (len(contradicts), len(supports))
        elif not supports:
            outcome = "unverifiable"
            explanation = "no supporting evidence"
        else:
            if indep["independent_groups"] >= 2:
                outcome = "corroborated"
                explanation = "independent supporting evidence from %d groups" % indep["independent_groups"]
            else:
                outcome = "supported"
                explanation = "supporting evidence present (independence: %s)" % ("unknown" if indep["independent_groups"] == 0 else "single group")
    conn.execute(
        "INSERT OR REPLACE INTO verification_results (candidate_id, outcome, explanation) VALUES (?,?,?)",
        (candidate_id, outcome, explanation),
    )
    return {"candidate_id": candidate_id, "outcome": outcome, "explanation": explanation,
            "independence": assess_independence(evs)}


def assess_completeness(conn, version_id: int) -> dict[str, Any]:
    """Assess answer-set completeness without inventing totals."""
    answers = conn.execute("SELECT id FROM answers WHERE version_id = ?", (version_id,)).fetchall()
    total = len(answers)
    issues = []
    # duplicate normalized
    norms = conn.execute(
        "SELECT normalized_text, COUNT(*) c FROM answers WHERE version_id = ? GROUP BY normalized_text HAVING c > 1",
        (version_id,),
    ).fetchall()
    if norms:
        issues.append("duplicate answers: %d" % len(norms))
    # unresolved candidates
    cands = conn.execute(
        "SELECT COUNT(*) FROM answer_candidates WHERE version_id = ? AND status = 'pending'",
        (version_id,),
    ).fetchone()[0]
    if cands:
        issues.append("%d pending candidates" % cands)
    # conflicts
    conflicts = conn.execute(
        "SELECT COUNT(*) FROM verification_results vr JOIN answer_candidates ac ON ac.id = vr.candidate_id "
        "WHERE ac.version_id = ? AND vr.outcome = 'conflicted'", (version_id,)
    ).fetchone()[0]
    if conflicts:
        issues.append("%d conflicted verifications" % conflicts)
    # missing rarity
    missing_r = conn.execute(
        "SELECT COUNT(*) FROM answers a LEFT JOIN answer_rarity r ON r.answer_id = a.id WHERE a.version_id = ? AND r.answer_id IS NULL",
        (version_id,),
    ).fetchone()[0]
    if missing_r:
        issues.append("%d answers missing rarity" % missing_r)
    if total == 0:
        status = "partial"
        issues.append("no answers")
    elif len(issues) == 0:
        status = "complete"
    elif len(issues) <= 2:
        status = "substantially_complete"
    else:
        status = "partial"
    # unknown if no enumerable reference total
    return {"version_id": version_id, "total_answers": total, "status": status, "issues": issues}


def get_verification_result(conn, candidate_id: int) -> Optional[dict[str, Any]]:
    row = conn.execute(
        "SELECT candidate_id, outcome, explanation, evaluated_at FROM verification_results WHERE candidate_id = ?",
        (candidate_id,),
    ).fetchone()
    if row is None:
        return None
    return {k: row[k] for k in row.keys()}


def summarize(conn, candidate_ids: list[int]) -> dict[str, int]:
    results = {}
    for cid in candidate_ids:
        r = get_verification_result(conn, cid)
        if r is None:
            verify_candidate(conn, cid)
            r = get_verification_result(conn, cid)
        results[r["outcome"]] = results.get(r["outcome"], 0) + 1
    return results
