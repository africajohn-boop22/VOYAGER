"""Question-first answer-set data model for VOYAGER research (R4.1)."""
from __future__ import annotations

import re
import sqlite3
from typing import Any, Optional

_UNSET = object()

VALID_QUESTION_STATUSES = {"draft", "active", "archived"}
VALID_VERSION_STATUSES = {"draft", "review", "approved", "archived"}
VALID_RELATION_TYPES = {"supports", "discovered_by", "verifies"}


class QuestionError(Exception):
    """Base error for question/answer-set failures."""


class VersionImmutableError(QuestionError):
    """Raised when modifying an approved/archived version."""


class DuplicateAnswerError(QuestionError):
    """Raised when an answer's normalized text already exists in the version."""


class AliasCollisionError(QuestionError):
    """Raised when an alias collides with an answer or alias in the version."""


class DuplicateGemError(QuestionError):
    """Raised when a second gem is selected in a version."""


def _clean_text(value: Optional[str]) -> Optional[str]:
    if value is None:
        return None
    cleaned = value.strip()
    return cleaned if cleaned != "" else None


def _require_text(value: Any, label: str) -> str:
    if not isinstance(value, str):
        raise ValueError("%s must be a string" % label)
    cleaned = value.strip()
    if cleaned == "":
        raise ValueError("%s must not be empty" % label)
    return cleaned


def _normalize(text: str) -> str:
    return re.sub(r"\s+", " ", text.strip()).casefold()


def _row_to_dict(row: sqlite3.Row) -> dict[str, Any]:
    return {key: row[key] for key in row.keys()}


def _has_column(conn, table: str, column: str) -> bool:
    """Whether a schema column exists (pre-v12 databases lack identity columns)."""
    return any(
        row[1] == column for row in conn.execute("PRAGMA table_info(%s)" % table).fetchall()
    )


def _question_columns(conn) -> str:
    columns = "id, prompt, description, status, next_version_number"
    if _has_column(conn, "questions", "collection_id"):
        columns += ", collection_id"
    return columns + ", created_at, updated_at"


def _version_columns(conn) -> str:
    columns = "id, question_id, version_number, status, change_note"
    if _has_column(conn, "answer_set_versions", "collection_id"):
        columns += ", collection_id"
    if _has_column(conn, "answer_set_versions", "edition_id"):
        columns += ", edition_id"
    return columns + ", created_at, updated_at"


def _version_status(conn, version_id) -> Optional[str]:
    row = conn.execute(
        "SELECT status FROM answer_set_versions WHERE id = ?", (version_id,)
    ).fetchone()
    return row["status"] if row else None


def _editable(version_status: Optional[str]) -> bool:
    return version_status in ("draft", "review")


# ---------------------------------------------------------------------------
# Questions
# ---------------------------------------------------------------------------


def create_question(
    conn,
    prompt: str,
    description: Optional[str] = None,
    status: str = "draft",
    collection_id: Optional[int] = None,
) -> int:
    p = _require_text(prompt, "prompt")
    if status not in VALID_QUESTION_STATUSES:
        raise ValueError("invalid question status: %s" % status)
    if collection_id is not None:
        if not _has_column(conn, "questions", "collection_id"):
            raise ValueError("database schema does not support collections")
        if conn.execute(
            "SELECT 1 FROM collections WHERE id = ?", (collection_id,)
        ).fetchone() is None:
            raise ValueError("collection %d does not exist" % collection_id)
        cursor = conn.execute(
            "INSERT INTO questions (prompt, description, status, collection_id) "
            "VALUES (?, ?, ?, ?)",
            (p, _clean_text(description), status, collection_id),
        )
    else:
        cursor = conn.execute(
            "INSERT INTO questions (prompt, description, status) VALUES (?, ?, ?)",
            (p, _clean_text(description), status),
        )
    return int(cursor.lastrowid)


def get_question(conn, question_id: int) -> Optional[dict[str, Any]]:
    row = conn.execute(
        "SELECT %s FROM questions WHERE id = ?" % _question_columns(conn),
        (question_id,),
    ).fetchone()
    return _row_to_dict(row) if row else None


def list_questions(conn, *, limit: Optional[int] = None, offset: int = 0) -> list[dict[str, Any]]:
    columns = _question_columns(conn)
    if limit is None:
        rows = conn.execute(
            "SELECT %s FROM questions ORDER BY id ASC LIMIT -1 OFFSET ?" % columns,
            (offset,),
        ).fetchall()
    else:
        if limit < 0:
            raise ValueError("limit must be non-negative")
        rows = conn.execute(
            "SELECT %s FROM questions ORDER BY id ASC LIMIT ? OFFSET ?" % columns,
            (limit, offset),
        ).fetchall()
    return [_row_to_dict(r) for r in rows]


def update_question(conn, question_id: int, *, prompt: Any = _UNSET, description: Any = _UNSET, status: Any = _UNSET) -> bool:
    if get_question(conn, question_id) is None:
        return False
    fields = []
    params = []
    if prompt is not _UNSET:
        fields.append("prompt = ?")
        params.append(_require_text(prompt, "prompt"))
    if description is not _UNSET:
        fields.append("description = ?")
        params.append(_clean_text(description))
    if status is not _UNSET:
        if status not in VALID_QUESTION_STATUSES:
            raise ValueError("invalid question status: %s" % status)
        fields.append("status = ?")
        params.append(status)
    if not fields:
        return True
    fields.append("updated_at = datetime('now')")
    params.append(question_id)
    conn.execute("UPDATE questions SET %s WHERE id = ?" % ", ".join(fields), params)
    return True


def delete_question(conn, question_id: int) -> bool:
    cursor = conn.execute("DELETE FROM questions WHERE id = ?", (question_id,))
    return cursor.rowcount > 0


# ---------------------------------------------------------------------------
# Versions
# ---------------------------------------------------------------------------


def _resolve_version_edition(conn, question_id: int, collection_id: int, edition_id: Optional[int]) -> int:
    """Resolve the edition a new version must inherit for an assigned question.

    Precedence: explicit edition, the collection's ``current`` edition, a
    single existing edition.  Ambiguous collections require an explicit
    edition rather than silently creating a NULL identity.
    """
    if edition_id is not None:
        row = conn.execute(
            "SELECT id, collection_id FROM editions WHERE id = ?", (edition_id,)
        ).fetchone()
        if row is None:
            raise ValueError("edition %d does not exist" % edition_id)
        if int(row["collection_id"]) != int(collection_id):
            raise ValueError(
                "edition %d does not belong to collection %d"
                % (edition_id, collection_id)
            )
        return int(row["id"])

    row = conn.execute(
        "SELECT id FROM editions WHERE collection_id = ? AND edition_type = 'current' "
        "ORDER BY id DESC LIMIT 1",
        (collection_id,),
    ).fetchone()
    if row is not None:
        return int(row["id"])

    editions = conn.execute(
        "SELECT id FROM editions WHERE collection_id = ? ORDER BY id ASC",
        (collection_id,),
    ).fetchall()
    if len(editions) == 1:
        return int(editions[0]["id"])
    if not editions:
        raise ValueError(
            "question %d is assigned to collection %d but no edition exists"
            % (question_id, collection_id)
        )
    raise ValueError(
        "question %d requires an explicit edition_id: collection %d has %d editions "
        "and none is marked 'current'"
        % (question_id, collection_id, len(editions))
    )


def create_version(
    conn,
    question_id: int,
    change_note: Optional[str] = None,
    edition_id: Optional[int] = None,
) -> int:
    q = get_question(conn, question_id)
    if q is None:
        raise ValueError("question %d does not exist" % question_id)

    collection_id = q.get("collection_id")
    supports_identity = _has_column(conn, "answer_set_versions", "collection_id") and _has_column(
        conn, "answer_set_versions", "edition_id"
    )
    if collection_id is None:
        if edition_id is not None:
            raise ValueError(
                "edition_id requires question %d to be assigned to a collection"
                % question_id
            )
        resolved_edition_id = None
    elif not supports_identity:
        raise ValueError("database schema does not support collection versions")
    else:
        resolved_edition_id = _resolve_version_edition(
            conn, question_id, int(collection_id), edition_id
        )

    # Derive the number from persisted rows at statement execution time, but
    # never go backwards past the stored monotonic counter.  This repairs a
    # stale counter and still avoids reusing a deleted version number.
    if supports_identity:
        cursor = conn.execute(
            """
            INSERT INTO answer_set_versions
                (question_id, version_number, change_note, collection_id, edition_id)
            SELECT ?, MAX(
                COALESCE((SELECT next_version_number FROM questions WHERE id = ?), 1),
                COALESCE((SELECT MAX(version_number) FROM answer_set_versions
                          WHERE question_id = ?), 0) + 1
            ), ?, ?, ?
            """,
            (
                question_id,
                question_id,
                question_id,
                _clean_text(change_note),
                collection_id,
                resolved_edition_id,
            ),
        )
    else:
        cursor = conn.execute(
            """
            INSERT INTO answer_set_versions
                (question_id, version_number, change_note)
            SELECT ?, MAX(
                COALESCE((SELECT next_version_number FROM questions WHERE id = ?), 1),
                COALESCE((SELECT MAX(version_number) FROM answer_set_versions
                          WHERE question_id = ?), 0) + 1
            ), ?
            """,
            (question_id, question_id, question_id, _clean_text(change_note)),
        )
    version_id = int(cursor.lastrowid)
    row = conn.execute(
        "SELECT version_number FROM answer_set_versions WHERE id = ?", (version_id,)
    ).fetchone()
    next_v = int(row["version_number"]) + 1
    conn.execute(
        """
        UPDATE questions
        SET next_version_number = MAX(
                ?,
                COALESCE(next_version_number, 1),
                COALESCE((SELECT MAX(version_number) FROM answer_set_versions
                          WHERE question_id = ?), 0) + 1
            ),
            updated_at = datetime('now')
        WHERE id = ?
        """,
        (next_v, question_id, question_id),
    )
    return version_id


def get_version(conn, version_id: int) -> Optional[dict[str, Any]]:
    row = conn.execute(
        "SELECT %s FROM answer_set_versions WHERE id = ?" % _version_columns(conn),
        (version_id,),
    ).fetchone()
    return _row_to_dict(row) if row else None


def list_versions(conn, question_id: int) -> list[dict[str, Any]]:
    rows = conn.execute(
        "SELECT %s FROM answer_set_versions WHERE question_id = ? "
        "ORDER BY version_number ASC" % _version_columns(conn),
        (question_id,),
    ).fetchall()
    return [_row_to_dict(r) for r in rows]


def update_version_status(conn, version_id: int, status: str) -> bool:
    vs = _version_status(conn, version_id)
    if vs is None:
        return False
    if status not in VALID_VERSION_STATUSES:
        raise ValueError("invalid version status: %s" % status)
    # transitions
    allowed = {
        "draft": {"review", "archived"},
        "review": {"draft", "approved", "archived"},
        "approved": {"archived"},
        "archived": set(),
    }
    if status not in allowed.get(vs, set()) and status != vs:
        raise ValueError("cannot transition version from %s to %s" % (vs, status))
    conn.execute(
        "UPDATE answer_set_versions SET status = ?, updated_at = datetime('now') WHERE id = ?",
        (status, version_id),
    )
    return True


def update_version_change_note(conn, version_id: int, change_note: Optional[str]) -> bool:
    vs = _version_status(conn, version_id)
    if vs is None:
        return False
    if not _editable(vs):
        raise VersionImmutableError("version %d is not editable" % version_id)
    conn.execute(
        "UPDATE answer_set_versions SET change_note = ?, updated_at = datetime('now') WHERE id = ?",
        (_clean_text(change_note), version_id),
    )
    return True


def delete_version(conn, version_id: int) -> bool:
    vs = _version_status(conn, version_id)
    if vs is None:
        return False
    if vs == "approved":
        raise VersionImmutableError("cannot delete approved version %d" % version_id)
    cursor = conn.execute("DELETE FROM answer_set_versions WHERE id = ?", (version_id,))
    return cursor.rowcount > 0


# ---------------------------------------------------------------------------
# Answers
# ---------------------------------------------------------------------------


def _version_editable_check(conn, version_id: int) -> None:
    vs = _version_status(conn, version_id)
    if vs is None:
        raise ValueError("version %d does not exist" % version_id)
    if not _editable(vs):
        raise VersionImmutableError("version %d is not editable" % version_id)


def _assert_no_gem_conflict(conn, version_id: int, exclude_answer_id: Optional[int] = None) -> None:
    q = "SELECT COUNT(*) FROM answers WHERE version_id = ? AND is_selected_gem = 1"
    params: list[Any] = [version_id]
    if exclude_answer_id is not None:
        q += " AND id != ?"
        params.append(exclude_answer_id)
    if conn.execute(q, params).fetchone()[0] > 0:
        raise DuplicateGemError("version %d already has a selected gem" % version_id)


def _check_answer_duplicate(conn, version_id: int, normalized: str, exclude_answer_id: Optional[int] = None) -> None:
    q = "SELECT id FROM answers WHERE version_id = ? AND normalized_text = ?"
    params: list[Any] = [version_id, normalized]
    if exclude_answer_id is not None:
        q += " AND id != ?"
        params.append(exclude_answer_id)
    if conn.execute(q, params).fetchone() is not None:
        raise DuplicateAnswerError("duplicate answer in version %d" % version_id)


def _check_alias_collision(conn, version_id: int, normalized_alias: str, exclude_answer_id: Optional[int] = None) -> None:
    # alias must not match any answer's canonical text in same version
    q = "SELECT id FROM answers WHERE version_id = ? AND normalized_text = ?"
    params: list[Any] = [version_id, normalized_alias]
    if exclude_answer_id is not None:
        q += " AND id != ?"
        params.append(exclude_answer_id)
    if conn.execute(q, params).fetchone() is not None:
        raise AliasCollisionError("alias collides with an answer in version %d" % version_id)
    # alias must not match any existing alias in same version (possibly on different answer)
    row = conn.execute(
        "SELECT aa.id FROM answer_aliases aa JOIN answers a ON a.id = aa.answer_id "
        "WHERE a.version_id = ? AND aa.normalized_alias = ?",
        (version_id, normalized_alias),
    ).fetchone()
    if row is not None:
        raise AliasCollisionError("alias already exists in version %d" % version_id)


def create_answer(
    conn,
    version_id: int,
    canonical_text: str,
    *,
    description: Optional[str] = None,
    entity_id: Optional[int] = None,
    is_selected_gem: bool = False,
    sort_order: Optional[int] = None,
) -> int:
    _version_editable_check(conn, version_id)
    text = _require_text(canonical_text, "canonical_text")
    norm = _normalize(text)
    _check_answer_duplicate(conn, version_id, norm)
    if is_selected_gem:
        _assert_no_gem_conflict(conn, version_id)
    if sort_order is None:
        row = conn.execute(
            "SELECT COALESCE(MAX(sort_order), 0) + 1 AS s FROM answers WHERE version_id = ?",
            (version_id,),
        ).fetchone()
        sort_order = int(row["s"]) if row else 1
    cursor = conn.execute(
        "INSERT INTO answers (version_id, canonical_text, normalized_text, description, entity_id, is_selected_gem, sort_order) "
        "VALUES (?, ?, ?, ?, ?, ?, ?)",
        (version_id, text, norm, _clean_text(description), entity_id, 1 if is_selected_gem else 0, sort_order),
    )
    return int(cursor.lastrowid)


def get_answer(conn, answer_id: int) -> Optional[dict[str, Any]]:
    row = conn.execute(
        "SELECT id, version_id, canonical_text, normalized_text, description, entity_id, "
        "is_selected_gem, sort_order, created_at, updated_at FROM answers WHERE id = ?",
        (answer_id,),
    ).fetchone()
    return _row_to_dict(row) if row else None


def list_answers(conn, version_id: int) -> list[dict[str, Any]]:
    rows = conn.execute(
        "SELECT id, version_id, canonical_text, normalized_text, description, entity_id, "
        "is_selected_gem, sort_order, created_at, updated_at FROM answers "
        "WHERE version_id = ? ORDER BY sort_order ASC, id ASC",
        (version_id,),
    ).fetchall()
    return [_row_to_dict(r) for r in rows]


def update_answer(
    conn,
    answer_id: int,
    *,
    canonical_text: Any = _UNSET,
    description: Any = _UNSET,
    entity_id: Any = _UNSET,
    is_selected_gem: Any = _UNSET,
    sort_order: Any = _UNSET,
) -> bool:
    ans = get_answer(conn, answer_id)
    if ans is None:
        return False
    vs = _version_status(conn, ans["version_id"])
    if not _editable(vs):
        raise VersionImmutableError("version %d is not editable" % ans["version_id"])
    fields = []
    params = []
    if canonical_text is not _UNSET:
        text = _require_text(canonical_text, "canonical_text")
        norm = _normalize(text)
        _check_answer_duplicate(conn, ans["version_id"], norm, exclude_answer_id=answer_id)
        fields.append("canonical_text = ?")
        params.append(text)
        fields.append("normalized_text = ?")
        params.append(norm)
    if description is not _UNSET:
        fields.append("description = ?")
        params.append(_clean_text(description))
    if entity_id is not _UNSET:
        fields.append("entity_id = ?")
        params.append(entity_id)
    if is_selected_gem is not _UNSET:
        if is_selected_gem:
            _assert_no_gem_conflict(conn, ans["version_id"], exclude_answer_id=answer_id)
        fields.append("is_selected_gem = ?")
        params.append(1 if is_selected_gem else 0)
    if sort_order is not _UNSET:
        fields.append("sort_order = ?")
        params.append(int(sort_order))
    if not fields:
        return True
    fields.append("updated_at = datetime('now')")
    params.append(answer_id)
    conn.execute("UPDATE answers SET %s WHERE id = ?" % ", ".join(fields), params)
    return True


def delete_answer(conn, answer_id: int) -> bool:
    ans = get_answer(conn, answer_id)
    if ans is None:
        return False
    vs = _version_status(conn, ans["version_id"])
    if not _editable(vs):
        raise VersionImmutableError("version %d is not editable" % ans["version_id"])
    cursor = conn.execute("DELETE FROM answers WHERE id = ?", (answer_id,))
    return cursor.rowcount > 0


# ---------------------------------------------------------------------------
# Aliases
# ---------------------------------------------------------------------------


def create_alias(conn, answer_id: int, alias_text: str, alias_type: Optional[str] = None) -> int:
    ans = get_answer(conn, answer_id)
    if ans is None:
        raise ValueError("answer %d does not exist" % answer_id)
    vs = _version_status(conn, ans["version_id"])
    if not _editable(vs):
        raise VersionImmutableError("version %d is not editable" % ans["version_id"])
    text = _require_text(alias_text, "alias_text")
    norm = _normalize(text)
    _check_alias_collision(conn, ans["version_id"], norm, exclude_answer_id=answer_id)
    # duplicate within same answer
    dup = conn.execute(
        "SELECT 1 FROM answer_aliases WHERE answer_id = ? AND normalized_alias = ?",
        (answer_id, norm),
    ).fetchone()
    if dup:
        raise AliasCollisionError("alias already exists for answer %d" % answer_id)
    cursor = conn.execute(
        "INSERT INTO answer_aliases (answer_id, alias_text, normalized_alias, alias_type) VALUES (?, ?, ?, ?)",
        (answer_id, text, norm, _clean_text(alias_type)),
    )
    return int(cursor.lastrowid)


def get_aliases(conn, answer_id: int) -> list[dict[str, Any]]:
    rows = conn.execute(
        "SELECT id, answer_id, alias_text, normalized_alias, alias_type, created_at "
        "FROM answer_aliases WHERE answer_id = ? ORDER BY id ASC",
        (answer_id,),
    ).fetchall()
    return [_row_to_dict(r) for r in rows]


def delete_alias(conn, alias_id: int) -> bool:
    row = conn.execute(
        "SELECT aa.id, a.version_id FROM answer_aliases aa JOIN answers a ON a.id = aa.answer_id WHERE aa.id = ?",
        (alias_id,),
    ).fetchone()
    if row is None:
        return False
    vs = _version_status(conn, row["version_id"])
    if not _editable(vs):
        raise VersionImmutableError("version %d is not editable" % row["version_id"])
    cursor = conn.execute("DELETE FROM answer_aliases WHERE id = ?", (alias_id,))
    return cursor.rowcount > 0


# ---------------------------------------------------------------------------
# Answer-source provenance
# ---------------------------------------------------------------------------


def associate_answer_source(
    conn, answer_id: int, source_id: int, relation_type: str = "supports", notes: Optional[str] = None
) -> None:
    ans = get_answer(conn, answer_id)
    if ans is None:
        raise ValueError("answer %d does not exist" % answer_id)
    vs = _version_status(conn, ans["version_id"])
    if not _editable(vs):
        raise VersionImmutableError("version %d is not editable" % ans["version_id"])
    if relation_type not in VALID_RELATION_TYPES:
        raise ValueError("invalid relation_type: %s" % relation_type)
    # source existence
    if conn.execute("SELECT 1 FROM sources WHERE id = ?", (source_id,)).fetchone() is None:
        raise ValueError("source %d does not exist" % source_id)
    try:
        conn.execute(
            "INSERT INTO answer_sources (answer_id, source_id, relation_type, notes) VALUES (?, ?, ?, ?)",
            (answer_id, source_id, relation_type, _clean_text(notes)),
        )
    except sqlite3.IntegrityError as exc:
        raise QuestionError("association already exists") from exc


def remove_answer_source(conn, answer_id: int, source_id: int, relation_type: Optional[str] = None) -> bool:
    ans = get_answer(conn, answer_id)
    if ans is None:
        return False
    vs = _version_status(conn, ans["version_id"])
    if not _editable(vs):
        raise VersionImmutableError("version %d is not editable" % ans["version_id"])
    if relation_type is None:
        cursor = conn.execute(
            "DELETE FROM answer_sources WHERE answer_id = ? AND source_id = ?", (answer_id, source_id)
        )
    else:
        cursor = conn.execute(
            "DELETE FROM answer_sources WHERE answer_id = ? AND source_id = ? AND relation_type = ?",
            (answer_id, source_id, relation_type),
        )
    return cursor.rowcount > 0


def get_sources_for_answer(conn, answer_id: int) -> list[dict[str, Any]]:
    rows = conn.execute(
        "SELECT s.id, s.name, s.kind, s.uri, a_s.relation_type, a_s.notes "
        "FROM sources s JOIN answer_sources a_s ON a_s.source_id = s.id "
        "WHERE a_s.answer_id = ? ORDER BY s.id ASC",
        (answer_id,),
    ).fetchall()
    return [_row_to_dict(r) for r in rows]


def get_answers_for_source(conn, source_id: int) -> list[dict[str, Any]]:
    rows = conn.execute(
        "SELECT a.id, a.version_id, a.canonical_text FROM answers a "
        "JOIN answer_sources a_s ON a_s.answer_id = a.id "
        "WHERE a_s.source_id = ? ORDER BY a.id ASC",
        (source_id,),
    ).fetchall()
    return [_row_to_dict(r) for r in rows]
