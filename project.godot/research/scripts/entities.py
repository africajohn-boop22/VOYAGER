"""Entity management for the VOYAGER canonical research database (R3.2).

Provides CRUD for canonical entities plus external identifiers and aliases.
Operates on a caller-supplied connection from ``research_db``; transaction and
connection lifetime remain the caller's responsibility.
"""
from __future__ import annotations

import sqlite3
from datetime import datetime, timezone
from typing import Any, Optional

_UNSET = object()


class EntityError(Exception):
    """Base error for entity-management failures."""


class EntityNotFoundError(EntityError):
    """Raised when an entity (or related record) does not exist."""


class DuplicateIdentifierError(EntityError):
    """Raised when an external identifier conflicts with an existing one."""


class DuplicateAliasError(EntityError):
    """Raised when an alias is duplicated for the same entity."""


def _clean_text(value: Optional[str]) -> Optional[str]:
    if value is None:
        return None
    cleaned = value.strip()
    return cleaned if cleaned != "" else None


def _require_name(value: Any) -> str:
    if not isinstance(value, str):
        raise ValueError("canonical_name must be a string")
    cleaned = value.strip()
    if cleaned == "":
        raise ValueError("canonical_name must not be empty")
    return cleaned


def _row_to_dict(row: sqlite3.Row) -> dict[str, Any]:
    return {key: row[key] for key in row.keys()}


def create_entity(
    conn: sqlite3.Connection,
    canonical_name: str,
    description: Optional[str] = None,
) -> int:
    """Create an entity and return its new internal ID."""
    name = _require_name(canonical_name)
    desc = _clean_text(description)
    cursor = conn.execute(
        "INSERT INTO entities (canonical_name, description) VALUES (?, ?)",
        (name, desc),
    )
    return int(cursor.lastrowid)


def get_entity(conn: sqlite3.Connection, entity_id: int) -> Optional[dict[str, Any]]:
    """Return the entity dict for *entity_id*, or None if it does not exist."""
    row = conn.execute(
        "SELECT id, canonical_name, description, created_at, updated_at "
        "FROM entities WHERE id = ?",
        (entity_id,),
    ).fetchone()
    if row is None:
        return None
    return _row_to_dict(row)


def list_entities(
    conn: sqlite3.Connection,
    *,
    limit: Optional[int] = None,
    offset: int = 0,
) -> list[dict[str, Any]]:
    """Return entities in ascending ID order."""
    if limit is None:
        rows = conn.execute(
            "SELECT id, canonical_name, description, created_at, updated_at "
            "FROM entities ORDER BY id ASC LIMIT -1 OFFSET ?",
            (offset,),
        ).fetchall()
    else:
        if limit < 0:
            raise ValueError("limit must be non-negative")
        rows = conn.execute(
            "SELECT id, canonical_name, description, created_at, updated_at "
            "FROM entities ORDER BY id ASC LIMIT ? OFFSET ?",
            (limit, offset),
        ).fetchall()
    return [_row_to_dict(r) for r in rows]


def update_entity(
    conn: sqlite3.Connection,
    entity_id: int,
    *,
    canonical_name: Any = _UNSET,
    description: Any = _UNSET,
) -> bool:
    """Update an entity. Returns True if a row was updated, False if not found.

    Omitted fields are left unchanged. ``description=None`` clears it.
    """
    existing = get_entity(conn, entity_id)
    if existing is None:
        return False
    if canonical_name is _UNSET and description is _UNSET:
        return True
    fields: list[str] = []
    params: list[Any] = []
    if canonical_name is not _UNSET:
        fields.append("canonical_name = ?")
        params.append(_require_name(canonical_name))
    if description is not _UNSET:
        fields.append("description = ?")
        params.append(_clean_text(description))
    # Always bump updated_at with sub-second precision.
    fields.append("updated_at = strftime('%Y-%m-%dT%H:%M:%fZ', 'now')")
    params.append(entity_id)
    conn.execute(
        "UPDATE entities SET %s WHERE id = ?" % ", ".join(fields),
        params,
    )
    return True


def delete_entity(conn: sqlite3.Connection, entity_id: int) -> bool:
    """Delete an entity. Returns True if deleted, False if not found."""
    cursor = conn.execute("DELETE FROM entities WHERE id = ?", (entity_id,))
    return cursor.rowcount > 0


# ---------------------------------------------------------------------------
# External identifiers
# ---------------------------------------------------------------------------


def add_identifier(
    conn: sqlite3.Connection,
    entity_id: int,
    source: str,
    identifier: str,
) -> int:
    """Add an external identifier to an entity and return its row ID."""
    if get_entity(conn, entity_id) is None:
        raise EntityNotFoundError("entity %d does not exist" % entity_id)
    src = _clean_text(source)
    ident = _clean_text(identifier)
    if src is None:
        raise ValueError("source must not be empty")
    if ident is None:
        raise ValueError("identifier must not be empty")
    try:
        cursor = conn.execute(
            "INSERT INTO entity_identifiers (entity_id, source, identifier) "
            "VALUES (?, ?, ?)",
            (entity_id, src, ident),
        )
    except sqlite3.IntegrityError as exc:
        # Distinguish duplicate (source, identifier) from FK violations.
        msg = str(exc).lower()
        if "unique" in msg:
            raise DuplicateIdentifierError(
                "identifier (%s, %s) already exists" % (src, ident)
            ) from exc
        raise EntityNotFoundError("entity %d does not exist" % entity_id) from exc
    return int(cursor.lastrowid)


def get_identifiers(
    conn: sqlite3.Connection, entity_id: int
) -> list[dict[str, Any]]:
    """Return identifiers for an entity in ascending ID order."""
    rows = conn.execute(
        "SELECT id, entity_id, source, identifier FROM entity_identifiers "
        "WHERE entity_id = ? ORDER BY id ASC",
        (entity_id,),
    ).fetchall()
    return [_row_to_dict(r) for r in rows]


def find_entity_by_identifier(
    conn: sqlite3.Connection, source: str, identifier: str
) -> Optional[int]:
    """Return the entity ID for (source, identifier), or None."""
    src = _clean_text(source)
    ident = _clean_text(identifier)
    if src is None or ident is None:
        raise ValueError("source and identifier must not be empty")
    row = conn.execute(
        "SELECT entity_id FROM entity_identifiers WHERE source = ? AND identifier = ?",
        (src, ident),
    ).fetchone()
    return int(row["entity_id"]) if row is not None else None


def remove_identifier(conn: sqlite3.Connection, identifier_id: int) -> bool:
    """Remove an identifier by its row ID."""
    cursor = conn.execute(
        "DELETE FROM entity_identifiers WHERE id = ?", (identifier_id,)
    )
    return cursor.rowcount > 0


# ---------------------------------------------------------------------------
# Aliases
# ---------------------------------------------------------------------------


def add_alias(conn: sqlite3.Connection, entity_id: int, alias: str) -> int:
    """Add an alias to an entity and return its row ID."""
    if get_entity(conn, entity_id) is None:
        raise EntityNotFoundError("entity %d does not exist" % entity_id)
    cleaned = _clean_text(alias)
    if cleaned is None:
        raise ValueError("alias must not be empty")
    try:
        cursor = conn.execute(
            "INSERT INTO entity_aliases (entity_id, alias) VALUES (?, ?)",
            (entity_id, cleaned),
        )
    except sqlite3.IntegrityError as exc:
        msg = str(exc).lower()
        if "unique" in msg:
            raise DuplicateAliasError(
                "alias %r already exists for entity %d" % (cleaned, entity_id)
            ) from exc
        raise EntityNotFoundError("entity %d does not exist" % entity_id) from exc
    return int(cursor.lastrowid)


def get_aliases(conn: sqlite3.Connection, entity_id: int) -> list[dict[str, Any]]:
    """Return aliases for an entity in ascending ID order."""
    rows = conn.execute(
        "SELECT id, entity_id, alias FROM entity_aliases "
        "WHERE entity_id = ? ORDER BY id ASC",
        (entity_id,),
    ).fetchall()
    return [_row_to_dict(r) for r in rows]


def remove_alias(conn: sqlite3.Connection, alias_id: int) -> bool:
    """Remove an alias by its row ID."""
    cursor = conn.execute("DELETE FROM entity_aliases WHERE id = ?", (alias_id,))
    return cursor.rowcount > 0
