"""Source aggregation and candidate discovery for VOYAGER research (R4.2)."""
from __future__ import annotations

import json
import sqlite3
import urllib.parse
from dataclasses import dataclass, field
from typing import Any, Callable, Optional

from research_db import connect  # noqa: E402


@dataclass
class Candidate:
    raw_text: str
    source_name: str
    source_id: Optional[int] = None
    description: Optional[str] = None
    source_identifier: Optional[str] = None
    evidence: Optional[str] = None


class SourceAdapter:
    """Base class for source adapters."""

    name: str = "base"

    def can_handle(self, question: dict[str, Any], config: dict[str, Any] | None = None) -> bool:
        return True

    def discover(self, question: dict[str, Any], http_client: Any, config: dict[str, Any] | None = None) -> list[Candidate]:
        raise NotImplementedError


class AdapterRegistry:
    def __init__(self) -> None:
        self._adapters: dict[str, SourceAdapter] = {}

    def register(self, adapter: SourceAdapter) -> None:
        self._adapters[adapter.name] = adapter

    def get(self, name: str) -> SourceAdapter:
        if name not in self._adapters:
            raise KeyError("unknown adapter: %s" % name)
        return self._adapters[name]

    def names(self) -> list[str]:
        return sorted(self._adapters)

    def applicable(self, question, config=None) -> list[SourceAdapter]:
        return [a for a in self._adapters.values() if a.can_handle(question, config)]


class WikipediaAdapter(SourceAdapter):
    """Example adapter using Wikipedia search API."""

    name = "wikipedia"

    def discover(self, question, http_client, config=None):
        config = config or {}
        query = question.get("prompt", "")
        url = "https://en.wikipedia.org/w/api.php?action=opensearch&search=%s&limit=5&namespace=0&format=json" % urllib.parse.quote(query)
        try:
            data = http_client.get_json(url)
        except Exception:
            return []
        candidates = []
        if isinstance(data, list) and len(data) >= 2:
            titles = data[1] if isinstance(data[1], list) else []
            descriptions = data[2] if len(data) > 2 and isinstance(data[2], list) else []
            urls = data[3] if len(data) > 3 and isinstance(data[3], list) else []
            for i, title in enumerate(titles):
                desc = descriptions[i] if i < len(descriptions) else None
                url = urls[i] if i < len(urls) else None
                candidates.append(
                    Candidate(
                        raw_text=str(title),
                        source_name=self.name,
                        description=desc,
                        source_identifier=url,
                        evidence="wikipedia opensearch",
                    )
                )
        return candidates


def _normalize(text: str) -> str:
    return " ".join(text.strip().split()).casefold()


def aggregate_candidates(candidates: list[Candidate]) -> list[dict[str, Any]]:
    """Deduplicate by normalized text, preserving provenance from all sources."""
    groups: dict[str, dict[str, Any]] = {}
    for c in candidates:
        norm = _normalize(c.raw_text)
        if not norm:
            continue
        if norm not in groups:
            groups[norm] = {
                "normalized_text": norm,
                "display_text": c.raw_text.strip(),
                "description": c.description,
                "sources": [],
            }
        g = groups[norm]
        g["sources"].append(
            {
                "source_name": c.source_name,
                "source_id": c.source_id,
                "source_identifier": c.source_identifier,
                "evidence": c.evidence,
            }
        )
        if g["description"] is None and c.description:
            g["description"] = c.description
    return list(groups.values())


def run_discovery(conn, registry, question_id, version_id, http_client, adapter_names=None, config=None):
    from questions import get_question, get_version, create_answer, associate_answer_source, _version_status
    from sources import create_source, get_source
    from collection import create_run, start_run, complete_run, fail_run, record_item, update_item_status, save_checkpoint

    q = get_question(conn, question_id)
    if q is None:
        raise ValueError("question %d does not exist" % question_id)
    v = get_version(conn, version_id)
    if v is None:
        raise ValueError("version %d does not exist" % version_id)
    if v["question_id"] != question_id:
        raise ValueError("version does not belong to question")
    if v["status"] in ("approved", "archived"):
        raise ValueError("cannot discover into immutable version")

    run_id = create_run(conn, "discovery", total=None)
    start_run(conn, run_id)

    adapters = [registry.get(n) for n in (adapter_names or registry.names())]
    all_candidates: list[Candidate] = []
    adapter_errors: list[str] = []

    for adapter in adapters:
        item_key = "adapter:%s" % adapter.name
        item_id = record_item(conn, run_id, item_key, status="processing")
        try:
            cands = adapter.discover(q, http_client, config)
            all_candidates.extend(cands)
            update_item_status(conn, item_id, "completed")
            save_checkpoint(conn, run_id, {"completed_adapters": [a.name for a in adapters if a.name <= adapter.name]})
        except Exception as exc:
            update_item_status(conn, item_id, "failed", error=str(exc))
            adapter_errors.append("%s: %s" % (adapter.name, exc))

    # Aggregate and stage as answers? We stage as answers in draft version (candidates).
    # Per requirement, candidates are recorded as answers (draft) with provenance.
    # But to avoid auto-approving, just create answers with discovery provenance.
    # We'll create an answer per aggregated candidate, recording source association.
    # Need a source record per adapter source_name.
    source_cache: dict[str, int] = {}

    def get_source_id(name):
        if name in source_cache:
            return source_cache[name]
        # find existing
        row = conn.execute("SELECT id FROM sources WHERE name = ?", (name,)).fetchone()
        if row:
            sid = int(row["id"])
        else:
            from sources import create_source
            sid = create_source(conn, name)
        source_cache[name] = sid
        return sid

    for agg in aggregate_candidates(all_candidates):
        try:
            from questions import create_answer, associate_answer_source

            aid = create_answer(conn, version_id, agg["display_text"], description=agg["description"])
            for s in agg["sources"]:
                sid = get_source_id(s["source_name"])
                try:
                    associate_answer_source(conn, aid, sid, "discovered_by", s.get("evidence"))
                except Exception:
                    pass
        except Exception:
            pass

    if adapter_errors:
        fail_run(conn, run_id, "; ".join(adapter_errors))
    else:
        # complete only if no unfinished items
        try:
            complete_run(conn, run_id)
        except Exception:
            pass

    return {
        "run_id": run_id,
        "candidates": len(all_candidates),
        "aggregated": len(aggregate_candidates(all_candidates)),
        "errors": adapter_errors,
    }
