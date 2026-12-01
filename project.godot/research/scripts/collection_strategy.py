"""Answer-set collection strategies for VOYAGER research (R6.2)."""
from __future__ import annotations

import json
import sqlite3
import urllib.parse
from dataclasses import dataclass, field
from typing import Any, Optional

from curation import create_candidate  # noqa: E402
from research_db import connect  # noqa: E402
from sources import create_source  # noqa: E402
from collection import create_run, start_run, complete_run, fail_run, record_item, update_item_status, save_checkpoint  # noqa: E402


@dataclass
class CollectionStrategy:
    name: str
    source_name: str
    query: str
    expected_type: str
    inclusion: str = ""
    exclusion: str = ""
    pagination: str = "none"


def _wikidata_source(conn) -> int:
    row = conn.execute("SELECT id FROM sources WHERE name = ?", ("Wikidata",)).fetchone()
    if row:
        return int(row["id"])
    return create_source(conn, "Wikidata", "sparql", "https://query.wikidata.org/sparql")


def _wikipedia_source(conn) -> int:
    row = conn.execute("SELECT id FROM sources WHERE name = ?", ("Wikipedia",)).fetchone()
    if row:
        return int(row["id"])
    return create_source(conn, "Wikipedia", "encyclopedia", "https://en.wikipedia.org")


def collect_structured_elements(conn, version_id, http_client, *, run_id=None) -> dict[str, Any]:
    """Collect chemical element candidates from Wikidata."""
    if run_id is None:
        run_id = create_run(conn, "collect:elements")
        start_run(conn, run_id)
    source_id = _wikidata_source(conn)
    sparql = "SELECT ?item ?itemLabel ?symbol ?atomicNumber WHERE { ?item wdt:P31 wd:Q11344 . OPTIONAL { ?item wdt:P246 ?symbol } OPTIONAL { ?item wdt:P1086 ?atomicNumber } SERVICE wikibase:label { bd:serviceParam wikibase:language \"en\". } } LIMIT 20"
    url = "https://query.wikidata.org/sparql?query=%s&format=json" % urllib.parse.quote(sparql)
    item_id = record_item(conn, run_id, "sparql:elements", status="processing")
    try:
        data = http_client.get_json(url, accept="application/sparql-results+json")
        bindings = data.get("results", {}).get("bindings", []) if isinstance(data, dict) else []
        candidates_staged = 0
        duplicates = 0
        seen = set()
        for b in bindings:
            label = b.get("itemLabel", {}).get("value")
            if not label:
                continue
            qid = None
            uri = b.get("item", {}).get("value", "")
            if "/Q" in uri:
                qid = uri.rsplit("/", 1)[-1]
            desc_parts = []
            sym = b.get("symbol", {}).get("value")
            an = b.get("atomicNumber", {}).get("value")
            if sym:
                desc_parts.append("symbol: %s" % sym)
            if an:
                desc_parts.append("atomic_number: %s" % an)
            desc = "; ".join(desc_parts) if desc_parts else None
            norm = " ".join(label.strip().split()).casefold()
            if norm in seen:
                duplicates += 1
                continue
            seen.add(norm)
            create_candidate(conn, version_id, label, qid=qid, description=desc, source_ids=[source_id], template_id="wd-chemical-elements")
            candidates_staged += 1
        update_item_status(conn, item_id, "completed")
        save_checkpoint(conn, run_id, {"staged": candidates_staged, "retrieved": len(bindings)})
        complete_run(conn, run_id)
        return {
            "run_id": run_id,
            "retrieved": len(bindings),
            "staged": candidates_staged,
            "duplicates": duplicates,
            "status": "completed",
            "complete_basis": "source-defined LIMIT 20; full enumeration requires removing LIMIT",
        }
    except Exception as exc:
        update_item_status(conn, item_id, "failed", error=str(exc))
        fail_run(conn, run_id, str(exc))
        return {"run_id": run_id, "retrieved": 0, "staged": 0, "duplicates": 0, "status": "failed", "error": str(exc)}


def collect_broad(conn, version_id, topic, http_client, *, run_id=None) -> dict[str, Any]:
    if run_id is None:
        run_id = create_run(conn, "collect:broad:%s" % topic)
        start_run(conn, run_id)
    source_id = _wikipedia_source(conn)
    url = "https://en.wikipedia.org/w/api.php?action=opensearch&search=%s&limit=5&format=json" % urllib.parse.quote(topic)
    item_id = record_item(conn, run_id, "wikipedia:search", status="processing")
    try:
        data = http_client.get_json(url)
        titles = data[1] if isinstance(data, list) and len(data) > 1 else []
        staged = 0
        seen = set()
        dup = 0
        for t in titles:
            norm = " ".join(t.strip().split()).casefold()
            if norm in seen:
                dup += 1
                continue
            seen.add(norm)
            create_candidate(conn, version_id, t, source_ids=[source_id], template_id="wikipedia-opensearch")
            staged += 1
        update_item_status(conn, item_id, "completed")
        save_checkpoint(conn, run_id, {"staged": staged, "retrieved": len(titles)})
        complete_run(conn, run_id)
        return {"run_id": run_id, "retrieved": len(titles), "staged": staged, "duplicates": dup, "status": "completed"}
    except Exception as exc:
        update_item_status(conn, item_id, "failed", error=str(exc))
        fail_run(conn, run_id, str(exc))
        return {"run_id": run_id, "retrieved": 0, "staged": 0, "duplicates": 0, "status": "failed", "error": str(exc)}
