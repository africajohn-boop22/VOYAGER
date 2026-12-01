"""Question-opportunity discovery for VOYAGER research (R6.1)."""
from __future__ import annotations

import json
import sqlite3
import urllib.parse
from datetime import datetime, timezone
from typing import Any, Optional

VALID_STATUSES = {"pending", "accepted", "rejected", "deferred"}


def _now_iso() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def create_opportunity(conn, *, suggested_prompt, subject, discovery_method, source_name,
                      domain=None, source_ref=None, answer_strategy=None,
                      inclusion_criteria=None, exclusion_criteria=None,
                      expected_characteristics=None, evidence=None,
                      answerability="unknown", ambiguity=None) -> int:
    if not suggested_prompt or not subject or not discovery_method or not source_name:
        raise ValueError("suggested_prompt, subject, discovery_method, source_name required")
    # duplicate detection by subject + discovery_method
    existing = conn.execute(
        "SELECT id FROM question_opportunities WHERE subject = ? AND discovery_method = ?",
        (subject, discovery_method),
    ).fetchone()
    if existing:
        return int(existing["id"])
    cursor = conn.execute(
        "INSERT INTO question_opportunities (suggested_prompt, subject, domain, discovery_method, source_name, "
        "source_ref, answer_strategy, inclusion_criteria, exclusion_criteria, expected_characteristics, evidence, "
        "answerability, ambiguity) VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?)",
        (suggested_prompt, subject, domain, discovery_method, source_name, source_ref, answer_strategy,
         inclusion_criteria, exclusion_criteria, expected_characteristics, evidence, answerability, ambiguity),
    )
    return int(cursor.lastrowid)


def list_opportunities(conn, *, status=None, method=None) -> list[dict[str, Any]]:
    clauses = []
    params = []
    if status:
        clauses.append("review_status = ?")
        params.append(status)
    if method:
        clauses.append("discovery_method = ?")
        params.append(method)
    where = (" WHERE " + " AND ".join(clauses)) if clauses else ""
    rows = conn.execute(
        "SELECT * FROM question_opportunities%s ORDER BY id ASC" % where, params
    ).fetchall()
    return [{k: r[k] for k in r.keys()} for r in rows]


def get_opportunity(conn, oid: int) -> Optional[dict[str, Any]]:
    row = conn.execute("SELECT * FROM question_opportunities WHERE id = ?", (oid,)).fetchone()
    if row is None:
        return None
    return {k: row[k] for k in row.keys()}


def update_opportunity_status(conn, oid: int, status: str) -> bool:
    if status not in VALID_STATUSES:
        raise ValueError("invalid status: %s" % status)
    row = conn.execute("SELECT id FROM question_opportunities WHERE id = ?", (oid,)).fetchone()
    if row is None:
        return False
    conn.execute("UPDATE question_opportunities SET review_status = ? WHERE id = ?", (status, oid))
    return True


# ---------------------------------------------------------------------------
# Structured discovery (Wikidata)
# ---------------------------------------------------------------------------

STRUCTURED_QUERY_ELEMENTS = {
    "subject": "chemical elements",
    "domain": "Science & Nature",
    "source_name": "Wikidata",
    "source_ref": "https://query.wikidata.org/sparql",
    "discovery_method": "structured",
    "sparql": "SELECT ?item ?itemLabel WHERE { ?item wdt:P31 wd:Q11344. SERVICE wikibase:label { bd:serviceParam wikibase:language \"en\". } } LIMIT 10",
}


def discover_structured(conn, http_client, *, query_def=None, dry_run=False) -> list[dict[str, Any]]:
    qd = query_def or STRUCTURED_QUERY_ELEMENTS
    url = "https://query.wikidata.org/sparql?query=%s&format=json" % urllib.parse.quote(qd["sparql"])
    try:
        data = http_client.get_json(url, accept="application/sparql-results+json")
    except Exception:
        return []
    bindings = data.get("results", {}).get("bindings", []) if isinstance(data, dict) else []
    opps = []
    # Produce one opportunity for the subject class
    opp_id = None
    if not dry_run:
        opp_id = create_opportunity(
            conn,
            suggested_prompt="Name any chemical element from the Periodic Table.",
            subject=qd["subject"],
            domain=qd["domain"],
            discovery_method="structured",
            source_name=qd["source_name"],
            source_ref=qd["source_ref"],
            answer_strategy="enumeration",
            inclusion_criteria="All chemical elements (Wikidata Q11344)",
            exclusion_criteria="None",
            expected_characteristics="Large enumerable set (~118)",
            evidence="Wikidata SPARQL returned %d bindings" % len(bindings),
            answerability="likely",
            ambiguity="low",
        )
    opps.append({"subject": qd["subject"], "bindings": len(bindings), "opportunity_id": opp_id})
    return opps


# ---------------------------------------------------------------------------
# Broad discovery (Wikipedia)
# ---------------------------------------------------------------------------

def discover_broad(conn, http_client, *, topic="Chemical element", dry_run=False) -> list[dict[str, Any]]:
    url = "https://en.wikipedia.org/w/api.php?action=opensearch&search=%s&limit=5&format=json" % urllib.parse.quote(topic)
    try:
        data = http_client.get_json(url)
    except Exception:
        return []
    titles = data[1] if isinstance(data, list) and len(data) > 1 else []
    opps = []
    for t in titles[:3]:
        opp_id = None
        if not dry_run:
            opp_id = create_opportunity(
                conn,
                suggested_prompt="Name any %s." % topic,
                subject=t,
                domain="General",
                discovery_method="broad",
                source_name="Wikipedia",
                source_ref="https://en.wikipedia.org",
                answer_strategy="enumeration",
                inclusion_criteria="Wikipedia search result",
                exclusion_criteria="None",
                expected_characteristics="Unknown",
                evidence="Wikipedia opensearch: %s" % t,
                answerability="unknown",
                ambiguity="requires review",
            )
        opps.append({"subject": t, "opportunity_id": opp_id})
    return opps


def evaluate_opportunity(opp: dict[str, Any]) -> dict[str, Any]:
    """Explainable evaluation of an opportunity dict."""
    reasons = []
    ok = True
    if not opp.get("suggested_prompt"):
        ok = False
        reasons.append("missing prompt")
    if not opp.get("subject"):
        ok = False
        reasons.append("missing subject")
    if not opp.get("source_name"):
        ok = False
        reasons.append("missing source")
    if opp.get("answerability") == "unknown":
        reasons.append("answerability unknown - requires review")
    return {"ok": ok, "reasons": reasons, "review_required": len(reasons) > 0}
