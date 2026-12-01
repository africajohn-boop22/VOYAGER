"""Collection and edition management for VOYAGER research (R6.9.4)."""
from __future__ import annotations

import sqlite3
from typing import Any, Optional

from questions import get_question, get_version  # noqa: E402
from quality import list_releases, withdraw_release  # noqa: E402


class CollectionError(Exception):
    """Base error for collection/edition failures."""


def create_collection(conn, name: str, family: str, description: str = None, source_question_id: int = None) -> int:
    if family not in ("fixed", "slowly_changing", "annual", "continuous"):
        raise ValueError("invalid family: %s" % family)
    name = name.strip()
    if not name:
        raise ValueError("name must not be empty")
    # idempotency by source_question_id
    if source_question_id is not None:
        row = conn.execute("SELECT id FROM collections WHERE source_question_id = ?", (source_question_id,)).fetchone()
        if row:
            return int(row["id"])
    cursor = conn.execute(
        "INSERT INTO collections (name, family, description, source_question_id) VALUES (?,?,?,?)",
        (name, family, description, source_question_id),
    )
    return int(cursor.lastrowid)


def get_collection(conn, collection_id: int) -> Optional[dict[str, Any]]:
    row = conn.execute("SELECT * FROM collections WHERE id = ?", (collection_id,)).fetchone()
    if row is None:
        return None
    return {k: row[k] for k in row.keys()}


def list_collections(conn) -> list[dict[str, Any]]:
    rows = conn.execute("SELECT * FROM collections ORDER BY id ASC").fetchall()
    return [{k: r[k] for k in r.keys()} for r in rows]


def create_edition(conn, collection_id: int, edition_key: str, edition_type: str,
                   reference_date=None, period_start=None, period_end=None,
                   predecessor_edition_id=None) -> int:
    if edition_type not in ("annual_event", "cumulative_snapshot", "dated_snapshot", "current"):
        raise ValueError("invalid edition_type: %s" % edition_type)
    # predecessor validation
    if predecessor_edition_id is not None:
        pred = conn.execute("SELECT collection_id FROM editions WHERE id = ?", (predecessor_edition_id,)).fetchone()
        if pred is None:
            raise ValueError("predecessor edition %d not found" % predecessor_edition_id)
        if int(pred["collection_id"]) != collection_id:
            raise ValueError("predecessor must be in same collection")
        if cycle_check_editions(conn, -1, predecessor_edition_id):
            raise ValueError("edition predecessor cycle or excessive depth detected")
    cursor = conn.execute(
        "INSERT INTO editions (collection_id, edition_key, edition_type, reference_date, period_start, period_end, predecessor_edition_id) VALUES (?,?,?,?,?,?,?)",
        (collection_id, edition_key, edition_type, reference_date, period_start, period_end, predecessor_edition_id),
    )
    new_id = int(cursor.lastrowid)
    return new_id


def get_edition(conn, edition_id: int) -> Optional[dict[str, Any]]:
    row = conn.execute("SELECT * FROM editions WHERE id = ?", (edition_id,)).fetchone()
    if row is None:
        return None
    return {k: row[k] for k in row.keys()}


def list_editions(conn, collection_id: int) -> list[dict[str, Any]]:
    rows = conn.execute("SELECT * FROM editions WHERE collection_id = ? ORDER BY id ASC", (collection_id,)).fetchall()
    return [{k: r[k] for k in r.keys()} for r in rows]


def update_edition_predecessor(conn, edition_id: int, predecessor_edition_id: Optional[int]) -> bool:
    edition = conn.execute(
        "SELECT id, collection_id FROM editions WHERE id = ?", (edition_id,)
    ).fetchone()
    if edition is None:
        raise ValueError("edition %d not found" % edition_id)
    if predecessor_edition_id is not None:
        if predecessor_edition_id == edition_id:
            raise ValueError("self-reference not allowed")
        predecessor = conn.execute(
            "SELECT id, collection_id FROM editions WHERE id = ?", (predecessor_edition_id,)
        ).fetchone()
        if predecessor is None:
            raise ValueError("predecessor edition %d not found" % predecessor_edition_id)
        if predecessor["collection_id"] != edition["collection_id"]:
            raise ValueError("predecessor must be in same collection")
        if cycle_check_editions(conn, edition_id, predecessor_edition_id):
            raise ValueError("edition predecessor cycle detected")
    conn.execute(
        "UPDATE editions SET predecessor_edition_id = ? WHERE id = ?",
        (predecessor_edition_id, edition_id),
    )
    return True


def validate_collection_consistency(conn, version_id: int) -> bool:
    row = conn.execute(
        "SELECT v.question_id, v.edition_id, v.collection_id, q.id AS qid, "
        "q.collection_id AS qcoll, e.collection_id AS ecoll "
        "FROM answer_set_versions v "
        "LEFT JOIN questions q ON q.id = v.question_id "
        "LEFT JOIN editions e ON e.id = v.edition_id "
        "WHERE v.id = ?", (version_id,)).fetchone()
    if row is None:
        return False
    if row["qid"] is None:
        return False

    version_collection = row["collection_id"]
    version_edition = row["edition_id"]
    question_collection = row["qcoll"]
    edition_collection = row["ecoll"]

    # A legacy question (no collection) may only have legacy versions (both
    # identities NULL).  An assigned version without an assigned question is
    # never valid.
    if question_collection is None:
        return version_collection is None and version_edition is None

    # The question is assigned: the version must inherit both identities.
    if version_collection is None or version_edition is None:
        return False
    if int(version_collection) != int(question_collection):
        return False
    if edition_collection is None:
        return False
    return int(version_collection) == int(edition_collection)


def backfill_collections(conn, mapping: dict[int, dict]) -> dict[str, Any]:
    """Backfill approved stable question-ID collections and editions transactionally."""
    for qid in mapping:
        if get_question(conn, qid) is None:
            raise ValueError("question %d does not exist" % qid)

    conn.execute("SAVEPOINT backfill_collections")
    assigned = 0
    skipped = []
    try:
        for qid, m in mapping.items():
            q = get_question(conn, qid)
            already_assigned = q.get("collection_id") is not None
            family_approved = m.get("family_approved") is True
            edition_approved = m.get("edition_approved") is True
            edition_scope = m.get("edition_scope")

            if m.get("family") not in ("fixed", "slowly_changing", "annual", "continuous"):
                skipped.append({"question_id": qid, "reason": "unapproved family classification"})
                continue
            if not family_approved:
                skipped.append({"question_id": qid, "reason": "unapproved family classification"})
                continue
            if not edition_approved:
                skipped.append({"question_id": qid, "reason": "unapproved edition scope"})
                continue
            if edition_scope is None:
                skipped.append({"question_id": qid, "reason": "approved family with unresolved edition scope"})
                continue

            if q.get("collection_id") is not None:
                collection = conn.execute(
                    "SELECT id, source_question_id FROM collections WHERE id = ?",
                    (q["collection_id"],),
                ).fetchone()
                if collection is None or collection["source_question_id"] != qid:
                    raise ValueError("conflicting collection assignment for question %d" % qid)
                cid = int(collection["id"])
            else:
                cid = create_collection(
                    conn,
                    name="Collection for Q%d" % qid,
                    family=m["family"],
                    source_question_id=qid,
                )

            if isinstance(edition_scope, dict):
                edition_key = edition_scope.get("edition_key")
                edition_type = edition_scope.get("edition_type")
                reference_date = edition_scope.get("reference_date")
                period_start = edition_scope.get("period_start")
                period_end = edition_scope.get("period_end")
            else:
                edition_key = str(edition_scope)
                edition_type = m.get("edition_type")
                reference_date = None
                period_start = None
                period_end = None

            if edition_key is None or edition_type not in (
                "annual_event", "cumulative_snapshot", "dated_snapshot", "current"
            ):
                skipped.append({"question_id": qid, "reason": "approved family with unresolved edition scope"})
                continue

            existing_ed = conn.execute(
                "SELECT id, edition_type FROM editions WHERE collection_id = ? AND edition_key = ?",
                (cid, edition_key),
            ).fetchone()
            if existing_ed:
                eid = int(existing_ed["id"])
                if existing_ed["edition_type"] != edition_type:
                    raise ValueError("conflicting edition assignment for question %d" % qid)
            else:
                eid = create_edition(
                    conn, cid, edition_key, edition_type,
                    reference_date=reference_date,
                    period_start=period_start,
                    period_end=period_end,
                )

            if q.get("collection_id") is None:
                conn.execute("UPDATE questions SET collection_id = ? WHERE id = ?", (cid, qid))

            changed_version = False
            for v in conn.execute(
                "SELECT id, edition_id, collection_id FROM answer_set_versions WHERE question_id = ?",
                (qid,),
            ).fetchall():
                if v["collection_id"] is not None or v["edition_id"] is not None:
                    if v["collection_id"] != cid or v["edition_id"] != eid:
                        raise ValueError("conflicting version assignment for version %d" % v["id"])
                    if not validate_collection_consistency(conn, v["id"]):
                        raise ValueError("conflicting version assignment for version %d" % v["id"])
                else:
                    changed_version = True
                    conn.execute(
                        "UPDATE answer_set_versions SET edition_id = ?, collection_id = ? WHERE id = ?",
                        (eid, cid, v["id"]),
                    )
            if already_assigned and not changed_version:
                skipped.append({"question_id": qid, "reason": "already assigned"})
            else:
                assigned += 1

        for qid in mapping:
            for v in conn.execute("SELECT id FROM answer_set_versions WHERE question_id = ?", (qid,)).fetchall():
                if not validate_collection_consistency(conn, v["id"]):
                    raise ValueError("consistency check failed for version %d" % v["id"])

        conn.execute("RELEASE backfill_collections")
    except Exception:
        conn.execute("ROLLBACK TO backfill_collections")
        conn.execute("RELEASE backfill_collections")
        raise
    return {"assigned": assigned, "skipped": len(skipped), "skipped_mappings": skipped, "conflicts": 0}

def release_with_lineage(conn, version_id, release_tag, output_dir, *, release_type, parent_release_id=None, restored_from=None, rationale=None):
    if release_type not in ("successor", "correction", "new_edition", "restoration"):
        raise ValueError("invalid release_type: %s" % release_type)

    effective_version_id = version_id
    if release_type == "restoration":
        if restored_from is None:
            raise ValueError("restoration requires restored_from")
        withdrawn = conn.execute(
            "SELECT id, version_id, withdrawn_at FROM answer_set_releases WHERE id = ?",
            (restored_from,),
        ).fetchone()
        if withdrawn is None:
            raise ValueError("restored_from release %d not found" % restored_from)
        if withdrawn["withdrawn_at"] is None:
            raise ValueError("restored_from must point to a withdrawn release")
        repeated = conn.execute(
            "SELECT id FROM answer_set_releases WHERE release_type = 'restoration' AND restored_from = ?",
            (restored_from,),
        ).fetchone()
        if repeated is not None:
            raise ValueError("release %d has already been restored" % restored_from)
        effective_version_id = withdrawn["version_id"]
        parent_release_id = restored_from

    if release_type != "restoration" and restored_from is not None:
        raise ValueError("restored_from only for restoration type")

    target = conn.execute(
        "SELECT id, question_id, collection_id, edition_id FROM answer_set_versions WHERE id = ?",
        (effective_version_id,),
    ).fetchone()
    if target is None:
        raise ValueError("version %d not found" % effective_version_id)

    if release_type != "restoration" and release_type in ("correction", "new_edition") and parent_release_id is None:
        raise ValueError("%s release requires a parent release" % release_type)

    if parent_release_id is not None:
        parent = conn.execute(
            "SELECT r.id, r.version_id, r.withdrawn_at, r.release_type "
            "FROM answer_set_releases r WHERE r.id = ?",
            (parent_release_id,),
        ).fetchone()
        if parent is None:
            raise ValueError("parent release %d not found" % parent_release_id)
        if release_type != "restoration" and parent["withdrawn_at"] is not None:
            raise ValueError("withdrawn parent release %d cannot be used" % parent_release_id)

        parent_version = conn.execute(
            "SELECT id, collection_id, edition_id FROM answer_set_versions WHERE id = ?",
            (parent["version_id"],),
        ).fetchone()
        if parent_version is None:
            raise ValueError("parent release version not found")
        if target["collection_id"] is not None and parent_version["collection_id"] is not None:
            if target["collection_id"] != parent_version["collection_id"]:
                raise ValueError("cross-collection lineage not allowed")

        if release_type == "correction":
            if target["edition_id"] is None or parent_version["edition_id"] is None:
                raise ValueError("correction requires assigned editions")
            if target["edition_id"] != parent_version["edition_id"]:
                raise ValueError("correction parent must belong to the same edition")
        elif release_type == "successor":
            if target["edition_id"] is not None and parent_version["edition_id"] is not None:
                if target["edition_id"] != parent_version["edition_id"]:
                    raise ValueError("successor parent must belong to the same edition")
        elif release_type == "new_edition":
            if target["edition_id"] is None or parent_version["edition_id"] is None:
                raise ValueError("new-edition release requires assigned editions")
            if target["edition_id"] == parent_version["edition_id"]:
                raise ValueError("new-edition parent must belong to a prior edition")
            target_edition = conn.execute(
                "SELECT predecessor_edition_id FROM editions WHERE id = ?", (target["edition_id"],)
            ).fetchone()
            if target_edition is None or target_edition["predecessor_edition_id"] != parent_version["edition_id"]:
                raise ValueError("new-edition parent is not the appropriate prior edition")

        # Reject parent-chain cycles and excessive depth.
        seen = set()
        current_id = parent_release_id
        depth = 0
        while current_id is not None:
            if current_id in seen:
                raise ValueError("release parent-chain cycle detected")
            seen.add(current_id)
            depth += 1
            if depth > 100:
                raise ValueError("release parent-chain exceeds maximum depth")
            row = conn.execute(
                "SELECT parent_release_id FROM answer_set_releases WHERE id = ?", (current_id,)
            ).fetchone()
            if row is None:
                break
            current_id = row["parent_release_id"]

    from quality import _release_version_unchecked
    res = _release_version_unchecked(
        conn,
        effective_version_id,
        release_tag,
        output_dir,
        release_type=release_type,
        parent_release_id=parent_release_id,
        restored_from=restored_from,
    )
    if not res.get("ok"):
        return res
    return {**res, "release_id": res["release_id"], "release_type": release_type}

def cycle_check_editions(conn, edition_id: int, predecessor_id: int) -> bool:
    """Return True if adding predecessor would create a cycle."""
    current = predecessor_id
    depth = 0
    seen = set()
    while current is not None:
        if current == edition_id:
            return True
        if current in seen:
            return True
        seen.add(current)
        row = conn.execute("SELECT predecessor_edition_id FROM editions WHERE id = ?", (current,)).fetchone()
        if row is None:
            break
        current = row["predecessor_edition_id"]
        depth += 1
        if depth > 100:
            return True  # excessive depth
    return False
