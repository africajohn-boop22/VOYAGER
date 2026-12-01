"""Content quality audit for VOYAGER research (R4.9)."""
from __future__ import annotations

import sqlite3
from typing import Any, Optional

from questions import get_question, list_versions, list_answers, get_version  # noqa: E402
from rarity import get_rarity  # noqa: E402


def _norm(text: str) -> str:
    return " ".join(text.strip().split()).casefold()


def audit_question(conn, question_id: int) -> dict[str, Any]:
    q = get_question(conn, question_id)
    if q is None:
        return {"question_id": question_id, "error": "not found", "issues": ["question not found"], "ready": False}
    issues = []
    # structural
    if not q["prompt"] or not q["prompt"].strip():
        issues.append("empty prompt")
    versions = list_versions(conn, question_id)
    if not versions:
        issues.append("no answer-set versions")
    version_reports = []
    for v in versions:
        vid = v["id"]
        answers = list_answers(conn, vid)
        vissues = []
        if len(answers) == 0:
            vissues.append("no answers")
        # duplicate normalized
        seen = set()
        for a in answers:
            n = _norm(a["canonical_text"])
            if n in seen:
                vissues.append("duplicate answer: %s" % a["canonical_text"])
            seen.add(n)
            if not a["canonical_text"] or not a["canonical_text"].strip():
                vissues.append("empty answer label")
        # rarity
        missing_rarity = []
        for a in answers:
            if get_rarity(conn, a["id"]) is None:
                missing_rarity.append(a["id"])
        if missing_rarity:
            vissues.append("missing rarity for %d answers" % len(missing_rarity))
        # gem
        gems = [a for a in answers if a.get("is_selected_gem")]
        if len(gems) > 1:
            vissues.append("multiple gems selected")
        # alias collisions
        alias_norms = set()
        for a in answers:
            for al in conn.execute("SELECT normalized_alias FROM answer_aliases WHERE answer_id = ?", (a["id"],)).fetchall():
                if al["normalized_alias"] in alias_norms:
                    vissues.append("duplicate alias across answers: %s" % al["normalized_alias"])
                alias_norms.add(al["normalized_alias"])
        version_reports.append({"version_id": vid, "status": v["status"], "answer_count": len(answers), "issues": vissues})
        for i in vissues:
            issues.append("version %d: %s" % (vid, i))

    # readiness: any approved version with no issues
    ready_versions = [vr for vr in version_reports if vr["issues"] == [] and vr["status"] == "approved"]
    ready = len(ready_versions) > 0
    return {
        "question_id": question_id,
        "prompt": q["prompt"],
        "status": q["status"],
        "versions": version_reports,
        "issues": issues,
        "ready_for_approval": ready and len(issues) == 0,
    }


def audit_all(conn) -> list[dict[str, Any]]:
    rows = conn.execute("SELECT id FROM questions ORDER BY id ASC").fetchall()
    return [audit_question(conn, r["id"]) for r in rows]


def readiness(conn, version_id: int) -> dict[str, Any]:
    v = conn.execute("SELECT id, question_id, status FROM answer_set_versions WHERE id = ?", (version_id,)).fetchone()
    if v is None:
        return {"ready": False, "reasons": ["version not found"]}
    qid = v["question_id"]
    report = audit_question(conn, qid)
    reasons = []
    if v["status"] == "approved":
        reasons.append("already approved")
    # find version report
    vr = next((x for x in report["versions"] if x["version_id"] == version_id), None)
    if vr is None:
        reasons.append("version not found in audit")
    else:
        if vr["issues"]:
            reasons.extend(vr["issues"])
    ready = (len(reasons) == 0) and v["status"] in ("draft", "review")
    return {"version_id": version_id, "ready": ready, "reasons": reasons}
