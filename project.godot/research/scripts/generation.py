"""Answer-set generation and maintenance pipeline for VOYAGER research (R6.7)."""
from __future__ import annotations

import json
import sqlite3
from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import Any, Optional

from questions import (  # noqa: E402
    create_question,
    create_version,
    create_answer,
    create_alias,
    associate_answer_source,
    get_question,
    get_version,
)
from collection import create_run, start_run, complete_run, fail_run, record_item, update_item_status, save_checkpoint  # noqa: E402
from curation import create_candidate  # noqa: E402
from verification import add_evidence, verify_candidate  # noqa: E402
from rarity import score_version  # noqa: E402


VALID_FAMILIES = {"fixed", "slowly_changing", "annual", "continuous"}


@dataclass
class AnswerSetSpec:
    prompt: str
    family: str
    subject: str
    inclusion_criteria: str
    exclusion_criteria: str = ""
    scope_limitations: str = ""
    reference_date: Optional[str] = None
    edition: Optional[str] = None  # for annual
    expected_total: Optional[int] = None
    source_types: list[str] = field(default_factory=list)
    canonical_format: str = "label"
    alias_policy: str = "curated"

    def validate(self) -> list[str]:
        errors = []
        if not self.prompt or not self.prompt.strip():
            errors.append("prompt required")
        if self.family not in VALID_FAMILIES:
            errors.append("invalid family: %s" % self.family)
        if not self.subject or not self.subject.strip():
            errors.append("subject required")
        if not self.inclusion_criteria or not self.inclusion_criteria.strip():
            errors.append("inclusion_criteria required")
        if self.family == "annual" and not self.edition:
            errors.append("annual family requires edition")
        if self.family == "slowly_changing" and not self.reference_date:
            errors.append("slowly_changing family requires reference_date")
        return errors


def create_specification(conn, spec: AnswerSetSpec) -> dict[str, Any]:
    errs = spec.validate()
    if errs:
        raise ValueError("invalid spec: %s" % "; ".join(errs))
    # create question
    qid = create_question(conn, spec.prompt, description="Family: %s; Subject: %s" % (spec.family, spec.subject))
    vid = create_version(conn, qid, change_note="Generated from spec (family=%s)" % spec.family)
    # scope
    conn.execute(
        "INSERT OR REPLACE INTO answer_set_scope (version_id, inclusion_criteria, exclusion_criteria, scope_limitations) VALUES (?,?,?,?)",
        (vid, spec.inclusion_criteria, spec.exclusion_criteria, spec.scope_limitations),
    )
    return {"question_id": qid, "version_id": vid, "spec": spec}


def run_generation(conn, version_id: int, candidates: list[dict[str, Any]], *, run_label: str = "generation") -> dict[str, Any]:
    """Stage candidates into the version via answer_candidates, with provenance.

    candidates: list of {label, qid?, description?, aliases?, source_name, source_ref?, evidence?}
    """
    v = conn.execute("SELECT id, question_id FROM answer_set_versions WHERE id = ?", (version_id,)).fetchone()
    if v is None:
        raise ValueError("version %d not found" % version_id)
    run_id = create_run(conn, run_label)
    start_run(conn, run_id)
    staged = 0
    duplicates = 0
    seen = set()
    for c in candidates:
        label = (c.get("label") or "").strip()
        if not label:
            continue
        norm = " ".join(label.split()).casefold()
        if norm in seen:
            duplicates += 1
            continue
        seen.add(norm)
        sid = None
        src_name = c.get("source_name")
        if src_name:
            row = conn.execute("SELECT id FROM sources WHERE name = ?", (src_name,)).fetchone()
            if row:
                sid = int(row["id"])
            else:
                from sources import create_source
                sid = create_source(conn, src_name)
        item_key = "candidate:%s" % norm
        item_id = record_item(conn, run_id, item_key, status="processing")
        try:
            cid = create_candidate(
                conn, version_id, label,
                qid=c.get("qid"),
                description=c.get("description"),
                source_ids=[sid] if sid else None,
                aliases=c.get("aliases"),
            )
            # evidence
            if c.get("evidence"):
                add_evidence(conn, cid, c["label"], excerpt=c.get("evidence"), source_id=sid, evidence_type="supports")
            update_item_status(conn, item_id, "completed")
            staged += 1
            save_checkpoint(conn, run_id, {"staged": staged})
        except Exception as exc:
            update_item_status(conn, item_id, "failed", error=str(exc))
    try:
        complete_run(conn, run_id)
    except Exception:
        pass
    return {"run_id": run_id, "staged": staged, "duplicates": duplicates, "total": len(candidates)}


def create_annual_edition(conn, spec: AnswerSetSpec) -> dict[str, Any]:
    if spec.family != "annual":
        raise ValueError("spec family must be annual")
    return create_specification(conn, spec)


def get_generation_report(conn, run_id: int) -> dict[str, Any]:
    run = conn.execute("SELECT * FROM collection_runs WHERE id = ?", (run_id,)).fetchone()
    if run is None:
        return {}
    items = conn.execute("SELECT status, COUNT(*) c FROM collection_items WHERE run_id = ? GROUP BY status", (run_id,)).fetchall()
    return {
        "run_id": run_id,
        "collector": run["collector"],
        "status": run["status"],
        "progress": run["progress"],
        "error": run["error"],
        "items": {r["status"]: r["c"] for r in items},
    }
