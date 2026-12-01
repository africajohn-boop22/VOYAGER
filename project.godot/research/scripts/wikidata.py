"""Wikidata SPARQL integration for VOYAGER research (R4.4).

Ports the 12 SPARQL templates from the original prototype (src/data/sparql.js).
"""
from __future__ import annotations

import json
import re
import sqlite3
import urllib.parse
from typing import Any, Optional

from questions import (  # noqa: E402
    get_answer,
    get_version,
    associate_answer_source,
    _normalize as _norm,
)
from sources import create_source, get_source  # noqa: E402

WIKIDATA_ENDPOINT = "https://query.wikidata.org/sparql"

# Ported verbatim from src/data/sparql.js (12 templates).
WIKIDATA_TEMPLATES: list[dict[str, Any]] = [
    {"id": "wd-oscar-best-picture", "localId": "best-picture", "genre": "Pop Culture & Cinema",
     "q": "Name any film that won the Academy Award for Best Picture.",
     "sparql": "SELECT DISTINCT ?item ?itemLabel ?sitelinks WHERE { ?item wdt:P31 wd:Q11424; wdt:P166 wd:Q102427; wikibase:sitelinks ?sitelinks. SERVICE wikibase:label { bd:serviceParam wikibase:language \"en\". } } ORDER BY DESC(?sitelinks) LIMIT 200"},
    {"id": "wd-pixar-films", "localId": "pixar-films", "genre": "Pop Culture & Cinema",
     "q": "Name any feature film produced by Pixar Animation Studios.",
     "sparql": "SELECT DISTINCT ?item ?itemLabel ?sitelinks WHERE { ?item wdt:P31 wd:Q11424; wdt:P272 wd:Q127552; wikibase:sitelinks ?sitelinks. SERVICE wikibase:label { bd:serviceParam wikibase:language \"en\". } } ORDER BY DESC(?sitelinks) LIMIT 120"},
    {"id": "wd-ghibli-films", "localId": "ghibli-films", "genre": "Pop Culture & Cinema",
     "q": "Name any feature film produced by Studio Ghibli.",
     "sparql": "SELECT DISTINCT ?item ?itemLabel ?sitelinks WHERE { ?item wdt:P31 wd:Q11424; wdt:P272 wd:Q182950; wikibase:sitelinks ?sitelinks. SERVICE wikibase:label { bd:serviceParam wikibase:language \"en\". } } ORDER BY DESC(?sitelinks) LIMIT 120"},
    {"id": "wd-eu-members", "localId": "eu-members", "genre": "Geography",
     "q": "Name any current member state of the European Union.",
     "sparql": "SELECT DISTINCT ?item ?itemLabel ?sitelinks WHERE { ?item wdt:P463 wd:Q458; wdt:P31 wd:Q3624078; wikibase:sitelinks ?sitelinks. SERVICE wikibase:label { bd:serviceParam wikibase:language \"en\". } } ORDER BY DESC(?sitelinks) LIMIT 80"},
    {"id": "wd-us-states", "localId": "us-states", "genre": "Geography",
     "q": "Name any US state.",
     "sparql": "SELECT DISTINCT ?item ?itemLabel ?sitelinks WHERE { ?item wdt:P31 wd:Q35657; wikibase:sitelinks ?sitelinks. SERVICE wikibase:label { bd:serviceParam wikibase:language \"en\". } } ORDER BY DESC(?sitelinks) LIMIT 120"},
    {"id": "wd-sovereign-states", "localId": "countries", "genre": "Geography",
     "q": "Name any sovereign country in the world.",
     "sparql": "SELECT DISTINCT ?item ?itemLabel ?sitelinks WHERE { ?item wdt:P31 wd:Q3624078; wikibase:sitelinks ?sitelinks. SERVICE wikibase:label { bd:serviceParam wikibase:language \"en\". } } ORDER BY DESC(?sitelinks) LIMIT 300"},
    {"id": "wd-nobel-physics", "localId": "nobel-physics", "genre": "Science & Nature",
     "q": "Name any scientist who won the Nobel Prize in Physics.",
     "sparql": "SELECT DISTINCT ?item ?itemLabel ?sitelinks WHERE { ?item wdt:P31 wd:Q5; wdt:P166 wd:Q38104; wikibase:sitelinks ?sitelinks. SERVICE wikibase:label { bd:serviceParam wikibase:language \"en\". } } ORDER BY DESC(?sitelinks) LIMIT 250"},
    {"id": "wd-chemical-elements", "localId": "elements", "genre": "Science & Nature",
     "q": "Name any chemical element from the Periodic Table.",
     "sparql": "SELECT DISTINCT ?item ?itemLabel ?sitelinks WHERE { ?item wdt:P31 wd:Q11344; wikibase:sitelinks ?sitelinks. SERVICE wikibase:label { bd:serviceParam wikibase:language \"en\". } } ORDER BY DESC(?sitelinks) LIMIT 140"},
    {"id": "wd-beatles-albums", "localId": "beatles-albums", "genre": "Music",
     "q": "Name any studio album by The Beatles.",
     "sparql": "SELECT DISTINCT ?item ?itemLabel ?sitelinks WHERE { ?item wdt:P31 wd:Q482994; wdt:P175 wd:Q1299; wdt:P7937 wd:Q208569; wikibase:sitelinks ?sitelinks. SERVICE wikibase:label { bd:serviceParam wikibase:language \"en\". } } ORDER BY DESC(?sitelinks) LIMIT 60"},
    {"id": "wd-roman-emperors", "localId": "roman-emperors", "genre": "History & Myth",
     "q": "Name any emperor of the Roman Empire.",
     "sparql": "SELECT DISTINCT ?item ?itemLabel ?sitelinks WHERE { ?item wdt:P31 wd:Q5; wdt:P39 wd:Q842606; wikibase:sitelinks ?sitelinks. SERVICE wikibase:label { bd:serviceParam wikibase:language \"en\". } } ORDER BY DESC(?sitelinks) LIMIT 150"},
    {"id": "wd-programming-langs", "localId": "programming-languages", "genre": "Gaming & Geek",
     "q": "Name any computer programming language.",
     "sparql": "SELECT DISTINCT ?item ?itemLabel ?sitelinks WHERE { ?item wdt:P31 wd:Q9143; wikibase:sitelinks ?sitelinks. SERVICE wikibase:label { bd:serviceParam wikibase:language \"en\". } } ORDER BY DESC(?sitelinks) LIMIT 180"},
    {"id": "wd-olympic-cities", "localId": "olympic-host-cities", "genre": "Food & Sports",
     "q": "Name any city that has hosted the Summer Olympic Games.",
     "sparql": "SELECT DISTINCT ?item ?itemLabel ?sitelinks WHERE { ?games wdt:P31 wd:Q159821; wdt:P276 ?item. ?item wdt:P31 wd:Q515; wikibase:sitelinks ?sitelinks. SERVICE wikibase:label { bd:serviceParam wikibase:language \"en\". } } ORDER BY DESC(?sitelinks) LIMIT 90"},
]


def _qid_from_uri(uri: str) -> Optional[str]:
    if not uri:
        return None
    m = re.search(r"/(Q\d+)$", uri)
    return m.group(1) if m else None


def parse_sparql_results(data: Any) -> list[dict[str, Any]]:
    """Parse Wikidata SPARQL JSON response into list of {qid, label, sitelinks}."""
    out = []
    if not isinstance(data, dict):
        return out
    bindings = data.get("results", {}).get("bindings", [])
    if not isinstance(bindings, list):
        return out
    for b in bindings:
        if not isinstance(b, dict):
            continue
        item = b.get("item", {})
        uri = item.get("value") if isinstance(item, dict) else None
        qid = _qid_from_uri(uri) if uri else None
        label_obj = b.get("itemLabel", {})
        label = label_obj.get("value") if isinstance(label_obj, dict) else None
        sitelinks_obj = b.get("sitelinks", {})
        sitelinks = None
        if isinstance(sitelinks_obj, dict):
            try:
                sitelinks = int(sitelinks_obj.get("value"))
            except (TypeError, ValueError):
                sitelinks = None
        out.append({"qid": qid, "label": label, "sitelinks": sitelinks, "uri": uri})
    return out


def template_by_id(tid: str) -> dict[str, Any]:
    for t in WIKIDATA_TEMPLATES:
        if t["id"] == tid:
            return t
    raise KeyError("unknown template: %s" % tid)


def template_for_question(question: dict[str, Any]) -> Optional[dict[str, Any]]:
    """Find a template whose prompt matches the question prompt."""
    prompt = (question.get("prompt") or "").strip()
    for t in WIKIDATA_TEMPLATES:
        if t["q"].strip() == prompt:
            return t
    return None


def fetch_template(http_client, template: dict[str, Any]) -> list[dict[str, Any]]:
    """Execute a template against Wikidata and return parsed results."""
    url = "%s?query=%s&format=json" % (WIKIDATA_ENDPOINT, urllib.parse.quote(template["sparql"]))
    data = http_client.get_json(url, accept="application/sparql-results+json")
    return parse_sparql_results(data)


def associate_wikidata_results(conn, version_id: int, template: dict[str, Any], results: list[dict[str, Any]]) -> dict[str, Any]:
    """Match results to existing answers and record provenance. No new answers created."""
    from questions import get_answer, get_version, associate_answer_source, _normalize
    from sources import create_source, get_source

    # ensure Wikidata source
    row = conn.execute("SELECT id FROM sources WHERE name = ?", ("Wikidata",)).fetchone()
    if row:
        source_id = int(row["id"])
    else:
        source_id = create_source(conn, "Wikidata", "sparql", WIKIDATA_ENDPOINT)

    matched = 0
    unmatched = []
    conflicts = []

    answers = conn.execute(
        "SELECT id, canonical_text, normalized_text, entity_id FROM answers WHERE version_id = ?",
        (version_id,),
    ).fetchall()
    by_norm = {r["normalized_text"]: r["id"] for r in answers}
    alias_rows = conn.execute(
        "SELECT aa.normalized_alias, a.id FROM answer_aliases aa JOIN answers a ON a.id = aa.answer_id WHERE a.version_id = ?",
        (version_id,),
    ).fetchall()
    alias_map = {r["normalized_alias"]: r["id"] for r in alias_rows}

    # entity -> wikidata qids
    entity_qids: dict[int, set[str]] = {}
    for r in answers:
        if r["entity_id"] is None:
            continue
        qrows = conn.execute(
            "SELECT identifier FROM entity_identifiers WHERE entity_id = ? AND lower(source) LIKE '%wikidata%'",
            (r["entity_id"],),
        ).fetchall()
        entity_qids[r["id"]] = {q["identifier"] for q in qrows}

    # reverse: qid -> answer id
    qid_to_answer: dict[str, int] = {}
    for r in answers:
        for q in entity_qids.get(r["id"], set()):
            qid_to_answer[q] = r["id"]

    for res in results:
        label = res.get("label")
        qid = res.get("qid")
        if not label:
            continue
        norm = _norm(label)
        aid = None
        method = None
        # 1. identifier
        if qid and qid in qid_to_answer:
            aid = qid_to_answer[qid]
            method = "identifier"
        # 2. label
        elif norm in by_norm:
            aid = by_norm[norm]
            method = "label"
            # conflict check: if answer has qids and result qid differs
            if qid and entity_qids.get(aid) and qid not in entity_qids[aid]:
                conflicts.append({"answer_id": aid, "result_qid": qid, "existing_qids": sorted(entity_qids[aid])})
        # 3. alias
        elif norm in alias_map:
            aid = alias_map[norm]
            method = "alias"
        if aid is None:
            unmatched.append({"qid": qid, "label": label})
            continue
        try:
            associate_answer_source(conn, aid, source_id, "supports",
                                    "template=%s qid=%s sitelinks=%s method=%s" % (template["id"], qid, res.get("sitelinks"), method))
            matched += 1
        except Exception:
            pass
    return {"matched": matched, "unmatched": unmatched, "conflicts": conflicts}
