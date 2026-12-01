"""Rarity and familiarity scoring for VOYAGER research (R4.6)."""
from __future__ import annotations

import sqlite3
from typing import Any, Optional

TIERS = {
    1: {"level": 1, "name": "COMMON", "basePts": 200, "pct_min": 45},
    2: {"level": 2, "name": "UNCOMMON", "basePts": 420, "pct_min": 20},
    3: {"level": 3, "name": "RARE", "basePts": 680, "pct_min": 8},
    4: {"level": 4, "name": "DEEP CUT", "basePts": 880, "pct_min": 2},
    5: {"level": 5, "name": "ONE-IN-A-MILLION", "basePts": 1000, "pct_min": 0},
}


def survey_pct_for_rank(index: int, total: int) -> float:
    total = max(1, total)
    ratio = min(1.0, max(0.0, index / (total - 1))) if total > 1 else 0.0
    if ratio < 0.22:
        pct = 90 - (ratio / 0.22) * 45
    elif ratio < 0.48:
        pct = 44 - ((ratio - 0.22) / 0.26) * 24
    elif ratio < 0.72:
        pct = 19 - ((ratio - 0.48) / 0.24) * 11
    elif ratio < 0.9:
        pct = 7 - ((ratio - 0.72) / 0.18) * 5
    else:
        pct = 1.8 - ((ratio - 0.9) / 0.1) * 1.5
    if pct >= 10:
        return float(round(pct))
    return float(round(pct, 1))


def tier_for_pct(pct: float) -> int:
    if pct >= 45:
        return 1
    if pct >= 20:
        return 2
    if pct >= 8:
        return 3
    if pct >= 2:
        return 4
    return 5


def classify_entity(entity_label: str, entities: list[dict[str, Any]]) -> dict[str, Any]:
    total = max(1, len(entities))
    found = next((i for i, e in enumerate(entities) if e.get("label") == entity_label), -1)
    index = found if found >= 0 else total // 2
    pct = survey_pct_for_rank(index, total)
    level = tier_for_pct(pct)
    tier = TIERS[level]
    return {
        "tier_level": tier["level"],
        "tier_name": tier["name"],
        "base_pts": tier["basePts"],
        "pct": pct,
        "rank": index + 1,
        "total": total,
    }


def score_version(conn, version_id: int, scoring_method: str = "pool_relative_sitelinks") -> int:
    """Score all answers in a version using sitelinks from answer.sitelinks or description.

    Returns number of answers scored.
    """
    rows = conn.execute(
        "SELECT id, canonical_text, sitelinks, description FROM answers WHERE version_id = ?",
        (version_id,),
    ).fetchall()
    # build pool sorted by sitelinks desc
    pool = []
    for r in rows:
        sl = r["sitelinks"]
        if sl is None:
            # try parse from description
            desc = r["description"] or ""
            if "sitelinks:" in desc:
                try:
                    sl = int(desc.split("sitelinks:")[1].strip().split()[0])
                except (ValueError, IndexError):
                    sl = 1
            else:
                sl = 1
        pool.append({"label": r["canonical_text"], "sitelinks": sl, "id": r["id"]})
    pool.sort(key=lambda e: -e["sitelinks"])

    # map label->index
    index_by_id = {e["id"]: i for i, e in enumerate(pool)}
    total = len(pool)
    scored = 0
    for e in pool:
        idx = index_by_id[e["id"]]
        pct = survey_pct_for_rank(idx, total)
        level = tier_for_pct(pct)
        tier = TIERS[level]
        conn.execute(
            "INSERT OR REPLACE INTO answer_rarity (answer_id, scoring_method, tier_level, tier_name, pct, rank, total) "
            "VALUES (?, ?, ?, ?, ?, ?, ?)",
            (e["id"], scoring_method, tier["level"], tier["name"], pct, idx + 1, total),
        )
        scored += 1
    return scored


def get_rarity(conn, answer_id: int) -> Optional[dict[str, Any]]:
    row = conn.execute(
        "SELECT answer_id, scoring_method, tier_level, tier_name, pct, rank, total, scored_at, scoring_version "
        "FROM answer_rarity WHERE answer_id = ?",
        (answer_id,),
    ).fetchone()
    if row is None:
        return None
    return {k: row[k] for k in row.keys()}


def list_unscored(conn, version_id: int) -> list[int]:
    rows = conn.execute(
        "SELECT a.id FROM answers a LEFT JOIN answer_rarity r ON r.answer_id = a.id "
        "WHERE a.version_id = ? AND r.answer_id IS NULL",
        (version_id,),
    ).fetchall()
    return [r["id"] for r in rows]
