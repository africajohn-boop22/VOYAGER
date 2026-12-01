"""Canonical research database foundation for the VOYAGER research pipeline.

R3.1 provides the SQLite schema, versioned migrations, connection management and
transaction helpers.  It deliberately does not implement entity CRUD, alias
resolution, category management, relationship semantics, provenance ingestion or
duplicate detection; those belong to later R3 batches.

The canonical database is a separate file from the R2 HTTP response cache.
"""
from __future__ import annotations

import sqlite3
from contextlib import contextmanager
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Iterable, Iterator

from paths import DATABASE_DIR


class DatabaseError(RuntimeError):
    """Raised when a database operation or migration fails."""


@dataclass(frozen=True)
class Migration:
    """A single versioned schema migration."""

    version: int
    name: str
    statements: tuple[str, ...]


def _now_iso() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def default_database_path() -> Path:
    """Return the canonical database path derived from paths.py."""
    return (DATABASE_DIR / "research.sqlite").resolve()


class _Connection(sqlite3.Connection):
    """Connection subclass that closes on context exit."""

    def __enter__(self):
        return self

    def __exit__(self, exc_type, exc, tb):
        try:
            if exc_type is None:
                self.commit()
            else:
                self.rollback()
        finally:
            self.close()
        return False


def connect(path: str | Path) -> _Connection:
    """Open a connection with foreign keys enabled and row access by name.

    The returned connection is also a context manager that commits on normal
    exit, rolls back on exception, and always closes.
    """
    db_path = Path(path)
    if str(db_path) != ":memory:":
        db_path.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(str(db_path), factory=_Connection)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    return conn


@contextmanager
def database(path: str | Path) -> Iterator[sqlite3.Connection]:
    """Context manager owning connection lifetime and transaction outcome.

    On normal exit the transaction is committed; on an exception it is rolled
    back.  The connection is always closed.  Exceptions propagate unchanged.
    """
    conn = connect(path)
    try:
        yield conn
        conn.commit()
    except BaseException:
        conn.rollback()
        raise
    finally:
        conn.close()


def _migration_table_exists(conn: sqlite3.Connection) -> bool:
    row = conn.execute(
        "SELECT 1 FROM sqlite_master WHERE type='table' AND name='schema_migrations'"
    ).fetchone()
    return row is not None


def current_schema_version(conn: sqlite3.Connection) -> int:
    """Return the highest applied migration version, or 0 if none.

    Raises DatabaseError if the schema_migrations table exists but is unusable.
    """
    if not _migration_table_exists(conn):
        return 0
    try:
        row = conn.execute(
            "SELECT COALESCE(MAX(version), 0) AS version FROM schema_migrations"
        ).fetchone()
    except sqlite3.Error as exc:
        raise DatabaseError("unable to read schema version") from exc
    if row is None:
        return 0
    try:
        return int(row["version"])
    except (TypeError, ValueError, KeyError) as exc:
        raise DatabaseError("invalid schema version value") from exc


def _ensure_migration_table(conn: sqlite3.Connection) -> None:
    conn.execute(
        """
        CREATE TABLE IF NOT EXISTS schema_migrations (
            version INTEGER PRIMARY KEY,
            name TEXT NOT NULL,
            applied_at TEXT NOT NULL
        )
        """
    )
    conn.commit()


# Migrations that rebuild a table referenced by ON DELETE CASCADE rows.  They
# must run with foreign-key enforcement disabled *before* the transaction
# starts; SQLite silently ignores PRAGMA foreign_keys changes made inside a
# transaction.
_REBUILD_MIGRATIONS = frozenset({12, 13})

# Tables whose rows must survive a table rebuild.  answer_rarity cascades from
# answers, which cascades from answer_set_versions; the others reference the
# versions table directly.
_FK_DEPENDENT_TABLES = (
    "questions",
    "answer_set_versions",
    "answers",
    "answer_aliases",
    "answer_sources",
    "answer_rarity",
    "gem_selections",
    "answer_set_releases",
)

_CORE_ROW_COUNT_TABLES = (
    "questions",
    "answer_set_versions",
    "answers",
    "answer_aliases",
    "answer_rarity",
)


def _foreign_keys_enabled(conn: sqlite3.Connection) -> bool:
    return int(conn.execute("PRAGMA foreign_keys").fetchone()[0]) == 1


def _set_foreign_keys(conn: sqlite3.Connection, enabled: bool) -> None:
    """Set foreign-key enforcement, refusing to pretend it worked.

    SQLite ignores ``PRAGMA foreign_keys`` changes inside an open transaction.
    Raising is safer than silently leaving the previous value in place.
    """
    if conn.in_transaction:
        raise DatabaseError("cannot change foreign_keys inside an open transaction")
    conn.execute("PRAGMA foreign_keys = %s" % ("ON" if enabled else "OFF"))
    actual = _foreign_keys_enabled(conn)
    if actual != enabled:
        raise DatabaseError(
            "PRAGMA foreign_keys did not change to %s" % ("ON" if enabled else "OFF")
        )


def _table_counts(conn: sqlite3.Connection, tables: Iterable[str]) -> dict[str, int | None]:
    """Return row counts, or None for tables that do not exist yet."""
    counts: dict[str, int | None] = {}
    for table in tables:
        try:
            counts[table] = int(
                conn.execute("SELECT COUNT(*) FROM %s" % table).fetchone()[0]
            )
        except sqlite3.OperationalError:
            counts[table] = None
    return counts


def _assert_counts_unchanged(
    before: dict[str, int | None],
    after: dict[str, int | None],
    migration: Migration,
) -> None:
    for table, old_count in before.items():
        if old_count is None:
            continue
        new_count = after.get(table)
        if new_count != old_count:
            raise DatabaseError(
                "migration %d (%s) changed %s row count from %s to %s"
                % (migration.version, migration.name, table, old_count, new_count)
            )


def _check_database_integrity(conn: sqlite3.Connection, context: str) -> None:
    integrity = conn.execute("PRAGMA integrity_check").fetchone()[0]
    if integrity != "ok":
        raise DatabaseError("%s integrity check failed: %s" % (context, integrity))
    violations = conn.execute("PRAGMA foreign_key_check").fetchall()
    if violations:
        raise DatabaseError(
            "%s foreign key check failed: %d violation(s)"
            % (context, len(violations))
        )


def _apply_one(conn: sqlite3.Connection, migration: Migration) -> bool:
    """Apply a single migration in its own transaction. Returns applied flag.

    Rebuild migrations disable foreign-key enforcement before BEGIN, verify
    that the pragma actually changed, assert that all dependent rows survived,
    run integrity/foreign-key checks inside the transaction, and restore
    enforcement afterwards.  Any failure rolls the migration back.
    """
    if migration.version <= current_schema_version(conn):
        return False
    rebuild_foreign_keys = migration.version in _REBUILD_MIGRATIONS
    if rebuild_foreign_keys:
        if conn.in_transaction:
            raise DatabaseError(
                "cannot apply rebuild migration %d inside an open transaction"
                % migration.version
            )
        _set_foreign_keys(conn, False)

    before_counts = (
        _table_counts(conn, _FK_DEPENDENT_TABLES) if rebuild_foreign_keys else None
    )
    try:
        conn.execute("BEGIN")
        for statement in migration.statements:
            stripped = statement.strip()
            if stripped.upper().startswith("INSERT INTO SCHEMA_MIGRATIONS"):
                conn.execute(stripped, (_now_iso(),))
            else:
                conn.execute(stripped)

        if rebuild_foreign_keys:
            after_counts = _table_counts(conn, _FK_DEPENDENT_TABLES)
            _assert_counts_unchanged(before_counts, after_counts, migration)
            _check_database_integrity(conn, "migration %d" % migration.version)
        conn.commit()
    except BaseException:
        conn.rollback()
        raise
    finally:
        if rebuild_foreign_keys:
            _set_foreign_keys(conn, True)

    if rebuild_foreign_keys:
        _check_database_integrity(conn, "post-migration %d" % migration.version)
    return True


def apply_migration(conn: sqlite3.Connection, migration: Migration) -> bool:
    """Apply one migration and record its version in the same transaction.

    Returns True when applied, False when already applied. On failure the
    transaction is rolled back and a DatabaseError is raised.
    """
    if migration.version <= current_schema_version(conn):
        return False
    try:
        return _apply_one(conn, migration)
    except BaseException as exc:
        raise DatabaseError(
            "migration %d (%s) failed" % (migration.version, migration.name)
        ) from exc


def initialize_database(
    path: str | Path,
    *,
    migrations: Iterable[Migration] | None = None,
) -> int:
    """Create or upgrade the database and return the resulting schema version."""
    migration_list = tuple(migrations) if migrations is not None else MIGRATIONS
    ordered = sorted(migration_list, key=lambda m: m.version)
    versions = [m.version for m in ordered]
    if len(set(versions)) != len(versions):
        raise DatabaseError("duplicate migration versions")

    conn = connect(path)
    try:
        _ensure_migration_table(conn)
        for migration in ordered:
            if migration.version <= current_schema_version(conn):
                continue
            try:
                _apply_one(conn, migration)
            except BaseException as exc:
                raise DatabaseError(
                    "migration %d (%s) failed" % (migration.version, migration.name)
                ) from exc
        if not _foreign_keys_enabled(conn):
            raise DatabaseError("foreign key enforcement is not enabled after initialization")
        _check_database_integrity(conn, "database initialization")
    finally:
        conn.close()

    conn = connect(path)
    try:
        return current_schema_version(conn)
    finally:
        conn.close()


# ---------------------------------------------------------------------------
# Initial schema (migration 1)
# ---------------------------------------------------------------------------

_INITIAL_SCHEMA: tuple[str, ...] = (
    """
    CREATE TABLE IF NOT EXISTS entities (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        canonical_name TEXT NOT NULL,
        description TEXT,
        created_at TEXT NOT NULL DEFAULT (datetime('now')),
        updated_at TEXT NOT NULL DEFAULT (datetime('now'))
    )
    """,
    "CREATE INDEX IF NOT EXISTS idx_entities_canonical_name ON entities (canonical_name)",
    """
    CREATE TABLE IF NOT EXISTS entity_identifiers (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        entity_id INTEGER NOT NULL REFERENCES entities (id) ON DELETE CASCADE,
        source TEXT NOT NULL,
        identifier TEXT NOT NULL,
        UNIQUE (source, identifier),
        UNIQUE (entity_id, source, identifier)
    )
    """,
    "CREATE INDEX IF NOT EXISTS idx_entity_identifiers_entity ON entity_identifiers (entity_id)",
    """
    CREATE TABLE IF NOT EXISTS entity_aliases (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        entity_id INTEGER NOT NULL REFERENCES entities (id) ON DELETE CASCADE,
        alias TEXT NOT NULL,
        UNIQUE (entity_id, alias)
    )
    """,
    "CREATE INDEX IF NOT EXISTS idx_entity_aliases_entity ON entity_aliases (entity_id)",
    """
    CREATE TABLE IF NOT EXISTS categories (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        name TEXT NOT NULL UNIQUE,
        description TEXT
    )
    """,
    """
    CREATE TABLE IF NOT EXISTS entity_categories (
        entity_id INTEGER NOT NULL REFERENCES entities (id) ON DELETE CASCADE,
        category_id INTEGER NOT NULL REFERENCES categories (id) ON DELETE CASCADE,
        PRIMARY KEY (entity_id, category_id)
    )
    """,
    "CREATE INDEX IF NOT EXISTS idx_entity_categories_category ON entity_categories (category_id)",
    """
    CREATE TABLE IF NOT EXISTS entity_relationships (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        from_entity_id INTEGER NOT NULL REFERENCES entities (id) ON DELETE CASCADE,
        to_entity_id INTEGER NOT NULL REFERENCES entities (id) ON DELETE CASCADE,
        relationship_type TEXT NOT NULL,
        created_at TEXT NOT NULL DEFAULT (datetime('now'))
    )
    """,
    "CREATE INDEX IF NOT EXISTS idx_entity_relationships_from ON entity_relationships (from_entity_id)",
    "CREATE INDEX IF NOT EXISTS idx_entity_relationships_to ON entity_relationships (to_entity_id)",
    """
    CREATE TABLE IF NOT EXISTS sources (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        name TEXT NOT NULL UNIQUE,
        kind TEXT,
        uri TEXT
    )
    """,
    """
    CREATE TABLE IF NOT EXISTS entity_sources (
        entity_id INTEGER NOT NULL REFERENCES entities (id) ON DELETE CASCADE,
        source_id INTEGER NOT NULL REFERENCES sources (id) ON DELETE CASCADE,
        PRIMARY KEY (entity_id, source_id)
    )
    """,
    "CREATE INDEX IF NOT EXISTS idx_entity_sources_source ON entity_sources (source_id)",
)

_COLLECTION_SCHEMA: tuple[str, ...] = (
    """
    CREATE TABLE IF NOT EXISTS collection_runs (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        collector TEXT NOT NULL,
        status TEXT NOT NULL DEFAULT 'pending',
        total INTEGER,
        progress INTEGER NOT NULL DEFAULT 0,
        error TEXT,
        checkpoint_state TEXT,
        started_at TEXT NOT NULL DEFAULT (datetime('now')),
        updated_at TEXT NOT NULL DEFAULT (datetime('now')),
        completed_at TEXT
    )
    """,
    "CREATE INDEX IF NOT EXISTS idx_collection_runs_status ON collection_runs (status)",
    """
    CREATE TABLE IF NOT EXISTS collection_items (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        run_id INTEGER NOT NULL REFERENCES collection_runs (id) ON DELETE CASCADE,
        item_key TEXT NOT NULL,
        status TEXT NOT NULL DEFAULT 'pending',
        error TEXT,
        entity_id INTEGER REFERENCES entities (id) ON DELETE SET NULL,
        created_at TEXT NOT NULL DEFAULT (datetime('now')),
        updated_at TEXT NOT NULL DEFAULT (datetime('now')),
        UNIQUE (run_id, item_key)
    )
    """,
    "CREATE INDEX IF NOT EXISTS idx_collection_items_run ON collection_items (run_id)",
    "CREATE INDEX IF NOT EXISTS idx_collection_items_status ON collection_items (status)",
    """
    CREATE TABLE IF NOT EXISTS collection_checkpoints (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        run_id INTEGER NOT NULL REFERENCES collection_runs (id) ON DELETE CASCADE,
        state TEXT NOT NULL,
        created_at TEXT NOT NULL DEFAULT (datetime('now'))
    )
    """,
    "CREATE INDEX IF NOT EXISTS idx_collection_checkpoints_run ON collection_checkpoints (run_id)",
)

_CANDIDATE_SCHEMA: tuple[str, ...] = (
    """
    CREATE TABLE IF NOT EXISTS answer_candidates (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        version_id INTEGER NOT NULL REFERENCES answer_set_versions (id) ON DELETE CASCADE,
        qid TEXT,
        label TEXT NOT NULL,
        normalized_label TEXT NOT NULL,
        description TEXT,
        sitelinks INTEGER,
        source_url TEXT,
        template_id TEXT,
        collection_run_id INTEGER REFERENCES collection_runs (id) ON DELETE SET NULL,
        status TEXT NOT NULL DEFAULT 'pending',
        review_note TEXT,
        accepted_answer_id INTEGER REFERENCES answers (id) ON DELETE SET NULL,
        decided_at TEXT,
        created_at TEXT NOT NULL DEFAULT (datetime('now'))
    )
    """,
    "CREATE INDEX IF NOT EXISTS idx_candidates_version ON answer_candidates (version_id)",
    "CREATE INDEX IF NOT EXISTS idx_candidates_status ON answer_candidates (status)",
    """
    CREATE TABLE IF NOT EXISTS candidate_aliases (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        candidate_id INTEGER NOT NULL REFERENCES answer_candidates (id) ON DELETE CASCADE,
        alias_text TEXT NOT NULL,
        normalized_alias TEXT NOT NULL
    )
    """,
    "CREATE INDEX IF NOT EXISTS idx_candidate_aliases_candidate ON candidate_aliases (candidate_id)",
    """
    CREATE TABLE IF NOT EXISTS candidate_sources (
        candidate_id INTEGER NOT NULL REFERENCES answer_candidates (id) ON DELETE CASCADE,
        source_id INTEGER NOT NULL REFERENCES sources (id) ON DELETE CASCADE,
        relation_type TEXT NOT NULL DEFAULT 'supports',
        notes TEXT,
        PRIMARY KEY (candidate_id, source_id, relation_type)
    )
    """,
    """
    CREATE TABLE IF NOT EXISTS candidate_review_history (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        candidate_id INTEGER NOT NULL REFERENCES answer_candidates (id) ON DELETE CASCADE,
        from_status TEXT NOT NULL,
        to_status TEXT NOT NULL,
        decided_at TEXT NOT NULL DEFAULT (datetime('now')),
        note TEXT,
        resulting_answer_id INTEGER REFERENCES answers (id) ON DELETE SET NULL
    )
    """,
    "CREATE INDEX IF NOT EXISTS idx_candidate_history_candidate ON candidate_review_history (candidate_id)",
)

_QUESTION_SCHEMA: tuple[str, ...] = (
    """
    CREATE TABLE IF NOT EXISTS questions (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        prompt TEXT NOT NULL,
        description TEXT,
        status TEXT NOT NULL DEFAULT 'draft',
        next_version_number INTEGER NOT NULL DEFAULT 1,
        created_at TEXT NOT NULL DEFAULT (datetime('now')),
        updated_at TEXT NOT NULL DEFAULT (datetime('now'))
    )
    """,
    """
    CREATE TABLE IF NOT EXISTS answer_set_versions (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        question_id INTEGER NOT NULL REFERENCES questions (id) ON DELETE CASCADE,
        version_number INTEGER NOT NULL,
        status TEXT NOT NULL DEFAULT 'draft',
        change_note TEXT,
        created_at TEXT NOT NULL DEFAULT (datetime('now')),
        updated_at TEXT NOT NULL DEFAULT (datetime('now')),
        UNIQUE (question_id, version_number)
    )
    """,
    "CREATE INDEX IF NOT EXISTS idx_versions_question ON answer_set_versions (question_id)",
    """
    CREATE TABLE IF NOT EXISTS answers (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        version_id INTEGER NOT NULL REFERENCES answer_set_versions (id) ON DELETE CASCADE,
        canonical_text TEXT NOT NULL,
        normalized_text TEXT NOT NULL,
        description TEXT,
        entity_id INTEGER REFERENCES entities (id) ON DELETE SET NULL,
        is_selected_gem INTEGER NOT NULL DEFAULT 0,
        sort_order INTEGER NOT NULL DEFAULT 0,
        created_at TEXT NOT NULL DEFAULT (datetime('now')),
        updated_at TEXT NOT NULL DEFAULT (datetime('now')),
        UNIQUE (version_id, normalized_text)
    )
    """,
    "CREATE INDEX IF NOT EXISTS idx_answers_version ON answers (version_id)",
    """
    CREATE TABLE IF NOT EXISTS answer_aliases (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        answer_id INTEGER NOT NULL REFERENCES answers (id) ON DELETE CASCADE,
        alias_text TEXT NOT NULL,
        normalized_alias TEXT NOT NULL,
        alias_type TEXT,
        created_at TEXT NOT NULL DEFAULT (datetime('now'))
    )
    """,
    "CREATE INDEX IF NOT EXISTS idx_aliases_answer ON answer_aliases (answer_id)",
    """
    CREATE TABLE IF NOT EXISTS answer_sources (
        answer_id INTEGER NOT NULL REFERENCES answers (id) ON DELETE CASCADE,
        source_id INTEGER NOT NULL REFERENCES sources (id) ON DELETE CASCADE,
        relation_type TEXT NOT NULL DEFAULT 'supports',
        notes TEXT,
        PRIMARY KEY (answer_id, source_id, relation_type)
    )
    """,
    "CREATE INDEX IF NOT EXISTS idx_answer_sources_source ON answer_sources (source_id)",
)

_OPPORTUNITY_SCHEMA: tuple[str, ...] = (
    """
    CREATE TABLE IF NOT EXISTS question_opportunities (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        suggested_prompt TEXT NOT NULL,
        subject TEXT NOT NULL,
        domain TEXT,
        discovery_method TEXT NOT NULL,
        source_name TEXT NOT NULL,
        source_ref TEXT,
        answer_strategy TEXT,
        inclusion_criteria TEXT,
        exclusion_criteria TEXT,
        expected_characteristics TEXT,
        evidence TEXT,
        answerability TEXT NOT NULL DEFAULT 'unknown',
        ambiguity TEXT,
        review_status TEXT NOT NULL DEFAULT 'pending',
        discovered_at TEXT NOT NULL DEFAULT (datetime('now'))
    )
    """,
    "CREATE INDEX IF NOT EXISTS idx_opportunities_status ON question_opportunities (review_status)",
    "CREATE INDEX IF NOT EXISTS idx_opportunities_subject ON question_opportunities (subject)",
)

_VERIFICATION_SCHEMA: tuple[str, ...] = (
    """
    CREATE TABLE IF NOT EXISTS candidate_evidence (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        candidate_id INTEGER NOT NULL REFERENCES answer_candidates (id) ON DELETE CASCADE,
        source_id INTEGER REFERENCES sources (id) ON DELETE SET NULL,
        source_url TEXT,
        source_title TEXT,
        claim TEXT NOT NULL,
        excerpt TEXT,
        evidence_type TEXT NOT NULL DEFAULT 'supports',
        retrieved_at TEXT NOT NULL DEFAULT (datetime('now')),
        published_at TEXT,
        independence_group TEXT,
        assessment TEXT
    )
    """,
    "CREATE INDEX IF NOT EXISTS idx_evidence_candidate ON candidate_evidence (candidate_id)",
    """
    CREATE TABLE IF NOT EXISTS verification_results (
        candidate_id INTEGER PRIMARY KEY REFERENCES answer_candidates (id) ON DELETE CASCADE,
        outcome TEXT NOT NULL,
        explanation TEXT NOT NULL,
        evaluated_at TEXT NOT NULL DEFAULT (datetime('now'))
    )
    """,
)

_REVIEW_SCHEMA: tuple[str, ...] = (
    """
    CREATE TABLE IF NOT EXISTS review_decisions (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        target_type TEXT NOT NULL,
        target_id INTEGER NOT NULL,
        decision TEXT NOT NULL,
        reviewer TEXT,
        reason TEXT,
        previous_status TEXT,
        resulting_status TEXT,
        decided_at TEXT NOT NULL DEFAULT (datetime('now'))
    )
    """,
    "CREATE INDEX IF NOT EXISTS idx_review_decisions_target ON review_decisions (target_type, target_id)",
)

_QUALITY_SCHEMA: tuple[str, ...] = (
    """
    CREATE TABLE IF NOT EXISTS answer_set_scope (
        version_id INTEGER PRIMARY KEY REFERENCES answer_set_versions (id) ON DELETE CASCADE,
        inclusion_criteria TEXT,
        exclusion_criteria TEXT,
        scope_limitations TEXT,
        known_edge_cases TEXT,
        semantic_notes TEXT
    )
    """,
    """
    CREATE TABLE IF NOT EXISTS answer_set_releases (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        version_id INTEGER NOT NULL REFERENCES answer_set_versions (id) ON DELETE CASCADE,
        release_tag TEXT NOT NULL,
        content_checksum TEXT NOT NULL,
        released_at TEXT NOT NULL DEFAULT (datetime('now')),
        withdrawn_at TEXT,
        restored_from INTEGER REFERENCES answer_set_releases (id)
    )
    """,
    "CREATE INDEX IF NOT EXISTS idx_releases_version ON answer_set_releases (version_id)",
)

_SOURCE_PIPELINE_SCHEMA: tuple[str, ...] = (
    """
    CREATE TABLE IF NOT EXISTS source_candidates (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        run_id INTEGER NOT NULL REFERENCES collection_runs (id) ON DELETE CASCADE,
        source_name TEXT NOT NULL,
        source_ref TEXT,
        source_type TEXT,
        status TEXT NOT NULL DEFAULT 'discovered',
        evaluation_notes TEXT,
        snapshot_path TEXT,
        checksum TEXT,
        acquired_at TEXT,
        created_at TEXT NOT NULL DEFAULT (datetime('now'))
    )
    """,
    "CREATE INDEX IF NOT EXISTS idx_source_candidates_run ON source_candidates (run_id)",
    "CREATE INDEX IF NOT EXISTS idx_source_candidates_status ON source_candidates (status)",
)

_COLLECTION_IDENTITY_SCHEMA: tuple[str, ...] = (
    """
    CREATE TABLE IF NOT EXISTS collections (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        name TEXT NOT NULL,
        family TEXT NOT NULL CHECK (family IN ('fixed','slowly_changing','annual','continuous')),
        description TEXT,
        source_question_id INTEGER,
        created_at TEXT NOT NULL DEFAULT (datetime('now')),
        updated_at TEXT NOT NULL DEFAULT (datetime('now'))
    )
    """,
    "CREATE UNIQUE INDEX IF NOT EXISTS idx_collections_source_question ON collections (source_question_id) WHERE source_question_id IS NOT NULL",
    """
    CREATE TABLE IF NOT EXISTS editions (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        collection_id INTEGER NOT NULL REFERENCES collections (id),
        edition_key TEXT NOT NULL,
        edition_type TEXT NOT NULL CHECK (edition_type IN ('annual_event','cumulative_snapshot','dated_snapshot','current')),
        reference_date TEXT,
        period_start TEXT,
        period_end TEXT,
        predecessor_edition_id INTEGER REFERENCES editions (id),
        created_at TEXT NOT NULL DEFAULT (datetime('now')),
        UNIQUE (collection_id, edition_key)
    )
    """,
    "CREATE INDEX IF NOT EXISTS idx_editions_collection ON editions (collection_id)",
    "CREATE INDEX IF NOT EXISTS idx_editions_predecessor ON editions (predecessor_edition_id)",
    "ALTER TABLE questions ADD COLUMN collection_id INTEGER REFERENCES collections (id)",
    "CREATE INDEX IF NOT EXISTS idx_questions_collection ON questions (collection_id)",
    "ALTER TABLE answer_set_versions ADD COLUMN edition_id INTEGER REFERENCES editions (id)",
    "ALTER TABLE answer_set_versions ADD COLUMN collection_id INTEGER",
    "CREATE INDEX IF NOT EXISTS idx_versions_edition ON answer_set_versions (edition_id)",
    "CREATE INDEX IF NOT EXISTS idx_versions_collection ON answer_set_versions (collection_id)",
    """
    CREATE TABLE answer_set_versions_v12_new (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        question_id INTEGER NOT NULL REFERENCES questions (id) ON DELETE CASCADE,
        version_number INTEGER NOT NULL,
        status TEXT NOT NULL DEFAULT 'draft',
        change_note TEXT,
        created_at TEXT NOT NULL DEFAULT (datetime('now')),
        updated_at TEXT NOT NULL DEFAULT (datetime('now')),
        edition_id INTEGER REFERENCES editions (id),
        collection_id INTEGER REFERENCES collections (id),
        UNIQUE (question_id, version_number)
    )
    """,
    """
    INSERT INTO answer_set_versions_v12_new
    (id, question_id, version_number, status, change_note, created_at, updated_at, edition_id, collection_id)
    SELECT id, question_id, version_number, status, change_note, created_at, updated_at, edition_id, collection_id
    FROM answer_set_versions
    """,
    "DROP TABLE answer_set_versions",
    "ALTER TABLE answer_set_versions_v12_new RENAME TO answer_set_versions",
    "CREATE INDEX IF NOT EXISTS idx_versions_question ON answer_set_versions (question_id)",
    "CREATE INDEX IF NOT EXISTS idx_versions_edition ON answer_set_versions (edition_id)",
    "CREATE INDEX IF NOT EXISTS idx_versions_collection ON answer_set_versions (collection_id)",
    "ALTER TABLE answer_set_releases ADD COLUMN parent_release_id INTEGER REFERENCES answer_set_releases (id)",
    "ALTER TABLE answer_set_releases ADD COLUMN release_type TEXT CHECK (release_type IN ('successor','correction','new_edition','restoration'))",
    "CREATE INDEX IF NOT EXISTS idx_releases_parent ON answer_set_releases (parent_release_id)",
    # triggers: version collection integrity (insert + update)
    """
    CREATE TRIGGER IF NOT EXISTS trg_version_collection_insert
    BEFORE INSERT ON answer_set_versions
    BEGIN
        SELECT CASE
            WHEN NEW.collection_id IS NULL AND NEW.edition_id IS NOT NULL
                THEN RAISE(ABORT, 'partial: collection_id required')
            WHEN NEW.collection_id IS NOT NULL AND NEW.edition_id IS NULL
                THEN RAISE(ABORT, 'partial: edition_id required')
            WHEN NEW.collection_id IS NOT NULL AND
                 (SELECT collection_id FROM questions WHERE id = NEW.question_id) IS NULL
                THEN RAISE(ABORT, 'assigned version requires assigned question')
            WHEN NEW.collection_id IS NOT NULL AND
                 (SELECT collection_id FROM questions WHERE id = NEW.question_id) != NEW.collection_id
                THEN RAISE(ABORT, 'question collection mismatch')
            WHEN NEW.collection_id IS NOT NULL AND NEW.edition_id IS NOT NULL AND
                 (SELECT collection_id FROM editions WHERE id = NEW.edition_id) IS NULL
                THEN RAISE(ABORT, 'invalid edition reference')
            WHEN NEW.collection_id IS NOT NULL AND NEW.edition_id IS NOT NULL AND
                 (SELECT collection_id FROM editions WHERE id = NEW.edition_id) != NEW.collection_id
                THEN RAISE(ABORT, 'edition collection mismatch')
        END;
    END
    """,
    """
    CREATE TRIGGER IF NOT EXISTS trg_version_collection_update
    BEFORE UPDATE OF question_id, edition_id, collection_id ON answer_set_versions
    BEGIN
        SELECT CASE
            WHEN (OLD.collection_id IS NOT NULL OR OLD.edition_id IS NOT NULL)
                 AND (NEW.collection_id IS NULL OR NEW.edition_id IS NULL)
                THEN RAISE(ABORT, 'assigned version cannot be cleared')
            WHEN NEW.collection_id IS NULL AND NEW.edition_id IS NOT NULL
                THEN RAISE(ABORT, 'partial: collection_id required')
            WHEN NEW.collection_id IS NOT NULL AND NEW.edition_id IS NULL
                THEN RAISE(ABORT, 'partial: edition_id required')
            WHEN NEW.collection_id IS NOT NULL AND
                 (SELECT collection_id FROM questions WHERE id = NEW.question_id) IS NULL
                THEN RAISE(ABORT, 'assigned version requires assigned question')
            WHEN NEW.collection_id IS NOT NULL AND
                 (SELECT collection_id FROM questions WHERE id = NEW.question_id) != NEW.collection_id
                THEN RAISE(ABORT, 'question collection mismatch')
            WHEN NEW.collection_id IS NOT NULL AND NEW.edition_id IS NOT NULL AND
                 (SELECT collection_id FROM editions WHERE id = NEW.edition_id) IS NULL
                THEN RAISE(ABORT, 'invalid edition reference')
            WHEN NEW.collection_id IS NOT NULL AND NEW.edition_id IS NOT NULL AND
                 (SELECT collection_id FROM editions WHERE id = NEW.edition_id) != NEW.collection_id
                THEN RAISE(ABORT, 'edition collection mismatch')
        END;
    END
    """,
    # reassignment guards
    """
    CREATE TRIGGER IF NOT EXISTS trg_question_collection_update
    BEFORE UPDATE OF collection_id ON questions
    WHEN OLD.collection_id IS NOT NULL AND NEW.collection_id IS NOT NULL AND NEW.collection_id != OLD.collection_id
    BEGIN
        SELECT CASE
            WHEN EXISTS (SELECT 1 FROM answer_set_versions WHERE question_id = NEW.id)
                THEN RAISE(ABORT, 'cannot reassign: versions exist')
        END;
    END
    """,
    """
    CREATE TRIGGER IF NOT EXISTS trg_question_collection_nullify
    BEFORE UPDATE OF collection_id ON questions
    WHEN OLD.collection_id IS NOT NULL AND NEW.collection_id IS NULL
    BEGIN
        SELECT CASE
            WHEN EXISTS (SELECT 1 FROM answer_set_versions WHERE question_id = NEW.id)
                THEN RAISE(ABORT, 'cannot nullify: versions exist')
        END;
    END
    """,
    """
    CREATE TRIGGER IF NOT EXISTS trg_edition_collection_update
    BEFORE UPDATE OF collection_id ON editions
    WHEN OLD.collection_id IS NOT NULL AND NEW.collection_id IS NOT NULL AND NEW.collection_id != OLD.collection_id
    BEGIN
        SELECT CASE
            WHEN EXISTS (SELECT 1 FROM answer_set_versions WHERE edition_id = NEW.id)
                THEN RAISE(ABORT, 'cannot reassign: versions exist')
            WHEN EXISTS (SELECT 1 FROM editions WHERE predecessor_edition_id = NEW.id)
                THEN RAISE(ABORT, 'cannot reassign: has successors')
            WHEN NEW.predecessor_edition_id IS NOT NULL
                THEN RAISE(ABORT, 'cannot reassign: has predecessor')
        END;
    END
    """,
    """
    CREATE TRIGGER IF NOT EXISTS trg_edition_collection_nullify
    BEFORE UPDATE OF collection_id ON editions
    WHEN OLD.collection_id IS NOT NULL AND NEW.collection_id IS NULL
    BEGIN
        SELECT CASE
            WHEN EXISTS (SELECT 1 FROM answer_set_versions WHERE edition_id = NEW.id)
                THEN RAISE(ABORT, 'cannot nullify: versions exist')
            WHEN EXISTS (SELECT 1 FROM editions WHERE predecessor_edition_id = NEW.id)
                THEN RAISE(ABORT, 'cannot nullify: has successors')
        END;
    END
    """,
    # edition predecessor triggers
    """
    CREATE TRIGGER IF NOT EXISTS trg_edition_predecessor_insert
    BEFORE INSERT ON editions
    WHEN NEW.predecessor_edition_id IS NOT NULL
    BEGIN
        SELECT CASE
            WHEN NEW.predecessor_edition_id = NEW.id
                THEN RAISE(ABORT, 'self-reference not allowed')
            WHEN (SELECT collection_id FROM editions WHERE id = NEW.predecessor_edition_id) IS NULL
                THEN RAISE(ABORT, 'predecessor not found')
            WHEN (SELECT collection_id FROM editions WHERE id = NEW.predecessor_edition_id) != NEW.collection_id
                THEN RAISE(ABORT, 'predecessor must be in same collection')
        END;
    END
    """,
    """
    CREATE TRIGGER IF NOT EXISTS trg_edition_predecessor_update
    BEFORE UPDATE OF predecessor_edition_id, collection_id ON editions
    WHEN NEW.predecessor_edition_id IS NOT NULL
    BEGIN
        SELECT CASE
            WHEN NEW.predecessor_edition_id = NEW.id
                THEN RAISE(ABORT, 'self-reference not allowed')
            WHEN (SELECT collection_id FROM editions WHERE id = NEW.predecessor_edition_id) IS NULL
                THEN RAISE(ABORT, 'predecessor not found')
            WHEN (SELECT collection_id FROM editions WHERE id = NEW.predecessor_edition_id) != NEW.collection_id
                THEN RAISE(ABORT, 'predecessor must be in same collection')
        END;
    END
    """,
    # release self-reference triggers
    """
    CREATE TRIGGER IF NOT EXISTS trg_release_self_reference_insert
    BEFORE INSERT ON answer_set_releases
    WHEN NEW.parent_release_id IS NOT NULL
    BEGIN
        SELECT CASE
            WHEN NEW.parent_release_id = NEW.id
                THEN RAISE(ABORT, 'self-reference not allowed')
        END;
    END
    """,
    """
    CREATE TRIGGER IF NOT EXISTS trg_release_self_reference_update
    BEFORE UPDATE OF parent_release_id ON answer_set_releases
    WHEN NEW.parent_release_id IS NOT NULL
    BEGIN
        SELECT CASE
            WHEN NEW.parent_release_id = NEW.id
                THEN RAISE(ABORT, 'self-reference not allowed')
        END;
    END
    """,
)

_GEM_SCHEMA: tuple[str, ...] = (
    """
    CREATE TABLE IF NOT EXISTS gem_selections (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        version_id INTEGER NOT NULL REFERENCES answer_set_versions (id) ON DELETE CASCADE,
        answer_id INTEGER NOT NULL REFERENCES answers (id) ON DELETE CASCADE,
        method TEXT NOT NULL,
        rationale TEXT,
        policy_version TEXT NOT NULL DEFAULT '1',
        selected_at TEXT NOT NULL DEFAULT (datetime('now'))
    )
    """,
    "CREATE INDEX IF NOT EXISTS idx_gem_selections_version ON gem_selections (version_id)",
)

_RARITY_SCHEMA: tuple[str, ...] = (
    "ALTER TABLE answers ADD COLUMN sitelinks INTEGER",
    """
    CREATE TABLE IF NOT EXISTS answer_rarity (
        answer_id INTEGER PRIMARY KEY REFERENCES answers (id) ON DELETE CASCADE,
        scoring_method TEXT NOT NULL,
        tier_level INTEGER NOT NULL,
        tier_name TEXT NOT NULL,
        pct REAL NOT NULL,
        rank INTEGER NOT NULL,
        total INTEGER NOT NULL,
        scored_at TEXT NOT NULL DEFAULT (datetime('now')),
        scoring_version TEXT NOT NULL DEFAULT '1'
    )
    """,
    "CREATE INDEX IF NOT EXISTS idx_answer_rarity_method ON answer_rarity (scoring_method)",
)

_VERSION_INTEGRITY_SCHEMA: tuple[str, ...] = (
    """
    UPDATE questions
    SET next_version_number = MAX(
        COALESCE(next_version_number, 1),
        COALESCE(
            (SELECT MAX(version_number) FROM answer_set_versions
             WHERE question_id = questions.id),
            0
        ) + 1
    )
    """,
    """
    CREATE TRIGGER IF NOT EXISTS trg_assigned_question_version_insert
    BEFORE INSERT ON answer_set_versions
    WHEN NEW.collection_id IS NULL
     AND NEW.edition_id IS NULL
     AND (SELECT collection_id FROM questions WHERE id = NEW.question_id) IS NOT NULL
    BEGIN
        SELECT RAISE(ABORT, 'assigned question requires assigned version');
    END
    """,
    """
    CREATE TRIGGER IF NOT EXISTS trg_assigned_question_version_update
    BEFORE UPDATE OF question_id, collection_id, edition_id ON answer_set_versions
    WHEN NEW.collection_id IS NULL
     AND NEW.edition_id IS NULL
     AND (SELECT collection_id FROM questions WHERE id = NEW.question_id) IS NOT NULL
    BEGIN
        SELECT RAISE(ABORT, 'assigned question requires assigned version');
    END
    """,
)

MIGRATIONS: tuple[Migration, ...] = (
    Migration(
        version=1,
        name="initial_schema",
        statements=_INITIAL_SCHEMA + (
            "INSERT INTO schema_migrations (version, name, applied_at) VALUES (1, 'initial_schema', ?)",
        ),
    ),
    Migration(
        version=2,
        name="collection_infrastructure",
        statements=_COLLECTION_SCHEMA + (
            "INSERT INTO schema_migrations (version, name, applied_at) VALUES (2, 'collection_infrastructure', ?)",
        ),
    ),
    Migration(
        version=3,
        name="question_answer_sets",
        statements=_QUESTION_SCHEMA + (
            "INSERT INTO schema_migrations (version, name, applied_at) VALUES (3, 'question_answer_sets', ?)",
        ),
    ),
    Migration(
        version=4,
        name="candidate_review",
        statements=_CANDIDATE_SCHEMA + (
            "INSERT INTO schema_migrations (version, name, applied_at) VALUES (4, 'candidate_review', ?)",
        ),
    ),
    Migration(
        version=5,
        name="rarity_scoring",
        statements=_RARITY_SCHEMA + (
            "INSERT INTO schema_migrations (version, name, applied_at) VALUES (5, 'rarity_scoring', ?)",
        ),
    ),
    Migration(
        version=6,
        name="gem_selection",
        statements=_GEM_SCHEMA + (
            "INSERT INTO schema_migrations (version, name, applied_at) VALUES (6, 'gem_selection', ?)",
        ),
    ),
    Migration(
        version=7,
        name="question_opportunities",
        statements=_OPPORTUNITY_SCHEMA + (
            "INSERT INTO schema_migrations (version, name, applied_at) VALUES (7, 'question_opportunities', ?)",
        ),
    ),
    Migration(
        version=8,
        name="verification",
        statements=_VERIFICATION_SCHEMA + (
            "INSERT INTO schema_migrations (version, name, applied_at) VALUES (8, 'verification', ?)",
        ),
    ),
    Migration(
        version=9,
        name="review_management",
        statements=_REVIEW_SCHEMA + (
            "INSERT INTO schema_migrations (version, name, applied_at) VALUES (9, 'review_management', ?)",
        ),
    ),
    Migration(
        version=10,
        name="quality_release",
        statements=_QUALITY_SCHEMA + (
            "INSERT INTO schema_migrations (version, name, applied_at) VALUES (10, 'quality_release', ?)",
        ),
    ),
    Migration(
        version=11,
        name="source_pipeline",
        statements=_SOURCE_PIPELINE_SCHEMA + (
            "INSERT INTO schema_migrations (version, name, applied_at) VALUES (11, 'source_pipeline', ?)",
        ),
    ),
    Migration(
        version=12,
        name="collection_edition_identity",
        statements=_COLLECTION_IDENTITY_SCHEMA + (
            "INSERT INTO schema_migrations (version, name, applied_at) VALUES (12, 'collection_edition_identity', ?)",
        ),
    ),
    Migration(
        version=13,
        name="collection_identity_integrity_correction",
        statements=(
            "DROP TRIGGER IF EXISTS trg_question_collection_update",
            "DROP TRIGGER IF EXISTS trg_question_collection_nullify",
            "DROP TRIGGER IF EXISTS trg_edition_collection_update",
            "DROP TRIGGER IF EXISTS trg_edition_collection_nullify",
            """
            CREATE TABLE answer_set_versions_v13_new (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                question_id INTEGER NOT NULL REFERENCES questions (id) ON DELETE CASCADE,
                version_number INTEGER NOT NULL,
                status TEXT NOT NULL DEFAULT 'draft',
                change_note TEXT,
                created_at TEXT NOT NULL DEFAULT (datetime('now')),
                updated_at TEXT NOT NULL DEFAULT (datetime('now')),
                edition_id INTEGER REFERENCES editions (id),
                collection_id INTEGER REFERENCES collections (id),
                UNIQUE (question_id, version_number)
            )
            """,
            """
            INSERT INTO answer_set_versions_v13_new
            (id, question_id, version_number, status, change_note, created_at, updated_at, edition_id, collection_id)
            SELECT id, question_id, version_number, status, change_note, created_at, updated_at, edition_id, collection_id
            FROM answer_set_versions
            """,
            "DROP TABLE answer_set_versions",
            "ALTER TABLE answer_set_versions_v13_new RENAME TO answer_set_versions",
            "CREATE INDEX IF NOT EXISTS idx_versions_question ON answer_set_versions (question_id)",
            "CREATE INDEX IF NOT EXISTS idx_versions_edition ON answer_set_versions (edition_id)",
            "CREATE INDEX IF NOT EXISTS idx_versions_collection ON answer_set_versions (collection_id)",
            """
            CREATE TRIGGER trg_version_collection_insert
            BEFORE INSERT ON answer_set_versions
            BEGIN
                SELECT CASE
                    WHEN NEW.collection_id IS NULL AND NEW.edition_id IS NOT NULL
                        THEN RAISE(ABORT, 'partial: collection_id required')
                    WHEN NEW.collection_id IS NOT NULL AND NEW.edition_id IS NULL
                        THEN RAISE(ABORT, 'partial: edition_id required')
                    WHEN NEW.collection_id IS NOT NULL AND
                         (SELECT collection_id FROM questions WHERE id = NEW.question_id) IS NULL
                        THEN RAISE(ABORT, 'assigned version requires assigned question')
                    WHEN NEW.collection_id IS NOT NULL AND
                         (SELECT collection_id FROM questions WHERE id = NEW.question_id) != NEW.collection_id
                        THEN RAISE(ABORT, 'question collection mismatch')
                    WHEN NEW.collection_id IS NOT NULL AND NEW.edition_id IS NOT NULL AND
                         (SELECT collection_id FROM editions WHERE id = NEW.edition_id) IS NULL
                        THEN RAISE(ABORT, 'invalid edition reference')
                    WHEN NEW.collection_id IS NOT NULL AND NEW.edition_id IS NOT NULL AND
                         (SELECT collection_id FROM editions WHERE id = NEW.edition_id) != NEW.collection_id
                        THEN RAISE(ABORT, 'edition collection mismatch')
                END;
            END
            """,
            """
            CREATE TRIGGER trg_version_collection_update
            BEFORE UPDATE OF question_id, edition_id, collection_id ON answer_set_versions
            BEGIN
                SELECT CASE
                    WHEN (OLD.collection_id IS NOT NULL OR OLD.edition_id IS NOT NULL)
                         AND (NEW.collection_id IS NULL OR NEW.edition_id IS NULL)
                        THEN RAISE(ABORT, 'assigned version cannot be cleared')
                    WHEN NEW.collection_id IS NULL AND NEW.edition_id IS NOT NULL
                        THEN RAISE(ABORT, 'partial: collection_id required')
                    WHEN NEW.collection_id IS NOT NULL AND NEW.edition_id IS NULL
                        THEN RAISE(ABORT, 'partial: edition_id required')
                    WHEN NEW.collection_id IS NOT NULL AND
                         (SELECT collection_id FROM questions WHERE id = NEW.question_id) IS NULL
                        THEN RAISE(ABORT, 'assigned version requires assigned question')
                    WHEN NEW.collection_id IS NOT NULL AND
                         (SELECT collection_id FROM questions WHERE id = NEW.question_id) != NEW.collection_id
                        THEN RAISE(ABORT, 'question collection mismatch')
                    WHEN NEW.collection_id IS NOT NULL AND NEW.edition_id IS NOT NULL AND
                         (SELECT collection_id FROM editions WHERE id = NEW.edition_id) IS NULL
                        THEN RAISE(ABORT, 'invalid edition reference')
                    WHEN NEW.collection_id IS NOT NULL AND NEW.edition_id IS NOT NULL AND
                         (SELECT collection_id FROM editions WHERE id = NEW.edition_id) != NEW.collection_id
                        THEN RAISE(ABORT, 'edition collection mismatch')
                END;
            END
            """,
            """
            CREATE TRIGGER trg_question_collection_update
            BEFORE UPDATE OF collection_id ON questions
            WHEN OLD.collection_id IS NOT NULL AND NEW.collection_id IS NOT NULL AND NEW.collection_id != OLD.collection_id
            BEGIN
                SELECT CASE
                    WHEN EXISTS (SELECT 1 FROM answer_set_versions WHERE question_id = NEW.id)
                        THEN RAISE(ABORT, 'cannot reassign: versions exist')
                END;
            END
            """,
            """
            CREATE TRIGGER trg_question_collection_nullify
            BEFORE UPDATE OF collection_id ON questions
            WHEN OLD.collection_id IS NOT NULL AND NEW.collection_id IS NULL
            BEGIN
                SELECT CASE
                    WHEN EXISTS (SELECT 1 FROM answer_set_versions WHERE question_id = NEW.id)
                        THEN RAISE(ABORT, 'cannot nullify: versions exist')
                END;
            END
            """,
            """
            CREATE TRIGGER trg_edition_collection_update
            BEFORE UPDATE OF collection_id ON editions
            WHEN OLD.collection_id IS NOT NULL AND NEW.collection_id IS NOT NULL AND NEW.collection_id != OLD.collection_id
            BEGIN
                SELECT CASE
                    WHEN EXISTS (SELECT 1 FROM answer_set_versions WHERE edition_id = NEW.id)
                        THEN RAISE(ABORT, 'cannot reassign: versions exist')
                    WHEN EXISTS (SELECT 1 FROM editions WHERE predecessor_edition_id = NEW.id)
                        THEN RAISE(ABORT, 'cannot reassign: has successors')
                    WHEN NEW.predecessor_edition_id IS NOT NULL
                        THEN RAISE(ABORT, 'cannot reassign: has predecessor')
                END;
            END
            """,
            """
            CREATE TRIGGER trg_edition_collection_nullify
            BEFORE UPDATE OF collection_id ON editions
            WHEN OLD.collection_id IS NOT NULL AND NEW.collection_id IS NULL
            BEGIN
                SELECT CASE
                    WHEN EXISTS (SELECT 1 FROM answer_set_versions WHERE edition_id = NEW.id)
                        THEN RAISE(ABORT, 'cannot nullify: versions exist')
                    WHEN EXISTS (SELECT 1 FROM editions WHERE predecessor_edition_id = NEW.id)
                        THEN RAISE(ABORT, 'cannot nullify: has successors')
                END;
            END
            """,
            "INSERT INTO schema_migrations (version, name, applied_at) VALUES (13, 'collection_identity_integrity_correction', ?)",
        ),
    ),
    Migration(
        version=14,
        name="version_collection_integrity_repair",
        statements=_VERSION_INTEGRITY_SCHEMA + (
            "INSERT INTO schema_migrations (version, name, applied_at) VALUES (14, 'version_collection_integrity_repair', ?)",
        ),
    ),
)

def _unique_backup_path(backup_dir, base_name):
    backup_dir.mkdir(parents=True, exist_ok=True)
    from datetime import datetime, timezone
    stamp = datetime.now(timezone.utc).strftime("%Y%m%d_%H%M%S")
    candidate = backup_dir / ("%s.backup.%s.sqlite" % (base_name, stamp))
    counter = 1
    while candidate.exists():
        candidate = backup_dir / ("%s.backup.%s_%d.sqlite" % (base_name, stamp, counter))
        counter += 1
    return candidate


def upgrade_database(path, backup_dir=None):
    from pathlib import Path
    db_path = Path(path)
    if backup_dir is None:
        backup_dir = DATABASE_DIR / "backups"
    else:
        backup_dir = Path(backup_dir)
    report = {"path": str(db_path)}

    conn = connect(db_path)
    try:
        try:
            integrity = conn.execute("PRAGMA integrity_check").fetchone()[0]
            fk_violations = conn.execute("PRAGMA foreign_key_check").fetchall()
            current = current_schema_version(conn)
        except sqlite3.DatabaseError as exc:
            return {**report, "ok": False, "error": "database error: %s" % exc}
        report["pre_version"] = current
        report["pre_integrity"] = integrity
        report["pre_fk_violations"] = len(fk_violations)
        report["pre_counts"] = _table_counts(conn, _CORE_ROW_COUNT_TABLES)
        if integrity != "ok":
            return {**report, "ok": False, "error": "integrity check failed: %s" % integrity}
        if fk_violations:
            return {**report, "ok": False, "error": "foreign key violations present"}
        pending = [m for m in MIGRATIONS if m.version > current]
        if not pending:
            report["ok"] = True
            report["upgraded"] = False
            report["message"] = "no pending migrations"
            report["post_version"] = current
            return report
        backup_path = _unique_backup_path(backup_dir, db_path.stem)
        backup_conn = sqlite3.connect(str(backup_path))
        try:
            conn.backup(backup_conn)
            backup_conn.commit()
        finally:
            backup_conn.close()
        bconn = connect(backup_path)
        try:
            b_integrity = bconn.execute("PRAGMA integrity_check").fetchone()[0]
            b_fk = bconn.execute("PRAGMA foreign_key_check").fetchall()
            b_version = current_schema_version(bconn)
        finally:
            bconn.close()
        if b_integrity != "ok":
            return {**report, "ok": False, "error": "backup integrity check failed", "backup_path": str(backup_path)}
        if b_fk:
            return {**report, "ok": False, "error": "backup foreign key violations", "backup_path": str(backup_path)}
        if b_version != current:
            return {**report, "ok": False, "error": "backup version mismatch", "backup_path": str(backup_path)}
        report["backup_path"] = str(backup_path)
        report["backup_validated"] = True
    finally:
        conn.close()

    try:
        new_version = initialize_database(db_path, migrations=pending)
    except Exception as exc:
        c2 = connect(db_path)
        try:
            last = current_schema_version(c2)
            integrity2 = c2.execute("PRAGMA integrity_check").fetchone()[0]
            fk2 = c2.execute("PRAGMA foreign_key_check").fetchall()
        finally:
            c2.close()
        return {
            **report,
            "ok": False,
            "error": str(exc),
            "last_applied_version": last,
            "post_integrity": integrity2,
            "post_fk_violations": len(fk2),
        }
    c3 = connect(db_path)
    try:
        post_integrity = c3.execute("PRAGMA integrity_check").fetchone()[0]
        post_fk = c3.execute("PRAGMA foreign_key_check").fetchall()
        final_version = current_schema_version(c3)
        post_counts = _table_counts(c3, _CORE_ROW_COUNT_TABLES)
    finally:
        c3.close()
    report["ok"] = True
    report["upgraded"] = final_version != report["pre_version"]
    report["post_version"] = final_version
    report["migrations_applied"] = [m.version for m in pending if m.version <= final_version]
    report["post_integrity"] = post_integrity
    report["post_fk_violations"] = len(post_fk)
    report["post_counts"] = post_counts
    report["row_counts_preserved"] = all(
        old is None or post_counts.get(table) == old
        for table, old in report["pre_counts"].items()
    )
    if not report["row_counts_preserved"]:
        return {
            **report,
            "ok": False,
            "error": "core row counts changed during upgrade",
        }
    return report
