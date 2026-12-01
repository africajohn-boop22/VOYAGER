"""Sources and provenance for the VOYAGER canonical research database (R3.4).

Operates on a caller-supplied connection from ``research_db``; transaction and
connection lifetime remain the caller's responsibility.
"""
from __future__ import annotations

import sqlite3
from typing import Any, Optional

_UNSET = object()

from entities import EntityNotFoundError  # noqa: E402


class SourceError(Exception):
    """Base error for source/provenance failures."""


class DuplicateSourceError(SourceError):
    """Raised when a source name conflicts with an existing one."""


class DuplicateSourceAssociationError(SourceError):
    """Raised when an entity-source association already exists."""


def _clean_text(value: Optional[str]) -> Optional[str]:
    if value is None:
        return None
    cleaned = value.strip()
    return cleaned if cleaned != "" else None


def _require_name(value: Any, label: str = "name") -> str:
    if not isinstance(value, str):
        raise ValueError("%s must be a string" % label)
    cleaned = value.strip()
    if cleaned == "":
        raise ValueError("%s must not be empty" % label)
    return cleaned


def _row_to_dict(row: sqlite3.Row) -> dict[str, Any]:
    return {key: row[key] for key in row.keys()}


def _entity_exists(conn, entity_id):
    return conn.execute(
        "SELECT 1 FROM entities WHERE id = ?", (entity_id,)
    ).fetchone() is not None


def _source_exists(conn, source_id):
    return conn.execute(
        "SELECT 1 FROM sources WHERE id = ?", (source_id,)
    ).fetchone() is not None


# ---------------------------------------------------------------------------
# Sources
# ---------------------------------------------------------------------------


def create_source(
    conn: sqlite3.Connection,
    name: str,
    kind: Optional[str] = None,
    uri: Optional[str] = None,
) -> int:
    cleaned = _require_name(name, "source name")
    try:
        cursor = conn.execute(
            "INSERT INTO sources (name, kind, uri) VALUES (?, ?, ?)",
            (cleaned, _clean_text(kind), _clean_text(uri)),
        )
    except sqlite3.IntegrityError as exc:
        raise DuplicateSourceError("source %r already exists" % cleaned) from exc
    return int(cursor.lastrowid)


def get_source(conn: sqlite3.Connection, source_id: int) -> Optional[dict[str, Any]]:
    row = conn.execute(
        "SELECT id, name, kind, uri FROM sources WHERE id = ?", (source_id,)
    ).fetchone()
    if row is None:
        return None
    return _row_to_dict(row)


def list_sources(
    conn: sqlite3.Connection, *, limit: Optional[int] = None, offset: int = 0
) -> list[dict[str, Any]]:
    if limit is None:
        rows = conn.execute(
            "SELECT id, name, kind, uri FROM sources ORDER BY id ASC LIMIT -1 OFFSET ?",
            (offset,),
        ).fetchall()
    else:
        if limit < 0:
            raise ValueError("limit must be non-negative")
        rows = conn.execute(
            "SELECT id, name, kind, uri FROM sources ORDER BY id ASC LIMIT ? OFFSET ?",
            (limit, offset),
        ).fetchall()
    return [_row_to_dict(r) for r in rows]


def update_source(
    conn: sqlite3.Connection,
    source_id: int,
    *,
    name: Any = _UNSET,
    kind: Any = _UNSET,
    uri: Any = _UNSET,
) -> bool:
    existing = get_source(conn, source_id)
    if existing is None:
        return False
    if name is _UNSET and kind is _UNSET and uri is _UNSET:
        return True
    fields: list[str] = []
    params: list[Any] = []
    if name is not _UNSET:
        fields.append("name = ?")
        params.append(_require_name(name, "source name"))
    if kind is not _UNSET:
        fields.append("kind = ?")
        params.append(_clean_text(kind))
    if uri is not _UNSET:
        fields.append("uri = ?")
        params.append(_clean_text(uri))
    params.append(source_id)
    try:
        conn.execute(
            "UPDATE sources SET %s WHERE id = ?" % ", ".join(fields), params
        )
    except sqlite3.IntegrityError as exc:
        raise DuplicateSourceError("source name already exists") from exc
    return True


def delete_source(conn: sqlite3.Connection, source_id: int) -> bool:
    cursor = conn.execute("DELETE FROM sources WHERE id = ?", (source_id,))
    return cursor.rowcount > 0


# ---------------------------------------------------------------------------
# Entity-source associations
# ---------------------------------------------------------------------------


def associate_source(conn, entity_id: int, source_id: int) -> None:
    if not _entity_exists(conn, entity_id):
        raise EntityNotFoundError("entity %d does not exist" % entity_id)
    if not _source_exists(conn, source_id):
        raise EntityNotFoundError("source %d does not exist" % source_id)
    try:
        conn.execute(
            "INSERT INTO entity_sources (entity_id, source_id) VALUES (?, ?)",
            (entity_id, source_id),
        )
    except sqlite3.IntegrityError as exc:
        raise DuplicateSourceAssociationError(
            "entity %d already associated with source %d" % (entity_id, source_id)
        ) from exc


def remove_source_association(conn, entity_id: int, source_id: int) -> bool:
    cursor = conn.execute(
        "DELETE FROM entity_sources WHERE entity_id = ? AND source_id = ?",
        (entity_id, source_id),
    )
    return cursor.rowcount > 0


def get_sources_for_entity(
    conn: sqlite3.Connection, entity_id: int
) -> list[dict[str, Any]]:
    rows = conn.execute(
        "SELECT s.id, s.name, s.kind, s.uri FROM sources s "
        "JOIN entity_sources es ON es.source_id = s.id "
        "WHERE es.entity_id = ? ORDER BY s.id ASC",
        (entity_id,),
    ).fetchall()
    return [_row_to_dict(r) for r in rows]


def get_entities_for_source(
    conn: sqlite3.Connection, source_id: int
) -> list[dict[str, Any]]:
    rows = conn.execute(
        "SELECT e.id, e.canonical_name, e.description, e.created_at, e.updated_at "
        "FROM entities e JOIN entity_sources es ON es.entity_id = e.id "
        "WHERE es.source_id = ? ORDER BY e.id ASC",
        (source_id,),
    ).fetchall()
    return [_row_to_dict(r) for r in rows]


def get_entity_with_sources(conn, entity_id: int) -> Optional[dict[str, Any]]:
    entity = None
    # import locally to avoid circular
    from entities import get_entity as _get_entity

    entity = _get_entity(conn, entity_id)
    if entity is None:
        return None
    return {"entity": entity, "sources": get_sources_for_entity(conn, entity_id)}
