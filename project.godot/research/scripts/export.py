"""Offline game content export for VOYAGER research (R4.8)."""
from __future__ import annotations

import hashlib
import json
import os
from pathlib import Path
from typing import Any, Optional

EXPORT_FORMAT_VERSION = "1.0"


def _eligible_versions(conn, question_ids=None):
    q = "SELECT id, question_id, version_number FROM answer_set_versions WHERE status = 'approved'"
    params = []
    if question_ids:
        placeholders = ",".join("?" for _ in question_ids)
        q += " AND question_id IN (%s)" % placeholders
        params.extend(question_ids)
    q += " ORDER BY question_id ASC, version_number ASC"
    return conn.execute(q, params).fetchall()


def preview_export(conn, question_ids=None) -> list[dict[str, Any]]:
    rows = _eligible_versions(conn, question_ids)
    out = []
    for r in rows:
        out.append({"version_id": r["id"], "question_id": r["question_id"], "version_number": r["version_number"]})
    return out


def validate_export(conn, version_ids) -> list[str]:
    errors = []
    for vid in version_ids:
        v = conn.execute("SELECT id, question_id, status FROM answer_set_versions WHERE id = ?", (vid,)).fetchone()
        if v is None:
            errors.append("version %d does not exist" % vid)
            continue
        if v["status"] != "approved":
            errors.append("version %d is not approved" % vid)
            continue
        qid = v["question_id"]
        # question exists
        q = conn.execute("SELECT id, prompt FROM questions WHERE id = ?", (qid,)).fetchone()
        if q is None:
            errors.append("version %d: question %d missing" % (vid, qid))
            continue
        answers = conn.execute(
            "SELECT id, canonical_text, sort_order FROM answers WHERE version_id = ? ORDER BY sort_order ASC, id ASC",
            (vid,),
        ).fetchall()
        seen_ids = set()
        for a in answers:
            if a["id"] in seen_ids:
                errors.append("version %d: duplicate answer id %d" % (vid, a["id"]))
            seen_ids.add(a["id"])
            if not a["canonical_text"] or not a["canonical_text"].strip():
                errors.append("version %d: answer %d missing label" % (vid, a["id"]))
        # gem validity
        gems = conn.execute("SELECT id FROM answers WHERE version_id = ? AND is_selected_gem = 1", (vid,)).fetchall()
        gem_ids = [g["id"] for g in gems]
        for gid in gem_ids:
            if gid not in seen_ids:
                errors.append("version %d: gem answer %d invalid" % (vid, gid))
        if len(gem_ids) > 1:
            errors.append("version %d: multiple gems selected" % vid)
        if len(gems) > 1:
            errors.append("version %d: multiple gems selected" % vid)
        # rarity missing reported as warning? We'll add as error if no rarity for any answer
        for a in answers:
            r = conn.execute("SELECT 1 FROM answer_rarity WHERE answer_id = ?", (a["id"],)).fetchone()
            if r is None:
                errors.append("version %d: answer %d missing rarity" % (vid, a["id"]))
    return errors


def _build_question(conn, vid) -> dict[str, Any]:
    v = conn.execute("SELECT id, question_id, version_number FROM answer_set_versions WHERE id = ?", (vid,)).fetchone()
    q = conn.execute("SELECT id, prompt, description, status FROM questions WHERE id = ?", (v["question_id"],)).fetchone()
    answers = conn.execute(
        "SELECT id, canonical_text, description, entity_id, is_selected_gem, sort_order FROM answers WHERE version_id = ? ORDER BY sort_order ASC, id ASC",
        (vid,),
    ).fetchall()
    ans_list = []
    for a in answers:
        # rarity
        rrow = conn.execute(
            "SELECT tier_level, tier_name, pct, rank, total, scoring_method FROM answer_rarity WHERE answer_id = ?",
            (a["id"],),
        ).fetchone()
        rarity = None
        if rrow:
            rarity = {
                "tier_level": rrow["tier_level"],
                "tier_name": rrow["tier_name"],
                "pct": rrow["pct"],
                "rank": rrow["rank"],
                "total": rrow["total"],
                "scoring_method": rrow["scoring_method"],
            }
        # aliases
        aliases = [r["alias_text"] for r in conn.execute(
            "SELECT alias_text FROM answer_aliases WHERE answer_id = ? ORDER BY id ASC", (a["id"],)
        ).fetchall()]
        # sources
        sources = [r["source_id"] for r in conn.execute(
            "SELECT source_id FROM answer_sources WHERE answer_id = ? ORDER BY source_id ASC", (a["id"],)
        ).fetchall()]
        ans_list.append({
            "id": a["id"],
            "text": a["canonical_text"],
            "description": a["description"],
            "order": a["sort_order"],
            "entity_id": a["entity_id"],
            "is_gem": bool(a["is_selected_gem"]),
            "aliases": aliases,
            "source_ids": sources,
            "rarity": rarity,
        })
    # genre from question description "Genre: X"
    genre = None
    desc = q["description"] or ""
    if desc.startswith("Genre:"):
        genre = desc.split(":", 1)[1].strip()
    return {
        "id": q["id"],
        "text": q["prompt"],
        "genre": genre,
        "version": v["version_number"],
        "version_id": v["id"],
        "answers": ans_list,
    }


def export(conn, output_dir, question_ids=None, dry_run=False) -> dict[str, Any]:
    eligible = preview_export(conn, question_ids)
    version_ids = [e["version_id"] for e in eligible]
    if not version_ids:
        return {"ok": False, "errors": ["no approved versions eligible for export"], "exported": 0}
    errors = validate_export(conn, version_ids)
    if errors:
        return {"ok": False, "errors": errors, "exported": 0}
    if dry_run:
        return {"ok": True, "dry_run": True, "would_export": len(version_ids), "errors": []}

    out = Path(output_dir)
    out.mkdir(parents=True, exist_ok=True)
    questions = [_build_question(conn, vid) for vid in version_ids]
    # sort
    questions.sort(key=lambda q: q["id"])
    for q in questions:
        q["answers"].sort(key=lambda a: (a["order"], a["id"]))

    content = {"format_version": EXPORT_FORMAT_VERSION, "questions": questions}
    content_str = json.dumps(content, sort_keys=True, indent=2, ensure_ascii=False)
    checksum = hashlib.sha256(content_str.encode("utf-8")).hexdigest()

    # write atomically
    content_path = out / "questions.json"
    tmp_path = out / "questions.json.tmp"
    tmp_path.write_text(content_str, encoding="utf-8")
    os.replace(tmp_path, content_path)

    manifest = {
        "format_version": EXPORT_FORMAT_VERSION,
        "question_count": len(questions),
        "answer_count": sum(len(q["answers"]) for q in questions),
        "version_ids": version_ids,
        "content_checksum": checksum,
    }
    manifest_path = out / "manifest.json"
    tmp_m = out / "manifest.json.tmp"
    tmp_m.write_text(json.dumps(manifest, sort_keys=True, indent=2, ensure_ascii=False), encoding="utf-8")
    os.replace(tmp_m, manifest_path)

    return {"ok": True, "exported": len(questions), "checksum": checksum, "errors": []}


def verify_export(output_dir) -> dict[str, Any]:
    out = Path(output_dir)
    content_path = out / "questions.json"
    manifest_path = out / "manifest.json"
    if not content_path.exists() or not manifest_path.exists():
        return {"ok": False, "error": "missing files"}
    content_str = content_path.read_text(encoding="utf-8")
    computed = hashlib.sha256(content_str.encode("utf-8")).hexdigest()
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    ok = computed == manifest.get("content_checksum")
    return {"ok": ok, "computed": computed, "expected": manifest.get("content_checksum")}
