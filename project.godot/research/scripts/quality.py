"""Answer-set quality assessment and release management (R6.6)."""
from __future__ import annotations

import hashlib
import json
import sqlite3
from typing import Any, Optional

from audit import audit_question  # noqa: E402
from questions import get_version, list_answers  # noqa: E402
from rarity import get_rarity  # noqa: E402
from verification import assess_completeness, get_verification_result  # noqa: E402
from curation import list_candidates  # noqa: E402


def set_scope(conn, version_id, *, inclusion=None, exclusion=None, limitations=None, edge_cases=None, semantic_notes=None) -> None:
    conn.execute(
        "INSERT OR REPLACE INTO answer_set_scope (version_id, inclusion_criteria, exclusion_criteria, scope_limitations, known_edge_cases, semantic_notes) "
        "VALUES (?,?,?,?,?,?)",
        (version_id, inclusion, exclusion, limitations, edge_cases, semantic_notes),
    )


def get_scope(conn, version_id) -> Optional[dict[str, Any]]:
    row = conn.execute("SELECT * FROM answer_set_scope WHERE version_id = ?", (version_id,)).fetchone()
    if row is None:
        return None
    return {k: row[k] for k in row.keys()}


def assess_quality(conn, version_id: int) -> dict[str, Any]:
    v = conn.execute("SELECT id, question_id, status FROM answer_set_versions WHERE id = ?", (version_id,)).fetchone()
    if v is None:
        return {"version_id": version_id, "error": "not found"}
    qid = v["question_id"]
    audit = audit_question(conn, qid)
    comp = assess_completeness(conn, version_id)
    # structural issues from audit for this version
    vr = next((x for x in audit["versions"] if x["version_id"] == version_id), {})
    structural_issues = vr.get("issues", [])
    # evidence: count answers with verification
    answers = list_answers(conn, version_id)
    unverified = 0
    conflicts = 0
    for a in answers:
        # check candidates? answers don't have verification directly; check via answer_candidates? skip
        pass
    # candidate conflicts
    cands = conn.execute("SELECT id FROM answer_candidates WHERE version_id = ?", (version_id,)).fetchall()
    for c in cands:
        vr2 = conn.execute("SELECT outcome FROM verification_results WHERE candidate_id = ?", (c["id"],)).fetchone()
        if vr2 and vr2["outcome"] == "conflicted":
            conflicts += 1
    # gem validity
    gems = [a for a in answers if a.get("is_selected_gem")]
    gem_issues = []
    if len(gems) > 1:
        gem_issues.append("multiple gems")
    # scope
    scope = get_scope(conn, version_id)
    scope_issues = [] if scope else ["no scope defined"]

    blockers = []
    warnings = []
    info = []
    if structural_issues:
        blockers.extend(structural_issues)
    if conflicts:
        blockers.append("%d conflicted verifications" % conflicts)
    if comp["status"] in ("partial",):
        warnings.append("incomplete answer set: %s" % comp["status"])
    if missing_rarity := [a["id"] for a in answers if get_rarity(conn, a["id"]) is None]:
        warnings.append("%d answers missing rarity" % len(missing_rarity))
    if gem_issues:
        blockers.extend(gem_issues)
    if scope_issues:
        warnings.extend(scope_issues)
    if not answers:
        blockers.append("no answers")

    # release readiness
    ready = (len(blockers) == 0) and v["status"] == "approved"
    return {
        "version_id": version_id,
        "question_id": qid,
        "status": v["status"],
        "structural_issues": structural_issues,
        "completeness": comp["status"],
        "completeness_issues": comp["issues"],
        "conflicts": conflicts,
        "gem_issues": gem_issues,
        "scope_issues": scope_issues,
        "blockers": blockers,
        "warnings": warnings,
        "info": info,
        "ready_for_release": ready and len(warnings) == 0,
    }


def _release_version_unchecked(
    conn,
    version_id: int,
    release_tag: str,
    output_dir: str,
    *,
    release_type: str,
    parent_release_id: Optional[int] = None,
    restored_from: Optional[int] = None,
) -> dict[str, Any]:
    from export import export, verify_export
    v = conn.execute("SELECT id, question_id, status FROM answer_set_versions WHERE id = ?", (version_id,)).fetchone()
    if v is None or v["status"] != "approved":
        return {"ok": False, "error": "version not approved"}
    q = assess_quality(conn, version_id)
    if q["blockers"]:
        return {"ok": False, "errors": q["blockers"]}
    # export
    res = export(conn, output_dir, question_ids=[v["question_id"]], dry_run=False)
    if not res.get("ok"):
        return res
    # record release
    conn.execute(
        "INSERT INTO answer_set_releases "
        "(version_id, release_tag, content_checksum, parent_release_id, release_type, restored_from) "
        "VALUES (?,?,?,?,?,?)",
        (version_id, release_tag, res["checksum"], parent_release_id, release_type, restored_from),
    )
    rid = conn.execute(
        "SELECT id FROM answer_set_releases WHERE version_id = ? AND release_tag = ? "
        "ORDER BY id DESC LIMIT 1",
        (version_id, release_tag),
    ).fetchone()["id"]
    return {
        "ok": True,
        "release_id": rid,
        "release_tag": release_tag,
        "checksum": res["checksum"],
        "exported": res["exported"],
    }


def release_version(
    conn,
    version_id: int,
    release_tag: str,
    output_dir: str,
    *,
    release_type: str = "successor",
    parent_release_id: Optional[int] = None,
    restored_from: Optional[int] = None,
) -> dict[str, Any]:
    """Public compatibility wrapper routed through central lineage validation."""
    from collection_identity import release_with_lineage
    return release_with_lineage(
        conn,
        version_id,
        release_tag,
        output_dir,
        release_type=release_type,
        parent_release_id=parent_release_id,
        restored_from=restored_from,
    )


def list_releases(conn, version_id=None) -> list[dict[str, Any]]:
    if version_id is None:
        rows = conn.execute("SELECT * FROM answer_set_releases ORDER BY id ASC").fetchall()
    else:
        rows = conn.execute("SELECT * FROM answer_set_releases WHERE version_id = ? ORDER BY id ASC", (version_id,)).fetchall()
    return [{k: r[k] for k in r.keys()} for r in rows]


def withdraw_release(conn, release_id: int) -> bool:
    row = conn.execute("SELECT id, withdrawn_at FROM answer_set_releases WHERE id = ?", (release_id,)).fetchone()
    if row is None or row["withdrawn_at"] is not None:
        return False
    conn.execute("UPDATE answer_set_releases SET withdrawn_at = datetime('now') WHERE id = ?", (release_id,))
    return True
