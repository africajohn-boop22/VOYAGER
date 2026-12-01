"""Knowledge organisation for the VOYAGER canonical research database (R3.3).

Categories, entity-category assignments and entity relationships.  Operates on a
caller-supplied connection from ``research_db``; transaction and connection
lifetime remain the caller's responsibility.
"""
from __future__ import annotations

import sqlite3
from typing import Any, Optional

_UNSET = object()

from entities import EntityNotFoundError  # noqa: E402


class KnowledgeError(Exception):
    """Base error for knowledge-organisation failures."""


class DuplicateCategoryError(KnowledgeError):
    """Raised when a category name conflicts with an existing one."""


class DuplicateRelationshipError(KnowledgeError):
    """Raised when an identical relationship already exists."""


class DuplicateAssignmentError(KnowledgeError):
    """Raised when an entity-category assignment already exists."""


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


# ---------------------------------------------------------------------------
# Categories
# ---------------------------------------------------------------------------


def create_category(
    conn: sqlite3.Connection, name: str, description: Optional[str] = None
) -> int:
    cleaned = _require_name(name, "category name")
    desc = _clean_text(description)
    try:
        cursor = conn.execute(
            "INSERT INTO categories (name, description) VALUES (?, ?)",
            (cleaned, desc),
        )
    except sqlite3.IntegrityError as exc:
        raise DuplicateCategoryError(
            "category %r already exists" % cleaned
        ) from exc
    return int(cursor.lastrowid)


def get_category(conn: sqlite3.Connection, category_id: int) -> Optional[dict[str, Any]]:
    row = conn.execute(
        "SELECT id, name, description FROM categories WHERE id = ?", (category_id,)
    ).fetchone()
    if row is None:
        return None
    return _row_to_dict(row)


def list_categories(
    conn: sqlite3.Connection, *, limit: Optional[int] = None, offset: int = 0
) -> list[dict[str, Any]]:
    if limit is None:
        rows = conn.execute(
            "SELECT id, name, description FROM categories ORDER BY id ASC LIMIT -1 OFFSET ?",
            (offset,),
        ).fetchall()
    else:
        if limit < 0:
            raise ValueError("limit must be non-negative")
        rows = conn.execute(
            "SELECT id, name, description FROM categories ORDER BY id ASC LIMIT ? OFFSET ?",
            (limit, offset),
        ).fetchall()
    return [_row_to_dict(r) for r in rows]


def update_category(
    conn: sqlite3.Connection,
    category_id: int,
    *,
    name: Any = _UNSET,
    description: Any = _UNSET,
) -> bool:
    existing = get_category(conn, category_id)
    if existing is None:
        return False
    if name is _UNSET and description is _UNSET:
        return True
    fields: list[str] = []
    params: list[Any] = []
    if name is not _UNSET:
        fields.append("name = ?")
        params.append(_require_name(name, "category name"))
    if description is not _UNSET:
        fields.append("description = ?")
        params.append(_clean_text(description))
    params.append(category_id)
    try:
        conn.execute(
            "UPDATE categories SET %s WHERE id = ?" % ", ".join(fields), params
        )
    except sqlite3.IntegrityError as exc:
        raise DuplicateCategoryError("category name already exists") from exc
    return True


def delete_category(conn: sqlite3.Connection, category_id: int) -> bool:
    cursor = conn.execute("DELETE FROM categories WHERE id = ?", (category_id,))
    return cursor.rowcount > 0


# ---------------------------------------------------------------------------
# Entity-category assignments
# ---------------------------------------------------------------------------


def _entity_exists(conn, entity_id):
    return conn.execute(
        "SELECT 1 FROM entities WHERE id = ?", (entity_id,)
    ).fetchone() is not None


def _category_exists(conn, category_id):
    return conn.execute(
        "SELECT 1 FROM categories WHERE id = ?", (category_id,)
    ).fetchone() is not None


def assign_category(conn, entity_id: int, category_id: int) -> None:
    if not _entity_exists(conn, entity_id):
        raise EntityNotFoundError("entity %d does not exist" % entity_id)
    if not _category_exists(conn, category_id):
        raise EntityNotFoundError("category %d does not exist" % category_id)
    try:
        conn.execute(
            "INSERT INTO entity_categories (entity_id, category_id) VALUES (?, ?)",
            (entity_id, category_id),
        )
    except sqlite3.IntegrityError as exc:
        raise DuplicateAssignmentError(
            "entity %d already assigned to category %d" % (entity_id, category_id)
        ) from exc


def remove_category(conn, entity_id: int, category_id: int) -> bool:
    cursor = conn.execute(
        "DELETE FROM entity_categories WHERE entity_id = ? AND category_id = ?",
        (entity_id, category_id),
    )
    return cursor.rowcount > 0


def get_categories_for_entity(
    conn: sqlite3.Connection, entity_id: int
) -> list[dict[str, Any]]:
    rows = conn.execute(
        "SELECT c.id, c.name, c.description FROM categories c "
        "JOIN entity_categories ec ON ec.category_id = c.id "
        "WHERE ec.entity_id = ? ORDER BY c.id ASC",
        (entity_id,),
    ).fetchall()
    return [_row_to_dict(r) for r in rows]


def get_entities_for_category(
    conn: sqlite3.Connection, category_id: int
) -> list[dict[str, Any]]:
    rows = conn.execute(
        "SELECT e.id, e.canonical_name, e.description, e.created_at, e.updated_at "
        "FROM entities e JOIN entity_categories ec ON ec.entity_id = e.id "
        "WHERE ec.category_id = ? ORDER BY e.id ASC",
        (category_id,),
    ).fetchall()
    return [_row_to_dict(r) for r in rows]


# ---------------------------------------------------------------------------
# Relationships
# ---------------------------------------------------------------------------


def create_relationship(
    conn: sqlite3.Connection,
    from_entity_id: int,
    to_entity_id: int,
    relationship_type: str,
) -> int:
    if not _entity_exists(conn, from_entity_id):
        raise EntityNotFoundError("entity %d does not exist" % from_entity_id)
    if not _entity_exists(conn, to_entity_id):
        raise EntityNotFoundError("entity %d does not exist" % to_entity_id)
    rtype = _require_name(relationship_type, "relationship type")
    # Prevent exact duplicates.
    existing = conn.execute(
        "SELECT id FROM entity_relationships "
        "WHERE from_entity_id = ? AND to_entity_id = ? AND relationship_type = ?",
        (from_entity_id, to_entity_id, rtype),
    ).fetchone()
    if existing is not None:
        raise DuplicateRelationshipError(
            "relationship already exists between %d and %d (%s)"
            % (from_entity_id, to_entity_id, rtype)
        )
    cursor = conn.execute(
        "INSERT INTO entity_relationships (from_entity_id, to_entity_id, relationship_type) "
        "VALUES (?, ?, ?)",
        (from_entity_id, to_entity_id, rtype),
    )
    return int(cursor.lastrowid)


def get_relationship(
    conn: sqlite3.Connection, relationship_id: int
) -> Optional[dict[str, Any]]:
    row = conn.execute(
        "SELECT id, from_entity_id, to_entity_id, relationship_type, created_at "
        "FROM entity_relationships WHERE id = ?",
        (relationship_id,),
    ).fetchone()
    if row is None:
        return None
    return _row_to_dict(row)


def list_relationships(
    conn: sqlite3.Connection, *, limit: Optional[int] = None, offset: int = 0
) -> list[dict[str, Any]]:
    if limit is None:
        rows = conn.execute(
            "SELECT id, from_entity_id, to_entity_id, relationship_type, created_at "
            "FROM entity_relationships ORDER BY id ASC LIMIT -1 OFFSET ?",
            (offset,),
        ).fetchall()
    else:
        if limit < 0:
            raise ValueError("limit must be non-negative")
        rows = conn.execute(
            "SELECT id, from_entity_id, to_entity_id, relationship_type, created_at "
            "FROM entity_relationships ORDER BY id ASC LIMIT ? OFFSET ?",
            (limit, offset),
        ).fetchall()
    return [_row_to_dict(r) for r in rows]


def get_relationships_for_entity(
    conn: sqlite3.Connection,
    entity_id: int,
    *,
    direction: str = "both",
    relationship_type: Optional[str] = None,
) -> list[dict[str, Any]]:
    if direction not in ("outgoing", "incoming", "both"):
        raise ValueError("direction must be outgoing, incoming or both")
    if not _entity_exists(conn, entity_id):
        raise EntityNotFoundError("entity %d does not exist" % entity_id)
    clauses = []
    params: list[Any] = []
    if direction == "outgoing":
        clauses.append("from_entity_id = ?")
        params.append(entity_id)
    elif direction == "incoming":
        clauses.append("to_entity_id = ?")
        params.append(entity_id)
    else:
        clauses.append("(from_entity_id = ? OR to_entity_id = ?)")
        params.extend([entity_id, entity_id])
    if relationship_type is not None:
        rt = _require_name(relationship_type, "relationship type")
        clauses.append("relationship_type = ?")
        params.append(rt)
    where = " AND ".join(clauses)
    rows = conn.execute(
        "SELECT id, from_entity_id, to_entity_id, relationship_type, created_at "
        "FROM entity_relationships WHERE %s ORDER BY id ASC" % where,
        params,
    ).fetchall()
    return [_row_to_dict(r) for r in rows]


def delete_relationship(conn: sqlite3.Connection, relationship_id: int) -> bool:
    cursor = conn.execute(
        "DELETE FROM entity_relationships WHERE id = ?", (relationship_id,)
    )
    return cursor.rowcount > 0
