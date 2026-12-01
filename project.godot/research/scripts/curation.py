"""Candidate review and curation for VOYAGER research (R4.5)."""
from __future__ import annotations

import sqlite3
from datetime import datetime, timezone
from typing import Any, Optional

from questions import (  # noqa: E402
    create_answer,
    create_alias,
    associate_answer_source,
    get_answer,
    get_version,
    _normalize,
    _version_status,
    VersionImmutableError,
)
from sources import create_source  # noqa: E402

VALID_STATUSES = {"pending", "accepted", "rejected", "deferred"}
_TRANSITIONS = {
    "pending": {"accepted", "rejected", "deferred"},
    "deferred": {"pending", "rejected"},
    "rejected": set(),
    "accepted": set(),
}


class CurationError(Exception):
    """Base error for curation failures."""


class InvalidTransitionError(CurationError):
    """Raised for an invalid candidate status transition."""


class CandidateNotFoundError(CurationError):
    """Raised when a candidate does not exist."""


class CandidateConflictError(CurationError):
    """Raised when acceptance would conflict with existing content."""


def _now_iso() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def _get_candidate(conn, cid):
    row = conn.execute(
        "SELECT id, version_id, qid, label, normalized_label, description, sitelinks, "
        "source_url, template_id, collection_run_id, status, review_note, accepted_answer_id, "
        "decided_at, created_at FROM answer_candidates WHERE id = ?",
        (cid,),
    ).fetchone()
    if row is None:
        raise CandidateNotFoundError("candidate %d does not exist" % cid)
    return {k: row[k] for k in row.keys()}


def create_candidate(
    conn,
    version_id: int,
    label: str,
    *,
    qid: Optional[str] = None,
    description: Optional[str] = None,
    sitelinks: Optional[int] = None,
    source_url: Optional[str] = None,
    template_id: Optional[str] = None,
    collection_run_id: Optional[int] = None,
    aliases: Optional[list[str]] = None,
    source_ids: Optional[list[int]] = None,
) -> int:
    vs = _version_status(conn, version_id)
    if vs is None:
        raise ValueError("version %d does not exist" % version_id)
    if not _editable(vs) if False else vs not in ("draft", "review"):
        raise VersionImmutableError("version %d is not editable" % version_id)
    label = label.strip()
    if not label:
        raise ValueError("label must not be empty")
    norm = _normalize(label)
    # idempotency: existing pending candidate with same version + normalized label
    existing = conn.execute(
        "SELECT id FROM answer_candidates WHERE version_id = ? AND normalized_label = ? AND status = 'pending'",
        (version_id, norm),
    ).fetchone()
    if existing:
        return int(existing["id"])
    cursor = conn.execute(
        "INSERT INTO answer_candidates (version_id, qid, label, normalized_label, description, sitelinks, source_url, template_id, collection_run_id) "
        "VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)",
        (version_id, qid, label, norm, description, sitelinks, source_url, template_id, collection_run_id),
    )
    cid = int(cursor.lastrowid)
    for a in (aliases or []):
        a = a.strip()
        if a:
            conn.execute(
                "INSERT INTO candidate_aliases (candidate_id, alias_text, normalized_alias) VALUES (?, ?, ?)",
                (cid, a, _normalize(a)),
            )
    for sid in (source_ids or []):
        conn.execute(
            "INSERT OR IGNORE INTO candidate_sources (candidate_id, source_id) VALUES (?, ?)",
            (cid, sid),
        )
    return cid


def _editable(vs):
    return vs in ("draft", "review")


def get_candidate(conn, candidate_id: int) -> dict[str, Any]:
    c = _get_candidate(conn, candidate_id)
    c["aliases"] = [r["alias_text"] for r in conn.execute(
        "SELECT alias_text FROM candidate_aliases WHERE candidate_id = ? ORDER BY id", (candidate_id,)
    ).fetchall()]
    c["sources"] = [r["source_id"] for r in conn.execute(
        "SELECT source_id FROM candidate_sources WHERE candidate_id = ? ORDER BY source_id", (candidate_id,)
    ).fetchall()]
    c["history"] = [dict(r) for r in conn.execute(
        "SELECT * FROM candidate_review_history WHERE candidate_id = ? ORDER BY id", (candidate_id,)
    ).fetchall()]
    return c


def list_candidates(conn, *, version_id=None, status=None, collection_run_id=None) -> list[dict[str, Any]]:
    clauses = []
    params = []
    if version_id is not None:
        clauses.append("version_id = ?")
        params.append(version_id)
    if status is not None:
        clauses.append("status = ?")
        params.append(status)
    if collection_run_id is not None:
        clauses.append("collection_run_id = ?")
        params.append(collection_run_id)
    where = (" WHERE " + " AND ".join(clauses)) if clauses else ""
    rows = conn.execute(
        "SELECT id, version_id, qid, label, normalized_label, status, created_at FROM answer_candidates%s ORDER BY id ASC" % where,
        params,
    ).fetchall()
    return [{k: r[k] for k in r.keys()} for r in rows]


def _transition(conn, candidate_id, new_status, note=None, resulting_answer_id=None):
    c = _get_candidate(conn, candidate_id)
    old = c["status"]
    if new_status not in VALID_STATUSES:
        raise ValueError("invalid status: %s" % new_status)
    if new_status not in _TRANSITIONS.get(old, set()) and new_status != old:
        raise InvalidTransitionError("cannot transition candidate %d from %s to %s" % (candidate_id, old, new_status))
    if new_status == old:
        raise InvalidTransitionError("candidate %d already %s" % (candidate_id, new_status))
    conn.execute(
        "UPDATE answer_candidates SET status = ?, review_note = ?, decided_at = ? WHERE id = ?",
        (new_status, note, _now_iso(), candidate_id),
    )
    conn.execute(
        "INSERT INTO candidate_review_history (candidate_id, from_status, to_status, note, resulting_answer_id) VALUES (?, ?, ?, ?, ?)",
        (candidate_id, old, new_status, note, resulting_answer_id),
    )
    if resulting_answer_id is not None:
        conn.execute(
            "UPDATE answer_candidates SET accepted_answer_id = ? WHERE id = ?",
            (resulting_answer_id, candidate_id),
        )
    return True


def reject_candidate(conn, candidate_id: int, note: Optional[str] = None) -> bool:
    return _transition(conn, candidate_id, "rejected", note)


def defer_candidate(conn, candidate_id: int, note: Optional[str] = None) -> bool:
    return _transition(conn, candidate_id, "deferred", note)


def revisit_candidate(conn, candidate_id: int, note: Optional[str] = None) -> bool:
    c = _get_candidate(conn, candidate_id)
    if c["status"] != "deferred":
        raise InvalidTransitionError("only deferred candidates can be revisited")
    return _transition(conn, candidate_id, "pending", note)


def accept_candidate(conn, candidate_id: int) -> int:
    c = _get_candidate(conn, candidate_id)
    if c["status"] not in ("pending", "deferred"):
        raise InvalidTransitionError("cannot accept candidate %d from %s" % (candidate_id, c["status"]))
    version_id = c["version_id"]
    vs = _version_status(conn, version_id)
    if not _editable(vs):
        raise VersionImmutableError("version %d is not editable" % version_id)
    # conflict checks against existing answers
    # QID conflict: if candidate qid matches an existing answer's entity qid? check answers normalized label/alias
    existing_answers = conn.execute(
        "SELECT id, canonical_text, normalized_text FROM answers WHERE version_id = ?", (version_id,)
    ).fetchall()
    norm = c["normalized_label"]
    for a in existing_answers:
        if a["normalized_text"] == norm:
            raise CandidateConflictError("candidate label conflicts with existing answer %d" % a["id"])
    # alias collisions
    for alias_row in conn.execute(
        "SELECT normalized_alias FROM candidate_aliases WHERE candidate_id = ?", (candidate_id,)
    ).fetchall():
        an = alias_row["normalized_alias"]
        # check against answers
        if conn.execute(
            "SELECT id FROM answers WHERE version_id = ? AND normalized_text = ?", (version_id, an)
        ).fetchone():
            raise CandidateConflictError("candidate alias collides with an answer")
        # check against existing aliases
        if conn.execute(
            "SELECT aa.id FROM answer_aliases aa JOIN answers a ON a.id=aa.answer_id "
            "WHERE a.version_id = ? AND aa.normalized_alias = ?", (version_id, an)
        ).fetchone():
            raise CandidateConflictError("candidate alias collides with existing alias")
    # gem uniqueness
    if False:
        pass
    # create answer
    aid = create_answer(conn, version_id, c["label"], description=c["description"], sort_order=None)
    # aliases
    for alias_row in conn.execute(
        "SELECT alias_text FROM candidate_aliases WHERE candidate_id = ?", (candidate_id,)
    ).fetchall():
        try:
            create_alias(conn, aid, alias_row["alias_text"])
        except Exception:
            pass
    # provenance: candidate sources
    for sid_row in conn.execute(
        "SELECT source_id, relation_type, notes FROM candidate_sources WHERE candidate_id = ?", (candidate_id,)
    ).fetchall():
        try:
            associate_answer_source(conn, aid, sid_row["source_id"], sid_row["relation_type"], sid_row["notes"])
        except Exception:
            pass
    # sitelinks into description? store if description empty
    if c["sitelinks"] is not None and not c["description"]:
        conn.execute("UPDATE answers SET description = ? WHERE id = ?", ("sitelinks: %d" % c["sitelinks"], aid))
    # update candidate
    conn.execute(
        "UPDATE answer_candidates SET status = 'accepted', accepted_answer_id = ?, decided_at = ? WHERE id = ?",
        (aid, _now_iso(), candidate_id),
    )
    conn.execute(
        "INSERT INTO candidate_review_history (candidate_id, from_status, to_status, note, resulting_answer_id) VALUES (?, 'pending', 'accepted', ?, ?)",
        (candidate_id, c["review_note"], aid),
    )
    return aid
