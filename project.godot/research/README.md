# VOYAGER --- Local Knowledge Harvester

## Research Pipeline README

**Project:** VOYAGER (Godot 4)
**Project root:** `E:\Krillion\project.godot\`
**Research pipeline root:** `E:\Krillion\project.godot\research\`
**Current milestone:** R2 (HTTP infrastructure) --- implemented and tested; awaiting owner/ChatGPT
review. R1 is complete, and R3 is **not authorized**.

This document describes the research pipeline as it actually exists on disk. Where the
filesystem and an earlier handoff document disagree, the filesystem is the source of truth.

**Documentation status:** this README reflects the on-disk R1 + R2 state as of the latest
synchronization. The preserved `VOYAGER_RESEARCH_README.md` is a historical handoff and is not
kept in sync; treat this file as current.

---

## 1. What VOYAGER is

VOYAGER is a space-exploration rarity-trivia game inspired by Krillion.io.

The player answers a question by entering a valid answer. Rarer accepted answers earn more
points and move the player's ship farther through a progression anchored to real astronomical
objects. The broader vision includes:

- **Daily Expedition:** a shared daily challenge.
- **Personal Exploration:** persistent exploration and discoveries.
- **Zen Mode:** relaxed exploration without questions, timers, or competition.

The game needs a large, varied, carefully reviewed pool of interesting questions and
defensible answer sets. This research pipeline exists to help build that content.

## 2. Purpose of `research/`

`research/` is a **separate, local-first knowledge-acquisition and research pipeline** for
VOYAGER. It is not the game runtime.

Its job is to collect, normalize, preserve, organize, and export factual knowledge that can
later be examined by humans and AI agents to discover good question ideas and build reliable
answer pools. The goal is a reusable, relationship-rich knowledge base, not a flat download
of an encyclopedia.

Examples of useful knowledge:

- Europa is a natural satellite of Jupiter.
- Jupiter is a planet in the Solar System.
- Galileo Galilei is associated with the discovery of Jupiter's four largest moons.
- A record should preserve where its facts came from, not just the final text.

Relationships and provenance matter because isolated entity names are much less useful for
generating varied, cross-domain questions.

The pipeline must not directly modify gameplay data or code unless the project owner
explicitly authorizes a later integration task.

## 3. Repository boundaries

- Godot project (this project): `E:\Krillion\project.godot\`
- Research pipeline: `E:\Krillion\project.godot\research\`
- Original web prototype: `E:\Krillion\voyager\`

**The original web prototype must remain untouched.**

Keep research implementation, temporary downloads, raw responses, databases, logs, and
exports inside the research area unless the owner explicitly approves another location. The
research pipeline is a separate workstream from gameplay milestones; progress in one does not
authorize work in the other.

## 4. Roles and decision authority

| Role | Responsibility |
| --- | --- |
| **User / Project Owner** | Final authority. Approves scope, architecture, implementation stages, and milestone closure. |
| **ChatGPT --- Lead Designer / Foreman** | Product intent, research-pipeline architecture review, scope control, milestone approvals, agent prompts, quality review. |
| **OpenCode --- Implementation Agent** | Implements only the explicitly approved task and files. Inspects the repository, explains changes, runs permitted tests, reports results. |
| **Claude --- Independent Reviewer** | Optional second-opinion review of architecture, code, data quality, and implementation risks. |
| **DeepSeek --- Godot Technical Mentor** | Supports Godot gameplay implementation and instruction; not required for research-pipeline work. |

### Authority rules for implementation agents

1. Do not independently change the approved architecture.
2. Do not expand the task or move to the next milestone without explicit owner approval.
3. Do not modify files outside the authorized scope.
4. Do not claim a test passed unless it was actually run; report the exact command and result.
5. Do not claim a file was created or modified unless the filesystem confirms it.
6. If an architecture conflict, ambiguous requirement, or data-quality concern appears, stop
   and report it rather than silently choosing a design.
7. Never modify the original web prototype as part of research-folder work.
8. Do not edit Godot gameplay files or existing game datasets unless a task explicitly
   authorizes it.

## 5. Approved architecture decisions

These decisions have been reviewed and are constraints unless the project owner explicitly
changes them.

### 5.1 Canonical storage

- SQLite is the intended canonical source of truth for collected entities and relationships.
- JSONL and CSV exports must be **regenerated from SQLite**, not maintained as independent
  append-only sources of truth.
- This lets exports be rebuilt, metadata corrected, and interrupted runs resumed without
  accumulating duplicate records.

### 5.2 Entity identity and categories

A single real-world entity may belong to multiple categories.

- Do not use a schema where `stable_id` alone as the primary key prevents an entity from
  appearing in multiple categories.
- Preferred design: one canonical entity table plus an entity-category association table.
- A simpler composite `(stable_id, category)` design is acceptable only if the owner approves
  the trade-off.

### 5.3 Relationships and provenance

Preserve structured relationships between entities where available, as well as
source/provenance information. Do not reduce the database to a flat list of names and
descriptions. Provenance matters because Wikidata and other sources can be incomplete or
incorrect and will need review.

### 5.4 Wikidata identifiers must be verified

All class and property identifiers currently used by the pipeline have been checked against
the live Wikidata API. Do not change them without new evidence.

**Verified class identifiers:**

| Wikidata ID | Meaning |
| --- | --- |
| `Q6256` | Country |
| `Q3624078` | Sovereign state --- **not** city |
| `Q515` | City |
| `Q16521` | Taxon |
| `Q11344` | Chemical element |
| `Q634` | Planet |
| `Q2537` | Natural satellite |
| `Q2095` | Food |
| `Q7462` | Song dynasty --- **not** food |
| `Q4022` | River |
| `Q8502` | Mountain |
| `Q23442` | Island |
| `Q11173` | Chemical compound |
| `Q8928` | Constellation |
| `Q3863` | Asteroid |
| `Q746549` | Dish |
| `Q116` | Monarch |

**Verified property identifiers:**

| Property | ID | Wikidata label |
| --- | --- | --- |
| Mouth of the watercourse | `P403` | mouth of the watercourse |
| Country | `P17` | country |
| Length | `P2043` | length |
| Administrative territorial entity | `P131` | located in the administrative territorial entity |
| Elevation above sea level | `P2044` | elevation above sea level |
| Area | `P2046` | area |
| Parent taxon | `P171` | parent taxon |
| Taxon rank | `P105` | taxon rank |
| Parent astronomical body | `P397` | parent astronomical body |
| Discoverer or inventor | `P61` | discoverer or inventor |
| Time of discovery or invention | `P575` | time of discovery or invention |

**`P131`, `P276`, and `P706` are not interchangeable:**

- `P131` = located in the administrative territorial entity (a country, province, city, etc.).
- `P276` = location (generic; for non-administrative places and events).
- `P706` = located on or in a physical geographic feature (a mountain range, body of water,
  etc.).

`config/categories.json` currently uses `P131` for the "located in" relationship on mountains
and islands, recording the administrative territory. If the intended relationship is a
physical feature, `P706` is the correct property; if it is a generic location, `P276` is. Any
such change requires owner review. If a human-readable alias is reintroduced for `P131`, name
it `located_in_administrative_entity` rather than the ambiguous `located_in`.

Verify every additional class/property identifier against its actual Wikidata item before
adding it to configuration or query logic. Never infer an identifier's meaning from memory or
a guessed label.

### 5.5 Python and Windows

- Target environment: Windows 11.
- Python is not guaranteed to be preinstalled.
- Documentation must explain installing Python and verifying it from PowerShell.
- Standard-library-only Python is preferred initially to reduce dependencies, unless an
  approved task justifies otherwise.

### 5.6 Data volume and completeness

- Initial target: up to 500 entities per category, configurable.
- This is an initial collection cap, **not** a claim of completeness.
- A target count must never be presented as proof that all relevant entities were collected.

## 6. Wikidata / WDQS operational constraints

Any future network collector must be polite, resumable, and compliant with the source's usage
guidance. Known constraints for the Wikidata Query Service (WDQS):

- Query execution has a 60-second deadline.
- Service usage is rate-limited; avoid rapid repeated requests.
- Do not run parallel WDQS requests from this collector.
- Respect HTTP `429` responses and the `Retry-After` header.
- Use small, deterministic batches.
- Save checkpoints after successful batches so interrupted work can resume.
- Use a meaningful descriptive `User-Agent`. The project owner has supplied a genuine contact
  address, `africajohn67@gmail.com`; the approved User-Agent for R2 network work is
  `VOYAGER-ResearchBot/0.1 (africajohn67@gmail.com)`. Do not invent a different contact or a
  repository URL. This approval covers configuration only: it does **not** authorize
  collectors or live Wikidata collection. R2 tests use mocked transports.
- Prefer deterministic ordering and stable-ID continuation/checkpoint logic over fragile
  OFFSET-only pagination.
- Log requests, retries, failures, and checkpoints sufficiently for later diagnosis.

Before implementing a collector, inspect current official Wikidata/Wikimedia guidance. Do not
assume old rate-limit details are permanent; verify current policy when collector work (R4)
begins. R2 implements the transport rules above but performs no collection.

## 7. Milestone roadmap

R1 is complete. R2 has been authorized and implemented; it is pending review. R3 is not
authorized.

| Milestone | Scope | Authorization |
| --- | --- | --- |
| **R1** | Folder skeleton, configuration, README, `.gdignore`, paths/logging, CLI entry point, root `.gitignore` | Complete |
| **R2** | HTTP layer, caching, rate limiting, policy-compliant requests | Implemented and tested; pending review |
| **R3.1** | Canonical research database foundation (schema, migrations, connection/transaction helpers) | Implemented and tested; pending review |
| **R4** | Geography collector as the first end-to-end collector | Not authorized |
| **R5** | Five additional collectors | Not authorized |
| **R6** | Rebuildable JSONL/CSV exports | Not authorized |
| **R7** | Documentation, Git hygiene, promotion/review workflow | Not authorized |

Geography may eventually include countries, cities, rivers, mountains, islands, and other
reliably classifiable entities. Do not implement this until its milestone is authorized.

NASA data integration is deferred until astronomy coverage from the initial sources has been
evaluated.

## 8. Current implementation (actual files on disk)

Tree of `E:\Krillion\project.godot\research\`:

```text
research/
|-- .gdignore                      # empty marker; tells Godot to ignore this folder
|-- README.md                      # this file
|-- VOYAGER_RESEARCH_README.md     # preserved onboarding/handoff record
|-- config/
|   |-- categories.json            # category and Wikidata class definitions
|   `-- collector.json             # HTTP, cache, and collection settings
|-- scripts/
|   |-- paths.py                   # canonical directory constants
|   |-- logging_setup.py           # console + timestamped file logging
|   |-- main.py                    # argparse CLI entry point
|   |-- config.py                  # collector.json loading + validation (R2)
|   |-- http_cache.py              # SQLite HTTP response cache (R2)
|   |-- rate_limiter.py            # sequential request pacing (R2)
|   |-- http_client.py             # sequential HTTP client, retries, 429 handling (R2)
|   `-- __pycache__/               # generated by Python; ignored by Git
|-- logs/                          # runtime output; ignored by Git
|   `-- run_20261127_144648.log
|-- cache/                         # runtime output; ignored by Git
|   `-- http_cache.sqlite          # created on first R2 client use
|-- checkpoints/                   # runtime output; ignored by Git (empty)
|-- data/
|   |-- raw/                       # runtime output; ignored by Git (empty)
|   |-- processed/                 # runtime output; ignored by Git (empty)
|   `-- exports/                   # runtime output; ignored by Git (empty)
|-- candidates/                    # empty; not part of any approved milestone yet
`-- tests/                         # Python unittest suite for the R2 HTTP layer
    |-- test_config.py
    |-- test_http_cache.py
    |-- test_http_client.py
    `-- test_rate_limiter.py
```

### 8.1 `scripts/paths.py`

Defines `RESEARCH_ROOT` as the parent of the `scripts/` directory (resolved from
`__file__`, so it is independent of the current working directory) and derives:

- `CONFIG_DIR`, `DATA_DIR`, `RAW_DIR`, `PROCESSED_DIR`, `EXPORTS_DIR`
- `CACHE_DIR`, `CHECKPOINTS_DIR`, `LOGS_DIR`

`ensure_dirs()` creates `CONFIG_DIR`, `RAW_DIR`, `PROCESSED_DIR`, `EXPORTS_DIR`, `CACHE_DIR`,
`CHECKPOINTS_DIR`, and `LOGS_DIR` with `parents=True, exist_ok=True`.

### 8.2 `scripts/logging_setup.py`

`setup_logging(verbose=False)` configures the `voyager_research` logger with:

- A file handler writing `logs/run_YYYYMMDD_HHMMSS.log` (UTF-8).
- A console handler.
- Level `DEBUG` when `--verbose` is passed, otherwise `INFO`.
- Format: `%(asctime)s [%(levelname)s] %(message)s`.

### 8.3 `scripts/main.py`

Argparse CLI, `VERSION = "0.1.0"`.

- Global: `--version`, `-v` / `--verbose`.
- Subcommand `collect`: optional `--category <name>`.
- Subcommand `export`: no options yet.
- After parsing, calls `ensure_dirs()` then `setup_logging()`, then dispatches.
- `collect` and `export` currently only log a message and warn that collectors/exporters are
  not implemented yet (R4+ and R6+ respectively).
- With no subcommand, prints help.

Because argparse handles `--help` and `--version` and exits before `ensure_dirs()` /
`setup_logging()`, those invocations do not create a log file. This is expected.

### 8.4 `config/categories.json`

Schema version 1. Six categories, each with `limit: 500`:

- **geography:** `Q6256` country, `Q515` city, `Q4022` river, `Q8502` mountain, `Q23442`
  island.
- **animals:** `Q16521` taxon.
- **science:** `Q11344` chemical element, `Q11173` chemical compound.
- **astronomy:** `Q634` planet, `Q2537` moon (natural satellite), `Q8928` constellation,
  `Q3863` asteroid.
- **food:** `Q2095` food, `Q746549` dish.
- **history:** `Q116` monarch.

Classes marked `relationship_query: true` carry `extra_props` as verified Wikidata property
IDs:

- **river:** `P403`, `P17`, `P2043`
- **mountain:** `P131`, `P2044`
- **island:** `P131`, `P17`, `P2046`
- **taxon:** `P171`, `P105`
- **planet / moon:** `P397`, `P61`, `P575`
- **asteroid:** `P61`, `P575`, `P397`

### 8.5 `config/collector.json`

Schema version 1:

- **http:** `user_agent: VOYAGER-ResearchBot/0.1 (africajohn67@gmail.com)`,
  `timeout_seconds: 60`, `max_retries: 4`, `backoff_base_seconds: 2.0`,
  `backoff_max_seconds: 30.0`, `respect_retry_after: true`, `concurrent_requests: 1`,
  `min_request_interval_seconds: 1.0`, `max_response_bytes: 5000000`.
- **cache:** `ttl_days: 30`, `path: research/cache/http_cache.sqlite`.
- **collection:** `batch_size: 500`, `raw_storage_strategy: individual`,
  `raw_tarball_threshold: 500`.
- **wikidata:** `sparql_endpoint: https://query.wikidata.org/sparql`,
  `api_endpoint: https://www.wikidata.org/w/api.php`.

The approved User-Agent is now written into `collector.json` and is enforced by
`scripts/http_client.py`: callers may pass headers, but the client always restores the
configured `User-Agent`, so it cannot be overridden accidentally. `min_request_interval_seconds`
and `max_response_bytes` are R2 additions; `scripts/config.py` supplies the same defaults when an
older config omits them.

### 8.6 Root `.gitignore`

`E:\Krillion\project.godot\.gitignore` was extended (not replaced) with:

```text
# --- Research Infrastructure ---
research/cache/
research/checkpoints/
research/logs/
research/data/raw/
research/data/processed/
research/data/exports/
# --- Python ---
__pycache__/
*.py[cod]
```

Note: there is currently no `.git` directory in `E:\Krillion\` or
`E:\Krillion\project.godot\`, so these rules are not yet active in a repository.

### 8.7 R1 CLI logging proof

`research/logs/run_20261127_144648.log` records:

```text
2026-11-27 14:46:48,455 [INFO] Starting collection for category: all
2026-11-27 14:46:48,455 [WARNING] Collectors are not implemented yet (R4+).
```

This confirms the `collect` path and file logging work. No collectors exist yet.

### 8.8 R2 HTTP infrastructure

R2 adds four reusable standard-library modules under `research/scripts/`. They contain no
Wikidata query logic and do not read or write the future canonical entity database.

**`scripts/config.py`** --- loads and validates `config/collector.json`:

- Rejects a missing/invalid file, a non-object root, `schema_version != 1`, missing sections,
  an empty User-Agent, non-positive timeouts, negative retries/backoff, and
  `concurrent_requests != 1`.
- Applies defaults for the optional R2 keys (`min_request_interval_seconds = 1.0`,
  `max_response_bytes = 5_000_000`, `respect_retry_after = true`, `concurrent_requests = 1`).
- `resolve_project_path()` resolves configured relative paths against the Godot project root
  (derived from `paths.RESEARCH_ROOT`), so `cache.path` no longer depends on the process working
  directory. `collector_cache_path()` returns the absolute cache file path.

**`scripts/http_cache.py`** --- a SQLite response cache at `research/cache/http_cache.sqlite`:

- Table `http_cache` keyed by a SHA-256 of `METHOD\nURL\nAccept`.
- Stores status, headers, raw body, `created_at`, and `expires_at`; uses WAL mode.
- `get()` treats expired entries as misses unless `allow_stale=True`; `set()`, `delete()`,
  `clear()`, `purge_expired()` and `stats()` support inspection and cleanup.
- Freshness honours `Cache-Control: no-store` / `no-cache` / `max-age`, `Expires`, and `Age`.
  The configured `cache.ttl_days` is an upper bound. Conditional revalidation is not implemented,
  so `no-cache` is treated as non-cacheable.
- This cache is deliberately separate from the future canonical entity database (R3).

**`scripts/rate_limiter.py`** --- enforces `http.min_request_interval_seconds` between request
starts. The client is sequential; the limiter also uses a lock so it stays safe if reused.

**`scripts/http_client.py`** --- `HttpClient` and `build_http_client()`:

- Synchronous, sequential `GET` only, restricted to absolute `http`/`https` URLs.
- Sends the configured User-Agent (not overridable), `Accept`, and `Accept-Encoding: identity`;
  the transport timeout is `http.timeout_seconds`.
- Cache lookup happens before any request; successful `200` responses are cached subject to the
  freshness rules above. Cache hits/misses and requests are logged through the
  `voyager_research.http` logger.
- Retries transient failures (`URLError`, timeouts, connection errors, HTTP
  `408/425/429/500/502/503/504`) up to `max_retries`, with exponential backoff capped at
  `backoff_max_seconds`. For `429`/`503` it honours `Retry-After` (delta-seconds or HTTP-date)
  when `respect_retry_after` is true.
- Non-retryable HTTP errors raise `HttpClientError` immediately; exhausted retries raise
  `HttpTimeoutError` or `HttpRetryExhaustedError`. Responses larger than `max_response_bytes`
  raise `HttpResponseTooLargeError`.
- `build_http_client()` assembles the cache, limiter, and client from `collector.json`.

R2 does **not** wire the client into `main.py`, and no collector, SPARQL query, bulk download,
entity store, or export exists. `main.py collect` still logs the "not implemented" warning.

### 8.9 R2 automated tests

`research/tests/` contains a standard-library `unittest` suite using mocked transports only; no
real Wikidata or other network requests are made. Coverage includes:

- **`test_config.py`:** real config validity and approved User-Agent, cache path resolution,
  missing/invalid files, schema/version and field validation, R2 defaults, project-root path
  resolution.
- **`test_http_cache.py`:** set/get, expiry, stale access, purge, stats, persistence, clear,
  Accept-sensitive keys, header normalization, and `Cache-Control`/`Expires`/`Age` TTL rules.
- **`test_rate_limiter.py`:** first request, minimum interval, elapsed interval, zero interval,
  invalid input.
- **`test_http_client.py`:** successful GET and JSON parsing, cache hit/miss/expiry,
  `no-store`, timeouts, `URLError` recovery, `429` with numeric and HTTP-date `Retry-After`,
  retry exhaustion, non-retried `404`, `503` recovery, size limits, cache/retry logging,
  User-Agent enforcement, Accept-sensitive cache keys, and URL validation.

Run from the project root:

```powershell
python -m unittest discover -s research\tests -p "test_*.py" -v
```

Latest result: **56 tests, all passing** (no failures, no errors, no skips).

## 9. Running the CLI on Windows

All commands below are run from the project root in PowerShell:

```powershell
cd E:\Krillion\project.godot
```

Check Python:

```powershell
python --version
```

If Python is missing, install it from <https://www.python.org/downloads/> (tick "Add
python.exe to PATH" during setup), reopen PowerShell, and re-run `python --version`. The `py`
launcher is an alternative if available: `py --version`. R1 and R2 use only the standard library,
so no `pip install` is required.

Run the CLI:

```powershell
python research\scripts\main.py --help
python research\scripts\main.py --version
python research\scripts\main.py collect
python research\scripts\main.py collect --category geography
python research\scripts\main.py -v collect
python research\scripts\main.py export
```

Run the R2 test suite:

```powershell
python -m unittest discover -s research\tests -p "test_*.py" -v
```

Relative paths used by the pipeline:

- Config: `research\config\categories.json`, `research\config\collector.json`
- Logs: `research\logs\`
- Cache: `research\cache\` (HTTP cache file: `research\cache\http_cache.sqlite`)
- Checkpoints: `research\checkpoints\`
- Data: `research\data\raw\`, `research\data\processed\`, `research\data\exports\`

`paths.py` resolves the directory constants from its own location, so they work regardless of the
current directory. R2's `config.resolve_project_path()` likewise resolves the configured
`cache.path` against the Godot project root, so the cache location no longer depends on the
process working directory.

## 10. Current limitations and known issues

These are observations about the existing R1 + R2 state; they do not change the authorized scope.

1. **No collectors, entity database, or exporters exist.** `collect` and `export` remain stubs
   that only log. R2 added a reusable HTTP client, cache, rate limiter, and configuration loader,
   but nothing calls the client yet. No SPARQL, Wikidata collection, bulk download, entity
   storage, or JSONL/CSV export has been implemented.
2. **The R2 HTTP client is not wired into the CLI.** There is no command that performs a live
   request. R2 tests use mocked transports exclusively.
3. **Caching has no conditional revalidation.** `no-cache` responses are simply not stored, and
   expired entries are re-fetched in full.
4. **`research/candidates/` remains empty** and is not part of an approved milestone yet.
5. **No Git repository is initialized**, so ignore rules are currently inert.
6. **`VOYAGER_RESEARCH_README.md` is a preserved historical handoff.** It still contains the
   old `E:\Krillion\voyager-godot\` path and says the README was missing. Treat this
   `README.md` as the current documentation; the historical file must not be modified or
   deleted without owner approval.
7. **R2 awaits owner/ChatGPT review.** R3 (canonical SQLite entity store) is not authorized.

## 11. Working protocol for implementation agents

At the start of a task:

1. Read this README completely.
2. Inspect the actual repository and relevant files.
3. Report the current state and any discrepancy between documentation and the filesystem.
4. Restate the exact authorized scope and list the files that would be changed.
5. Wait for approval if the task has not already been explicitly authorized.

During implementation:

- Make the smallest coherent change that satisfies the approved task.
- Keep unrelated work out of the change.
- Avoid destructive edits and broad refactors.
- Do not silently overwrite user data, raw source responses, databases, or configuration.
- Explain meaningful design choices briefly so the owner can learn and review them.

At completion, report:

1. Exact files created, modified, and deleted.
2. What changed in each file.
3. Commands actually run.
4. Test results, including failures and warnings.
5. Manual steps the owner must perform.
6. Known limitations and unresolved questions.
7. Confirmation that no out-of-scope files were changed.

Do not advance to the next milestone automatically.

## 12. Next step

R1–R3 are complete. R4.1 (question/answer-set data model) is implemented and tested.
**Do not start R4.2** until R4.1 is reviewed and explicitly authorized.

## 13. R4 question-first architecture

R4 shifts the pipeline from general collection to question-first answer-set curation.
The answer set is the primary product; the entity database is a supporting knowledge layer.

### 13.1 Migration v3

Additive migration adding five tables:

- `questions` — stable prompt identity, status (`draft`/`active`/`archived`), description.
- `answer_set_versions` — one question to many versions; unique `(question_id, version_number)`;
  status (`draft`/`review`/`approved`/`archived`); change note.
- `answers` — belongs to a version; canonical text, normalized text (unique per version),
  optional entity link, `is_selected_gem`, `sort_order`.
- `answer_aliases` — legitimate alternative names per answer; collision-checked against
  answers and aliases within the same version.
- `answer_sources` — provenance links with `relation_type` (`supports`/`discovered_by`/`verifies`)
  and optional notes; unique `(answer_id, source_id, relation_type)`.

### 13.2 Question and answer-set management (`scripts/questions.py`)

- Questions: create, get, list, update, delete.
- Versions: create (sequential, never reused), get, list, status transitions, change note,
  delete (non-approved). Approved versions are immutable.
- Answers: create, get, list (ordered), update, delete; duplicate normalized text rejected;
  at most one selected gem per version.
- Aliases: create, get, delete; collision with answers/aliases in the same version rejected.
- Provenance: associate/remove sources, get sources for answer, get answers for source.

### 13.3 Version immutability

Draft and review versions are editable. Approved versions cannot be modified: answers, aliases
and provenance must not be silently changed. Changes to an approved version require creating a
new version. Archiving preserves contents. Version numbers are sequential per question, unique
and never reused (tracked via `questions.next_version_number`).

### 13.4 Aliases versus autocorrect

Aliases are explicitly curated legitimate alternative names (e.g. common vs. scientific name).
They are not generated from spelling similarity. Alias collision checks prevent an alias from
matching another answer's canonical text or another alias within the same version. Fuzzy
matching and autocorrect are deliberately deferred.

### 13.5 Deferred to later R4 phases

- R4.2+: collection of candidate answers from sources, normalization/deduplication,
  rarity/familiarity measurement, curation and gem selection, game-ready exports.
- No LLM calls, no fuzzy matching, no gem selection algorithm in R4.1.

## 14. Next step

R4.1 is complete and tested (262 tests, all passing). Await owner review before R4.2.
R4.2 will build candidate discovery and aggregation on top of this data model.

---

**End of README.**
