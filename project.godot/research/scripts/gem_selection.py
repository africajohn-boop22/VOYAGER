"""Gem selection and curation for VOYAGER (R4.7)."""
from __future__ import annotations

import sqlite3
from datetime import datetime, timezone
from typing import Any, Optional

from questions import (  # noqa: E402
    get_answer,
    get_version,
    _version_status,
    VersionImmutableError,
)
from rarity import get_rarity  # noqa: E402


class GemError(Exception):
    """Base error for gem selection failures."""


class GemConflictError(GemError):
    """Raised when a selection cannot be made safely."""


def _now_iso() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def select_gem(conn, version_id: int, answer_id: int, *, method: str = "manual", rationale: Optional[str] = None, policy_version: str = "1") -> int:
    v = get_version(conn, version_id)
    if v is None:
        raise ValueError("version %d does not exist" % version_id)
    if v["status"] in ("approved", "archived"):
        raise VersionImmutableError("version %d is not editable" % version_id)
    ans = get_answer(conn, answer_id)
    if ans is None or ans["version_id"] != version_id:
        raise ValueError("answer %d does not belong to version %d" % (answer_id, version_id))
    # clear existing gem in version
    conn.execute("UPDATE answers SET is_selected_gem = 0 WHERE version_id = ?", (version_id,))
    conn.execute("UPDATE answers SET is_selected_gem = 1 WHERE id = ?", (answer_id,))
    conn.execute(
        "INSERT INTO gem_selections (version_id, answer_id, method, rationale, policy_version) VALUES (?, ?, ?, ?, ?)",
        (version_id, answer_id, method, rationale, policy_version),
    )
    return answer_id


def deselect_gem(conn, version_id: int) -> bool:
    v = get_version(conn, version_id)
    if v is None:
        raise ValueError("version %d does not exist" % version_id)
    if v["status"] in ("approved", "archived"):
        raise VersionImmutableError("version %d is not editable" % version_id)
    conn.execute("UPDATE answers SET is_selected_gem = 0 WHERE version_id = ?", (version_id,))
    return True


def list_gems(conn, version_id: int) -> list[dict[str, Any]]:
    rows = conn.execute(
        "SELECT id, version_id, canonical_text, is_selected_gem, sort_order FROM answers WHERE version_id = ? AND is_selected_gem = 1",
        (version_id,),
    ).fetchall()
    return [{k: r[k] for k in r.keys()} for r in rows]


def preview_auto_select(conn, version_id: int, policy: str = "rarest") -> Optional[int]:
    """Return candidate answer id without writing."""
    v = get_version(conn, version_id)
    if v is None:
        raise ValueError("version %d does not exist" % version_id)
    answers = conn.execute(
        "SELECT id FROM answers WHERE version_id = ?", (version_id,)
    ).fetchall()
    if not answers:
        return None
    # build candidates with rarity
    scored = []
    for a in answers:
        aid = a["id"]
        r = get_rarity(conn, aid)
        if r is None:
            continue
        scored.append((aid, r))
    if not scored:
        return None
    if policy == "rarest":
        # highest tier (lowest tier_level number? tier 5 rarest). Use tier_level desc, then pct asc, then id asc
        scored.sort(key=lambda x: (-x[1]["tier_level"], x[1]["pct"], x[0]))
    else:
        raise ValueError("unknown policy: %s" % policy)
    return scored[0][0]


def auto_select_gem(conn, version_id: int, *, policy: str = "rarest", force: bool = False, policy_version: str = "1") -> Optional[int]:
    # refuse if manual gem exists
    existing = list_gems(conn, version_id)
    if existing and not force:
        raise GemConflictError("manual gem already selected; use force=True to override")
    aid = preview_auto_select(conn, version_id, policy=policy)
    if aid is None:
        return None
    select_gem(conn, version_id, aid, method="automatic", rationale="policy=%s" % policy, policy_version=policy_version)
    return aid


def gem_history(conn, version_id: int) -> list[dict[str, Any]]:
    rows = conn.execute(
        "SELECT id, version_id, answer_id, method, rationale, policy_version, selected_at FROM gem_selections WHERE version_id = ? ORDER BY id ASC",
        (version_id,),
    ).fetchall()
    return [{k: r[k] for k in r.keys()} for r in rows]
