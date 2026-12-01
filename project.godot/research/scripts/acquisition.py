"""Source acquisition for VOYAGER research (R6.8)."""
from __future__ import annotations

import csv
import hashlib
import io
import json
import sqlite3
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Optional

from paths import RESEARCH_ROOT
from collection import create_run, start_run, complete_run, fail_run, record_item, update_item_status, save_checkpoint  # noqa: E402

SNAPSHOT_DIR = RESEARCH_ROOT / "snapshots"


def _now_iso() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def _snapshot_path(run_id: int, source_name: str) -> Path:
    SNAPSHOT_DIR.mkdir(parents=True, exist_ok=True)
    safe = "".join(c if c.isalnum() or c in "-_" else "_" for c in source_name)
    return SNAPSHOT_DIR / ("run_%d_%s.json" % (run_id, safe))


def _hash_text(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def acquire_json(conn, source_name: str, records: list[dict[str, Any]], *, required_fields=None, run_label=None) -> dict[str, Any]:
    required_fields = required_fields or []
    run_id = create_run(conn, run_label or "acquire:%s" % source_name)
    start_run(conn, run_id)
    item_id = record_item(conn, run_id, "acquire", status="processing")
    try:
        # validate
        errors = []
        valid = []
        for i, rec in enumerate(records):
            if not isinstance(rec, dict):
                errors.append("record %d: not an object" % i)
                continue
            missing = [f for f in required_fields if f not in rec or rec.get(f) in (None, "")]
            if missing:
                errors.append("record %d: missing %s" % (i, missing))
                continue
            valid.append(rec)
        # snapshot
        payload = json.dumps(records, sort_keys=True, ensure_ascii=False)
        snap = _snapshot_path(run_id, source_name)
        snap.write_text(payload, encoding="utf-8")
        checksum = _hash_text(payload)
        save_checkpoint(conn, run_id, {"retrieved": len(records), "valid": len(valid), "errors": len(errors), "checksum": checksum, "snapshot": str(snap)})
        update_item_status(conn, item_id, "completed")
        complete_run(conn, run_id)
        return {
            "run_id": run_id,
            "source_name": source_name,
            "retrieved": len(records),
            "valid": len(valid),
            "invalid": len(errors),
            "errors": errors,
            "snapshot": str(snap),
            "checksum": checksum,
            "status": "completed",
        }
    except Exception as exc:
        update_item_status(conn, item_id, "failed", error=str(exc))
        fail_run(conn, run_id, str(exc))
        return {"run_id": run_id, "status": "failed", "error": str(exc)}


def acquire_csv(conn, source_name: str, csv_text: str, *, required_fields=None, run_label=None) -> dict[str, Any]:
    reader = csv.DictReader(io.StringIO(csv_text))
    records = [dict(r) for r in reader]
    return acquire_json(conn, source_name, records, required_fields=required_fields, run_label=run_label)


def load_snapshot(path: str | Path) -> list[dict[str, Any]]:
    return json.loads(Path(path).read_text(encoding="utf-8"))


def normalise_records(records: list[dict[str, Any]], field_map: dict[str, str]) -> list[dict[str, Any]]:
    """Map source fields to canonical candidate fields using field_map.

    field_map: {'label': 'name', 'qid': 'wikidata_id', ...}
    """
    out = []
    for rec in records:
        c = {}
        for canon, src in field_map.items():
            c[canon] = rec.get(src)
        # normalize label
        if c.get("label") is not None:
            c["label"] = str(c["label"]).strip()
        out.append(c)
    return out
