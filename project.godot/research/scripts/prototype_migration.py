"""Migration of original prototype content into R4.1 question/answer model."""
from __future__ import annotations

import json
import os
import subprocess
import sys
from pathlib import Path
from typing import Any, Optional

PROTOTYPE_ROOT = Path("E:/Krillion/voyager")
DATA_FILE = Path(__file__).resolve().parent / "prototype_data.json"


def extract_prototype_data() -> list[dict[str, Any]]:
    """Extract prompt data from the prototype via Node (returns parsed JSON)."""
    node_script = (
        "import('./src/data/prompts/index.js').then(m=>{"
        "process.stdout.write(JSON.stringify(m.LOCAL_PROMPTS));"
        "}).catch(e=>{console.error(e);process.exit(1);});"
    )
    result = subprocess.run(
        ["node", "--input-type=module", "-e", node_script],
        cwd=str(PROTOTYPE_ROOT),
        check=True,
        capture_output=True,
    )
    return json.loads(result.stdout.decode("utf-8"))


def _normalize(text: str) -> str:
    return " ".join(text.strip().split()).casefold()


def _genre_category_name(genre: str) -> str:
    return genre


def migrate(conn, dry_run: bool = False) -> dict[str, Any]:
    data = extract_prototype_data()

    report = {
        "dry_run": dry_run,
        "genres": 0,
        "prompts": 0,
        "answers": 0,
        "aliases": 0,
        "skipped_answers": 0,
        "alias_conflicts": [],
        "per_genre": {},
        "per_prompt": [],
    }

    # genres
    genre_set = sorted({p["genre"] for p in data})
    report["genres"] = len(genre_set)

    if dry_run:
        # compute expected without writing
        total_entities = sum(len(p["entities"]) for p in data)
        total_aliases = sum(len(e.get("aliases", [])) for p in data for e in p["entities"])
        report["prompts"] = len(data)
        report["answers"] = total_entities
        report["aliases"] = total_aliases
        for g in genre_set:
            report["per_genre"][g] = sum(1 for p in data if p["genre"] == g)
        for p in data:
            report["per_prompt"].append({"id": p["id"], "entities": len(p["entities"])})
        return report

    # actual migration
    for genre in genre_set:
        # ensure category exists
        row = conn.execute("SELECT id FROM categories WHERE name = ?", (genre,)).fetchone()
        if row is None:
            conn.execute("INSERT INTO categories (name, description) VALUES (?, ?)", (genre, "Imported genre"))
        report["per_genre"][genre] = 0

    for p in data:
        prompt_text = p["q"]
        genre = p["genre"]
        description = "Genre: %s" % genre
        # find existing question by prompt
        row = conn.execute("SELECT id FROM questions WHERE prompt = ?", (prompt_text,)).fetchone()
        if row:
            qid = int(row["id"])
        else:
            qid = conn.execute(
                "INSERT INTO questions (prompt, description, status) VALUES (?, ?, 'draft')",
                (prompt_text, description),
            ).lastrowid
            report["prompts"] += 1

        # version 1
        vrow = conn.execute(
            "SELECT id FROM answer_set_versions WHERE question_id = ? AND version_number = 1",
            (qid,),
        ).fetchone()
        if vrow:
            vid = int(vrow["id"])
        else:
            vid = conn.execute(
                "INSERT INTO answer_set_versions (question_id, version_number, status, change_note) VALUES (?, 1, 'draft', 'Imported from prototype')",
                (qid,),
            ).lastrowid

        # answers
        for idx, ent in enumerate(p["entities"]):
            label = ent["label"]
            sitelinks = ent.get("sitelinks", 1)
            norm = _normalize(label)
            # check duplicate
            existing = conn.execute(
                "SELECT id FROM answers WHERE version_id = ? AND normalized_text = ?",
                (vid, norm),
            ).fetchone()
            if existing:
                report["skipped_answers"] += 1
                aid = int(existing["id"])
            else:
                aid = conn.execute(
                    "INSERT INTO answers (version_id, canonical_text, normalized_text, description, sort_order) VALUES (?, ?, ?, ?, ?)",
                    (vid, label, norm, "sitelinks: %d" % sitelinks, idx),
                ).lastrowid
                report["answers"] += 1

            # aliases
            for alias in ent.get("aliases", []) or []:
                anorm = _normalize(alias)
                if not anorm:
                    continue
                # collision check: alias must not match an answer's canonical text in same version
                coll = conn.execute(
                    "SELECT id FROM answers WHERE version_id = ? AND normalized_text = ?",
                    (vid, anorm),
                ).fetchone()
                if coll and int(coll["id"]) != aid:
                    report["alias_conflicts"].append(
                        {"prompt": p["id"], "alias": alias, "reason": "collides with answer"}
                    )
                    continue
                # duplicate alias within same answer
                dup = conn.execute(
                    "SELECT 1 FROM answer_aliases WHERE answer_id = ? AND normalized_alias = ?",
                    (aid, anorm),
                ).fetchone()
                if dup:
                    continue
                # alias exists on different answer in same version?
                other = conn.execute(
                    "SELECT aa.id FROM answer_aliases aa JOIN answers a ON a.id = aa.answer_id "
                    "WHERE a.version_id = ? AND aa.normalized_alias = ?",
                    (vid, anorm),
                ).fetchone()
                if other:
                    report["alias_conflicts"].append(
                        {"prompt": p["id"], "alias": alias, "reason": "alias exists on another answer"}
                    )
                    continue
                conn.execute(
                    "INSERT INTO answer_aliases (answer_id, alias_text, normalized_alias) VALUES (?, ?, ?)",
                    (aid, alias, anorm),
                )
                report["aliases"] += 1

        report["per_genre"][genre] = report["per_genre"].get(genre, 0) + len(p["entities"])
        report["per_prompt"].append({"id": p["id"], "entities": len(p["entities"])})

    return report


def dry_run(conn) -> dict[str, Any]:
    return migrate(conn, dry_run=True)
