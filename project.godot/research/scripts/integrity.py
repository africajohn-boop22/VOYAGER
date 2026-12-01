"""Data integrity and duplicate detection for VOYAGER research (R3.5).

Duplicate detection never merges automatically. Merging requires explicit caller
intent and is atomic.
"""
from __future__ import annotations

import sqlite3
from typing import Any, Optional

from entities import EntityNotFoundError, get_entity  # noqa: E402
from knowledge import (  # noqa: E402
    DuplicateAssignmentError,
    get_categories_for_entity,
    get_entities_for_category,
)
from sources import (  # noqa: E402
    DuplicateSourceAssociationError,
    get_entities_for_source,
    get_sources_for_entity,
)


class IntegrityError(Exception):
    """Base error for integrity/merge failures."""


class MergeConflictError(IntegrityError):
    """Raised when a merge cannot be reconciled safely."""


class MergeError(IntegrityError):
    """Raised when a merge fails for a non-conflict reason."""


def _norm(value: Optional[str]) -> str:
    return (value or "").strip().casefold()


def _entity(conn, eid):
    e = get_entity(conn, eid)
    if e is None:
        raise EntityNotFoundError("entity %d does not exist" % eid)
    return e


def _identifiers(conn, eid):
    return conn.execute(
        "SELECT id, source, identifier FROM entity_identifiers WHERE entity_id = ? ORDER BY id",
        (eid,),
    ).fetchall()


def _aliases(conn, eid):
    return conn.execute(
        "SELECT id, alias FROM entity_aliases WHERE entity_id = ? ORDER BY id",
        (eid,),
    ).fetchall()


def _categories(conn, eid):
    return conn.execute(
        "SELECT category_id FROM entity_categories WHERE entity_id = ? ORDER BY category_id",
        (eid,),
    ).fetchall()


def _sources(conn, eid):
    return conn.execute(
        "SELECT source_id FROM entity_sources WHERE entity_id = ? ORDER BY source_id",
        (eid,),
    ).fetchall()


def _relationships(conn, eid):
    return conn.execute(
        "SELECT id, from_entity_id, to_entity_id, relationship_type FROM entity_relationships "
        "WHERE from_entity_id = ? OR to_entity_id = ? ORDER BY id",
        (eid, eid),
    ).fetchall()


def find_duplicate_candidates(conn, entity_id: int) -> list[dict[str, Any]]:
    """Return possible duplicate entities with evidence. Does not modify data."""
    entity = _entity(conn, entity_id)
    candidates: dict[int, list[dict[str, Any]]] = {}

    def add(cid, evidence):
        if cid == entity_id:
            return
        candidates.setdefault(cid, []).append(evidence)

    # canonical name
    norm_name = _norm(entity["canonical_name"])
    if norm_name:
        rows = conn.execute(
            "SELECT id, canonical_name FROM entities WHERE id != ?", (entity_id,)
        ).fetchall()
        for r in rows:
            if _norm(r["canonical_name"]) == norm_name:
                add(r["id"], {"kind": "canonical_name", "value": r["canonical_name"]})

    # aliases
    for a in _aliases(conn, entity_id):
        na = _norm(a["alias"])
        if not na:
            continue
        rows = conn.execute(
            "SELECT ea.entity_id, ea.alias FROM entity_aliases ea "
            "WHERE ea.entity_id != ? AND lower(trim(ea.alias)) = ?",
            (entity_id, na),
        ).fetchall()
        for r in rows:
            add(r["entity_id"], {"kind": "alias", "value": r["alias"]})

    # identifiers
    for ident in _identifiers(conn, entity_id):
        rows = conn.execute(
            "SELECT entity_id, source, identifier FROM entity_identifiers "
            "WHERE entity_id != ? AND source = ? AND identifier = ?",
            (entity_id, ident["source"], ident["identifier"]),
        ).fetchall()
        for r in rows:
            add(
                r["entity_id"],
                {
                    "kind": "identifier",
                    "source": r["source"],
                    "value": r["identifier"],
                },
            )

    result = []
    for cid in sorted(candidates):
        # dedupe evidence
        seen = set()
        evs = []
        for e in candidates[cid]:
            key = tuple(sorted(e.items()))
            if key in seen:
                continue
            seen.add(key)
            evs.append(e)
        result.append({"entity_id": cid, "evidence": evs})
    return result


def inspect_conflicts(conn, entity_a: int, entity_b: int) -> dict[str, Any]:
    """Inspect two entities for conflicts. Does not modify data."""
    a = _entity(conn, entity_a)
    b = _entity(conn, entity_b)

    result: dict[str, Any] = {
        "entity_a": entity_a,
        "entity_b": entity_b,
        "canonical_name": {},
        "identifiers": {"matching": [], "conflicting": [], "only_a": [], "only_b": []},
        "aliases": {"matching": [], "only_a": [], "only_b": []},
        "categories": {"matching": [], "only_a": [], "only_b": []},
        "sources": {"matching": [], "only_a": [], "only_b": []},
        "relationships": {"a": [], "b": []},
    }

    # canonical name
    if _norm(a["canonical_name"]) == _norm(b["canonical_name"]):
        result["canonical_name"] = {"status": "match", "value": a["canonical_name"]}
    else:
        result["canonical_name"] = {
            "status": "conflict",
            "a": a["canonical_name"],
            "b": b["canonical_name"],
        }

    # identifiers
    ids_a = {(r["source"], r["identifier"]) for r in _identifiers(conn, entity_a)}
    ids_b = {(r["source"], r["identifier"]) for r in _identifiers(conn, entity_b)}
    # matching: same (source, identifier)
    result["identifiers"]["matching"] = sorted(ids_a & ids_b)
    # conflicting: same source, different identifier
    sources_a = {r["source"]: r["identifier"] for r in _identifiers(conn, entity_a)}
    sources_b = {r["source"]: r["identifier"] for r in _identifiers(conn, entity_b)}
    for src in set(sources_a) & set(sources_b):
        if sources_a[src] != sources_b[src]:
            result["identifiers"]["conflicting"].append(
                {"source": src, "a": sources_a[src], "b": sources_b[src]}
            )
    result["identifiers"]["only_a"] = sorted(ids_a - ids_b)
    result["identifiers"]["only_b"] = sorted(ids_b - ids_a)

    # aliases
    aliases_a = {r["alias"] for r in _aliases(conn, entity_a)}
    aliases_b = {r["alias"] for r in _aliases(conn, entity_b)}
    result["aliases"]["matching"] = sorted(aliases_a & aliases_b)
    result["aliases"]["only_a"] = sorted(aliases_a - aliases_b)
    result["aliases"]["only_b"] = sorted(aliases_b - aliases_a)

    # categories
    cats_a = {r["category_id"] for r in _categories(conn, entity_a)}
    cats_b = {r["category_id"] for r in _categories(conn, entity_b)}
    result["categories"]["matching"] = sorted(cats_a & cats_b)
    result["categories"]["only_a"] = sorted(cats_a - cats_b)
    result["categories"]["only_b"] = sorted(cats_b - cats_a)

    # sources
    srcs_a = {r["source_id"] for r in _sources(conn, entity_a)}
    srcs_b = {r["source_id"] for r in _sources(conn, entity_b)}
    result["sources"]["matching"] = sorted(srcs_a & srcs_b)
    result["sources"]["only_a"] = sorted(srcs_a - srcs_b)
    result["sources"]["only_b"] = sorted(srcs_b - srcs_a)

    # relationships
    result["relationships"]["a"] = [
        {
            "id": r["id"],
            "from": r["from_entity_id"],
            "to": r["to_entity_id"],
            "type": r["relationship_type"],
        }
        for r in _relationships(conn, entity_a)
    ]
    result["relationships"]["b"] = [
        {
            "id": r["id"],
            "from": r["from_entity_id"],
            "to": r["to_entity_id"],
            "type": r["relationship_type"],
        }
        for r in _relationships(conn, entity_b)
    ]

    return result


def merge_entities(
    conn: sqlite3.Connection,
    survivor_id: int,
    source_id: int,
    *,
    confirm: bool = False,
) -> dict[str, Any]:
    """Explicitly merge source entity into survivor. Requires confirm=True."""
    if not confirm:
        raise MergeError("merge requires explicit confirm=True")
    if survivor_id == source_id:
        raise MergeError("survivor and source must be different")
    survivor = _entity(conn, survivor_id)
    source = _entity(conn, source_id)

    conflicts = inspect_conflicts(conn, survivor_id, source_id)
    # Reject conflicting canonical names
    if conflicts["canonical_name"].get("status") == "conflict":
        raise MergeConflictError(
            "conflicting canonical names: %r vs %r"
            % (survivor["canonical_name"], source["canonical_name"])
        )
    # Reject conflicting identifiers
    if conflicts["identifiers"]["conflicting"]:
        raise MergeConflictError(
            "conflicting identifiers: %s" % conflicts["identifiers"]["conflicting"]
        )

    transferred = {
        "identifiers": 0,
        "aliases": 0,
        "categories": 0,
        "sources": 0,
        "relationships": 0,
    }

    try:
        # identifiers: update entity_id in place
        for r in _identifiers(conn, source_id):
            try:
                conn.execute(
                    "UPDATE entity_identifiers SET entity_id = ? WHERE id = ?",
                    (survivor_id, r["id"]),
                )
                transferred["identifiers"] += 1
            except sqlite3.IntegrityError:
                conn.execute(
                    "DELETE FROM entity_identifiers WHERE id = ?", (r["id"],)
                )

        # aliases
        for r in _aliases(conn, source_id):
            try:
                conn.execute(
                    "UPDATE entity_aliases SET entity_id = ? WHERE id = ?",
                    (survivor_id, r["id"]),
                )
                transferred["aliases"] += 1
            except sqlite3.IntegrityError:
                conn.execute("DELETE FROM entity_aliases WHERE id = ?", (r["id"],))

        # categories
        for r in _categories(conn, source_id):
            cid = r["category_id"]
            try:
                conn.execute(
                    "UPDATE entity_categories SET entity_id = ? WHERE entity_id = ? AND category_id = ?",
                    (survivor_id, source_id, cid),
                )
                transferred["categories"] += 1
            except sqlite3.IntegrityError:
                conn.execute(
                    "DELETE FROM entity_categories WHERE entity_id = ? AND category_id = ?",
                    (source_id, cid),
                )

        # sources
        for r in _sources(conn, source_id):
            sid = r["source_id"]
            try:
                conn.execute(
                    "UPDATE entity_sources SET entity_id = ? WHERE entity_id = ? AND source_id = ?",
                    (survivor_id, source_id, sid),
                )
                transferred["sources"] += 1
            except sqlite3.IntegrityError:
                conn.execute(
                    "DELETE FROM entity_sources WHERE entity_id = ? AND source_id = ?",
                    (source_id, sid),
                )

        # relationships: update endpoints, skip exact duplicates
        rels = conn.execute(
            "SELECT id, from_entity_id, to_entity_id, relationship_type "
            "FROM entity_relationships WHERE from_entity_id = ? OR to_entity_id = ?",
            (source_id, source_id),
        ).fetchall()
        for r in rels:
            frm = survivor_id if r["from_entity_id"] == source_id else r["from_entity_id"]
            to = survivor_id if r["to_entity_id"] == source_id else r["to_entity_id"]
            rtype = r["relationship_type"]
            dup = conn.execute(
                "SELECT 1 FROM entity_relationships "
                "WHERE from_entity_id = ? AND to_entity_id = ? AND relationship_type = ?",
                (frm, to, rtype),
            ).fetchone()
            if dup:
                conn.execute("DELETE FROM entity_relationships WHERE id = ?", (r["id"],))
                continue
            conn.execute(
                "UPDATE entity_relationships SET from_entity_id = ?, to_entity_id = ? WHERE id = ?",
                (frm, to, r["id"]),
            )
            transferred["relationships"] += 1

        # delete source entity (cascade cleans remaining)
        conn.execute("DELETE FROM entities WHERE id = ?", (source_id,))

        conn.commit()
    except BaseException:
        conn.rollback()
        raise

    return {
        "survivor_id": survivor_id,
        "merged_source_id": source_id,
        "transferred": transferred,
    }
