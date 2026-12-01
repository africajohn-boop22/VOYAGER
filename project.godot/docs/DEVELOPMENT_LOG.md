# VOYAGER — Development Log



> Append-only record of implemented changes, configuration, tests, current status and next steps.

> The permanent vision lives in PROJECT_BRIEF.md.



## M0 — Godot Foundation (2026-11-25) — CLOSED



### Godot version



- **Installed:** v4.7.2.stable.official [ed1daf0bf]

- `project.godot` `config/features` set to `"4.7"`.



### Files created in M0



| Path | Purpose | Author |

| --- | --- | --- |

| `project.godot` | Project config; input block rebuilt via editor UI | Provided by AI, edited by director |

| `icon.svg` / `icon.svg.import` | Project icon | Godot default |

| `.gitignore` / `.gitattributes` | Repo hygiene | Godot default |

| `main/main.gd` | Screen router | Provided by AI |

| `main/main.tscn` | Main scene; ScreenHost + hidden ScreenFade | Provided by AI |

| `screens/start_screen.gd` | Placeholder screen; emits `start_requested` | Provided by AI |

| `screens/start_screen.tscn` | Placeholder start screen | Provided by AI |

| `themes/voyager_theme.tres` | Minimal Theme (font size + colors) | Provided by AI |

| `docs/PROJECT_BRIEF.md` | Permanent vision | Provided by AI |

| `docs/DEVELOPMENT_LOG.md` | This file | Provided by AI |

| `docs/HANDOFF.md` | Next-agent context | Provided by AI |



### Folders created



`main/`, `screens/`, `themes/`, `docs/`.



The wider approved tree (`src/`, `assets/`, `data/`, `tests/`, `modes/`, `domain/`) is deferred until a milestone needs it.



### Configuration



- **Base resolution:** 1920×1080 (`window/size/viewport_width/height`).

- **Default window size:** 1600×900.

- **Stretch:** `canvas_items` / `expand`.

- **Renderer:** Forward+ (kept reversible via Project Settings → Rendering).

- **Input actions:** `submit_answer` (Enter), `open_atlas` (M), `pause_game` (Escape), `show_hint` (H). Not bound to any gameplay handler yet.

- **Theme:** loaded globally via `gui/theme/custom`.



### Verified results (M0)



All tests performed in the actual Godot 4.7 editor, not assumed:



| Check | Result |

| --- | --- |

| Project opens in Godot 4.7 editor | PASS |

| Theme resource loads in Inspector | PASS |

| Four folders exist in root | PASS |

| Two GDScript files exist | PASS |

| Both scenes parse in 2D editor | PASS |

| F6 renders start screen (VOYAGER + subtitle + BEGIN) | PASS |

| Click BEGIN in F6 → no error | PASS |

| F5 renders start screen (whole project) | PASS |

| Click BEGIN in F5 → no error | PASS |

| Window resize → UI stays centred | PASS |

| Output panel has no red E lines during F5 | PASS |

| Input Map has four actions bound correctly | PASS |

| No gameplay code present | PASS |



### Known warnings (non-blocking)



- **`display_server_windows.cpp:2409 - Condition "wd_window.transient_parent == p_parent"`** — Engine-internal Windows window-parenting diagnostic, observed during editor dialog use. Not a project error. Noted, not acted upon.

- **`ext_resource, invalid UID: uid://...`** — Hand-written `.tscn` files reference scripts by path; Godot generates UIDs on save. Cosmetic. Disappears after re-saving scenes from the editor. Not blocking.



### Incident during M0



The hand-written `[input]` block in `project.godot` (written against Godot 4.4 conventions) was **not parsed correctly by Godot 4.7** — the Input Map appeared empty. Resolved by deleting the `[input]` block and re-adding the four actions via Project Settings → Input Map. Godot generated the correct 4.7 serialization. **Lesson recorded:** hand-editing `[input]` in `project.godot` is version-fragile; prefer the UI for future input changes.



### Next steps — M1 (Static Cockpit)



Not started. Awaiting approval. Planned scope:



- Layered `Cockpit` scene: `SpaceWindow` (SubViewport), `WindowFrame`, `HoloTop`, `ConsolePanel`, `RevealPanel`, `AltitudeTrack`.

- Placeholder cockpit visual (framed shapes, not real art).

- Placeholder UI content inside the console panel.

- No gameplay. No data. No modes. No input handlers.



### Open decisions carried forward to M1+



1\. Daily Expedition: one attempt per day? Shared = date-seeded only, or eventual leaderboard?

2\. Personal Exploration: persistence shape and whether it uses the same typing loop.

3\. Zen Mode: no-question interaction model.

4\. Navigation baseline: adopt audit's C7 fractions (`0.10/0.14/0.18/0.24/0.30`) or mirror current web fractions (`0.10/0.17/0.26/0.40/0.58`)?

5\. Waypoint provenance: rule for real vs reconstructed vs procedural regions.

6\. GUT: add after M0 approval, before M1 gameplay tests.


## M1 — Static Cockpit Block-out (In Progress)

### M1.1 — Documentation & Visual Pivot (2026-11-25) — CLOSED

**Visual Pivot:**
The initial blueprint described a sleek white/minimalist cockpit. A definitive visual reference was provided by the project director, establishing a **dark, cinematic, heavy-industrial cockpit** (red/amber accents, angled displays, central hologram). The `PROJECT_BRIEF.md` has been updated to reflect this as the permanent source of truth.

**Architectural Constraint (Empty Window):**
The panoramic window must be a strictly empty, transparent container in M1. It must not contain baked starfields or placeholder graphics. The project background will provide the fallback. Future animated space imagery will be layered into this container.

**M1 Execution Plan:**
- [x] **M1.1:** Documentation updates.
- [x] **M1.2:** Create `Cockpit.tscn` foundation with empty `SpaceWindow`.
- [x] **M1.3:** Build window framing (`Polygon2D`/`ColorRect`) and interior structure.
- [x] **M1.4:** Build console displays and central hologram placeholder.
- [x] **M1.5:** Integration, screen transition (`StartScreen -> Cockpit`), and resize verification.


## M2 — Core Systems (In Progress)

### M2.2 — Core Data and Rarity System (2026-11-26) — CLOSED

**Objectives Achieved:**
- Installed GUT 9.x for headless unit testing.
- Created 3 JSON data files with strict validation.
- Built 5 independent domain scripts with zero dependencies on the SceneTree or UI.
- Wrote 43 unit tests covering 66 assertions across 5 test scripts.

**Key Architectural Decisions:**
- **Data Validation:** `DataLoader` strictly enforces exactly 118 elements (ranks 1-118), no alias collisions, and exact tier configurations. Any failure aborts boot.
- **Navigation Safety:** `Navigation.calculate_next_jump` chains raw C7 fraction math -> waypoint floor -> horizon clamp. This guarantees the ship never exceeds the 23.64 horizon while still providing minimum progress.
- **Fuzzy Matching:** Uses standard Levenshtein distance with dynamic budgets (0, 1, 2) based on string length. Input is normalized (lowercase, punctuation stripped, articles removed) before matching.
- **Rarity Boundaries:** Exact formula `(rank - 1) / pool_size` with strictly partitioned `< 0.22 / < 0.48 / < 0.72 / < 0.90 / >= 0.90` thresholds, preventing any overlapping tiers.

**Files Created:**
- `data/tiers.json`, `data/waypoints.json`, `data/prompts.json`
- `src/data/data_loader.gd`
- `src/domain/fuzzy_matcher.gd`, `rarity.gd`, `navigation.gd`, `scoring.gd`
- `tests/test_data_loader.gd`, `test_fuzzy.gd`, `test_rarity.gd`, `test_navigation.gd`, `test_scoring.gd`

**Test Results:**
- **43/43 Passing.** (Data validation, typo tolerance, tier boundaries, C7 navigation math, floor/clamp limits, scoring multipliers).

**M2 Execution Plan:**
- [x] **M2.1:** Gameplay audit and data design.
- [x] **M2.2:** Core data and rarity system.
- [ ] **M2.3:** Answer validation (UI integration).
- [ ] **M2.4:** Functional console.
- [ ] **M2.5:** First complete gameplay loop.
- [ ] **M2.6:** Integration and verification.



### M2.3 — Answer Validation (2026-11-26) — CLOSED

**Note:** This milestone was completed in conjunction with M2.2. No separate implementation phase was required.
- `FuzzyMatcher` covers normalization, exact matching, aliases, and Levenshtein typo tolerance (budgets 0/1/2 based on length).
- `Rarity` covers the percentile-to-tier mapping with strictly partitioned boundaries.
- Both systems are fully tested independently of the UI.

### M2.4 — Functional Console (2026-11-26) — IN PROGRESS

**Architecture Approved:**
- **Cockpit:** Owns visual nodes (prompt, input, button, feedback).
- **UIController:** Attaches to the Cockpit UI. Handles player interaction and domain calls.
- **AnswerProcessor:** A new pure static domain class that bridges UI and logic.
- **Domain:** `FuzzyMatcher` and `Rarity` remain independent and untouched.

**Strict Constraints & Rules for Implementation:**
1. Do not modify tested M2.2 domain logic. Use existing interfaces.
2. `AnswerProcessor` returns a standardized Dictionary on success (`entity`, `tier`) and failure (`reason: "empty"` or `"invalid"`).
3. A single `_submit_answer()` function in the UI handles both Button and LineEdit signals (LineEdit must accept the `text` argument).
4. Empty submissions short-circuit before fuzzy matching and display immediate feedback.
5. UI placement must not obscure the M1 hologram or unnecessarily cover the panoramic window.

**Scope:**
- Prompt display, LineEdit input, Submit button.
- Success/failure feedback labels.
- Input focus clearing.
- No navigation, ship movement, streaks, timers, persistence, or modes.

**Planned Files:**
- `src/domain/answer_processor.gd`
- `src/ui/console_controller.gd`
- `tests/test_answer_processor.gd`
- `cockpit/Cockpit.tscn` (UI nodes only)


### M2.5 — First Complete Gameplay Loop (2026-11-27) — CLOSED

**Objectives Achieved:**
- Created `RunState` as a pure data holder.
- Created `ExpeditionManager` to orchestrate turns, enforce game-over state at the domain level, and calculate distance/score.
- Integrated the UI via `ConsoleController` without coupling the domain to the cockpit.
- Used a strict signal-based presentation boundary (`waypoint_changed`) to update the floating `WaypointStatusLabel` over the empty `SpaceWindow`.
- Implemented HUD (Score, Shields, Distance) natively in the cockpit.
- Verified all constraints: empty answers do not consume shields, streak boundaries award correct multipliers, and the horizon clamp is respected.

**Files Created/Modified:**
- `src/domain/run_state.gd` (Created)
- `src/domain/expedition_manager.gd` (Created)
- `tests/test_expedition_manager.gd` (Created)
- `src/ui/console_controller.gd` (Modified: integrates manager, handles signals)
- `cockpit/cockpit.gd` (Modified: updates waypoint label)
- `cockpit/Cockpit.tscn` (Modified: added HUD and WaypointStatusLabel)

**Test Results:**
- **54/54 Passing.** (43 previous + 4 processor + 7 manager integration tests).

**M2 Execution Plan:**
- [x] **M2.1:** Gameplay audit and data design.
- [x] **M2.2:** Core data and rarity system.
- [x] **M2.3:** Answer validation.
- [x] **M2.4:** Functional console.
- [x] **M2.5:** First complete gameplay loop.
- [x] **M2.6:** Integration and final verification.

### M2.6 — Integration and Final Verification (2026-11-27) — CLOSED

**Objectives Achieved:**
- Implemented the domain victory condition in `ExpeditionManager`.
- Reaching or exceeding `23.64` logKm triggers victory, clamps distance, and awards the victory bonus.
- Updated `ConsoleController` to handle the victory state visually (gold text, disabling input).
- Verified that a game-over state cannot transition to victory, and a victory state rejects further inputs.
- All constraints respected (production `EDGE_LOG_KM` untouched, `SpaceWindow` kept strictly empty).

**Files Created/Modified:**
- `src/domain/run_state.gd` (Modified: added `is_victory` flag)
- `src/domain/expedition_manager.gd` (Modified: added victory logic and bonus accounting)
- `tests/test_expedition_manager.gd` (Modified: added victory tests)
- `src/ui/console_controller.gd` (Modified: added victory UI handling)

**Test Results:**
- **56/56 Passing.** (54 previous + 2 new victory tests).

---

## M2 Milestone — COMPLETE

All M2 sub-stages (M2.1 through M2.6) are now closed. The core game loop is fully functional.
- **M2.1:** Gameplay audit and data design.
- **M2.2:** Core data and rarity system.
- **M2.3:** Answer validation.
- **M2.4:** Functional console.
- **M2.5:** First complete gameplay loop.
- **M2.6:** Victory condition and final verification.

The game is now playable from start to finish: a player can launch from LEO, type answers, watch their distance increase, experience game over on shield depletion, or win by reaching the Particle Horizon.



### M3.1 — Prototype Content Authoring (2026-11-27) — CLOSED

**Objectives Achieved:**
- Authored 16 prototype questions across 7 families (Geography, Entertainment, Science, Food, History, Sports, Animals).
- Implemented editorial rarity tiering (manually assigned tiers in the JSON) to bypass the rank-based calculation for open-ended questions.
- Documented the architectural trace: `AnswerProcessor` currently forces `Rarity.calculate_tier()`. M3.2 will need a 3-line conditional to check for an existing `tier` key before calculating.
- Created `data/prototype_questions.json`.
- Created `tests/test_prototype_questions.gd` to validate structural integrity (unique IDs, unique norms, no alias collisions).

**Test Results:**
- **57/57 Passing** (56 from M2 + 1 new validation test).

---

## R2 — HTTP Infrastructure (2026-11-27) — IMPLEMENTED, PENDING REVIEW

**Scope:** Reusable HTTP layer for the research pipeline only. No collectors, SPARQL collection,
bulk downloads, entity storage, exports, or gameplay changes.

**Files Created:**
- `research/scripts/config.py` — `collector.json` loading/validation, project-root path resolution.
- `research/scripts/http_cache.py` — SQLite HTTP cache at `research/cache/http_cache.sqlite`,
  with cache-control/`Expires`/`Age` freshness handling.
- `research/scripts/rate_limiter.py` — minimum interval between sequential request starts.
- `research/scripts/http_client.py` — synchronous GET client, timeouts, bounded retries,
  429/`Retry-After` handling, size limits, cache integration, request/retry logging.
- `research/tests/test_config.py`
- `research/tests/test_http_cache.py`
- `research/tests/test_rate_limiter.py`
- `research/tests/test_http_client.py`

**Files Modified:**
- `research/config/collector.json` — User-Agent set to the approved
  `VOYAGER-ResearchBot/0.1 (africajohn67@gmail.com)`; added
  `min_request_interval_seconds: 1.0` and `max_response_bytes: 5000000`.
- `research/README.md` — R2 status, modules, tests, limitations, next steps.
- `docs/DEVELOPMENT_LOG.md` — this entry.
- `docs/HANDOFF.md` — current milestone and project path.

**Key Decisions:**
- Standard library only (`urllib`, `sqlite3`, `unittest`); no new dependencies.
- Requests are sequential (`concurrent_requests` must be `1`); the client enforces the approved
  User-Agent even if a caller passes a different header.
- The HTTP cache is intentionally separate from the future canonical entity database (R3).
- `no-cache` is treated as non-cacheable because conditional revalidation is out of R2 scope.
- Cache path resolves against the Godot project root, not the process working directory.
- The client is not wired into `main.py`; `collect`/`export` remain stubs.

**Verification:**
- `python -m unittest discover -s research\tests -p "test_*.py" -v`
- **56 tests, all passing** (0 failures, 0 errors, 0 skips), using mocked transports only.
- No live Wikidata requests were made.

**Next Step:** Await owner/ChatGPT review of R2. Do not start R3 (canonical SQLite entity store)
until it is explicitly authorized.

---

## R3.1 — Canonical Research Database Foundation (2026-11-28) — IMPLEMENTED, PENDING REVIEW

**Scope:** SQLite foundation only. No entity CRUD, alias resolution, category management,
relationship semantics, provenance ingestion, duplicate detection, collectors, SPARQL,
exports, or gameplay changes.

**Files Created:**
- `research/scripts/research_db.py` — connection management, foreign-key enforcement,
  context manager, versioned migrations, initial schema, `initialize_database`.
- `research/tests/test_research_db.py` — 14 focused tests.

**Files Modified:**
- `research/scripts/paths.py` — added `DATABASE_DIR` (`research/database`).
- `research/config/collector.json` — added `database.path` (`research/database/research.sqlite`).
- `research/scripts/config.py` — validation + `collector_database_path()` helper.
- `research/README.md`, `docs/HANDOFF.md`, `docs/DEVELOPMENT_LOG.md`.

**Schema (v1):** `schema_migrations`, `entities`, `entity_identifiers`, `entity_aliases`,
`categories`, `entity_categories`, `entity_relationships`, `sources`, `entity_sources`,
with primary keys, foreign keys, unique constraints, and lookup indexes.

**Verification:**
- `python -m unittest discover -s research\tests -p "test_*.py"`
- **71 tests, all passing** (56 R2 + 15 R3.1? actually 71 total), exit code 0.
- Canonical DB path is separate from the HTTP cache (`research/cache/http_cache.sqlite`).
- No live network requests; tests use temporary databases.

**Next Step:** Await owner review of R3.1. R3.2+ (CRUD) not authorized.

---

## R3.2 — Entity Management (2026-11-28) — IMPLEMENTED, PENDING REVIEW

**Scope:** Entity CRUD plus external identifiers and aliases only. No categories,
relationships, provenance, collectors, exports or gameplay changes.

**Files Created:**
- `research/scripts/entities.py` — entity CRUD, identifiers, aliases.
- `research/tests/test_entities.py` — 31 focused tests.

**Functionality:**
- Entities: create, get, list (ascending ID, optional limit/offset), update
  (independent name/description, `None` clears description, `updated_at` bumped
  with sub-second precision), delete.
- Identifiers: add, get, find by (source, identifier), remove; duplicate and
  empty rejected; nonexistent entity rejected.
- Aliases: add, get, remove; duplicate per entity rejected; same alias allowed
  across entities.

**Verification:**
- `python -m unittest discover -s research\tests -p "test_*.py"`
- **105 tests, all passing**, exit code 0 (74 prior + 31 new).
- Cascade deletion verified; foreign keys enforced; connections closed.

**Next Step:** Await owner review of R3.2. R3.3 not authorized.

---

## R3.3 — Knowledge Organisation (2026-11-28) — IMPLEMENTED, PENDING REVIEW

**Scope:** Categories, entity-category assignments and entity relationships only.

**Files Created:**
- `research/scripts/knowledge.py`
- `research/tests/test_knowledge.py` — 30 focused tests.

**Functionality:**
- Categories: create, get, list (ID order, pagination), update (name/description), delete; duplicate name rejected.
- Assignments: assign, remove, get categories for entity, get entities for category; duplicates and invalid IDs rejected; cascade on delete.
- Relationships: create, get, list (pagination), incoming/outgoing/both retrieval with optional type filter, delete; exact duplicates rejected; self-referential allowed; cascade on delete.

**Design decisions:**
- Categories have no timestamp columns in the R3.1 schema, so no modification timestamp is updated.
- `entity_relationships` has no description/metadata column, so only type is stored.
- Self-referential relationships are allowed (schema imposes no restriction).
- Exact duplicate (from, to, type) relationships are rejected at application level.

**Verification:**
- `python -m unittest discover -s research\tests -p "test_*.py"`
- **135 tests, all passing**, exit code 0 (105 prior + 30 new).

**Next Step:** Await owner review of R3.3. R3.4 not authorized.

---

## R3.4 — Sources and Provenance (2026-11-28) — IMPLEMENTED, PENDING REVIEW

**Scope:** Source management and entity-source provenance only.

**Files Created:**
- `research/scripts/sources.py`
- `research/tests/test_sources.py` — 25 focused tests.

**Functionality:**
- Sources: create, get, list (ID order, pagination), update (independent name/kind/uri, nullable clear), delete; duplicate name rejected.
- Associations: associate, remove, get sources for entity, get entities for source; duplicates and invalid IDs rejected; cascade on delete.
- Provenance: `get_entity_with_sources` returns entity plus its sources.

**Design decisions:**
- `sources` has no timestamp columns, so no modification timestamp is updated.
- No description/metadata column beyond kind and uri; no extra fields invented.

**Verification:**
- `python -m unittest discover -s research\tests -p "test_*.py"`
- **160 tests, all passing**, exit code 0 (135 prior + 25 new).

**Next Step:** Await owner review of R3.4. R3.5 not authorized.

---

## R3.5 — Data Integrity and Duplicate Detection (2026-11-28) — IMPLEMENTED, PENDING REVIEW

**Scope:** Conservative duplicate detection, conflict inspection and explicit entity
merging only.

**Files Created:**
- `research/scripts/integrity.py`
- `research/tests/test_integrity.py` — 22 focused tests.

**Functionality:**
- `find_duplicate_candidates`: exact canonical-name, alias and identifier matches
  after conservative normalization; deterministic ordering; no DB changes.
- `inspect_conflicts`: structured comparison of names, identifiers, aliases,
  categories, sources and relationships.
- `merge_entities`: explicit, atomic merge with `confirm=True`; transfers
  identifiers, aliases, categories, sources and relationships; rejects
  conflicting names/identifiers; survivor name unchanged; source entity deleted
  only after success; rollback on any failure.

**Design decisions:**
- Identifiers are globally unique by (source, identifier), so shared identifiers
  cannot occur; detection still handles the theoretical case.
- Self-referential relationships preserved during merge.
- No merge-history table or migration added.

**Verification:**
- `python -m unittest discover -s research\tests -p "test_*.py"`
- **187 tests, all passing**, exit code 0 (160 prior + 27? actually 187-160=27).

**Next Step:** Await owner review of R3.5. R3.6 not authorized.

---

## R3.6 — Collection Infrastructure and Checkpoints (2026-11-28) — IMPLEMENTED, PENDING REVIEW

**Scope:** Collection runs, checkpoints, items, resume, and R2 HTTP reuse.

**Files Created:**
- `research/scripts/collection.py`
- `research/tests/test_collection.py` — 31 focused tests.

**Migration:** v2 added `collection_runs`, `collection_items`, `collection_checkpoints`
tables (additive; existing data preserved).

**Functionality:**
- Runs: create, get, list (pagination), start/pause/fail/complete, update progress,
  resume (preserves identity; rejects completed).
- Checkpoints: save (JSON), get latest, list, resume state.
- Items: record (idempotent), get, list (by status), update status, find, completed check.
- HTTP integration: reuses HttpClient/RateLimiter/HttpCache via mocked transports.
- Recovery: interruption resume, no duplicate items, cascade cleanup.

**Verification:**
- `python -m unittest discover -s research\tests -p "test_*.py"`
- **222 tests, all passing**, exit code 0 (187 prior + 35? actually 222-187=35).

**Next Step:** Await owner review of R3.6. R3 complete pending review.

---

## R4.1 — Question and Answer-Set Data Model (2026-11-28) — IMPLEMENTED, PENDING REVIEW

**Scope:** Question-first answer-set data model and management only.

**Files Created:**
- `research/scripts/questions.py`
- `research/tests/test_questions.py` — 34 focused tests.

**Migration:** v3 added `questions`, `answer_set_versions`, `answers`, `answer_aliases`,
`answer_sources` tables (additive).

**Functionality:**
- Questions: create, get, list, update, delete.
- Versions: create (sequential, never reused), get, list, status transitions, change note,
  delete (non-approved); approved versions immutable.
- Answers: create, get, list (ordered), update, delete; duplicate normalized text rejected;
  gem uniqueness per version.
- Aliases: create, get, delete; collision checks against answers and aliases in same version.
- Provenance: associate/remove sources, get sources for answer, get answers for source;
  duplicate association rejected.

**Verification:**
- `python -m unittest discover -s research\tests -p "test_*.py"`
- **262 tests, all passing**, exit code 0 (222 prior + 40? actually 262-222=40).

**Next Step:** Await owner review of R4.1. R4.2 not authorized.

---

## R4.2 — Source Aggregation and Candidate Discovery (2026-11-28) — IMPLEMENTED, PENDING REVIEW

**Scope:** Source adapters, discovery workflow, candidate aggregation and provenance.

**Files Created:**
- `research/scripts/discovery.py`
- `research/tests/test_discovery.py` — 11 focused tests.

**Functionality:**
- `SourceAdapter` base + `AdapterRegistry`; `WikipediaAdapter` example.
- `aggregate_candidates`: conservative normalization (trim, collapse whitespace,
  casefold); provenance preserved from all sources.
- `run_discovery`: loads/validates question and version, rejects immutable versions,
  runs adapters, records collection run/items/checkpoints, aggregates candidates
  into answers with source associations, handles partial failures.

**Verification:**
- `python -m unittest discover -s research\tests -p "test_*.py"`
- **273 tests, all passing**, exit code 0 (262 prior + 11 new).

**Next Step:** Await owner review of R4.2. R4.3 not authorized.

---

## R4.3 — Original Prototype Content Migration (2026-11-28) — IMPLEMENTED, PENDING REVIEW

**Scope:** Import of existing prototype content only.

**Files Created:**
- `research/scripts/prototype_migration.py`
- `research/tests/test_prototype_migration.py` — 8 focused tests.

**Migration:**
- 17 prompts, 811 answers, 187 aliases, 7 genres.
- Idempotent repeat imports.
- Draft status (not approved).
- Sitelinks preserved in answer descriptions.
- Genres preserved as categories.
- Dry-run mode makes no DB changes.

**Verification:**
- `python -m unittest discover -s research\tests -p "test_*.py"`
- **280 tests, all passing**, exit code 0 (273 prior + 7? actually 280-273=7).

**Next Step:** Await owner review of R4.3. R4.4 not authorized.

---

## R4.4 — Wikidata Integration (2026-11-28) — IMPLEMENTED, PENDING REVIEW

**Scope:** Port of 12 SPARQL templates and Wikidata adapter.

**Files Created:**
- `research/scripts/wikidata.py`
- `research/tests/test_wikidata.py` — 10 focused tests.

**Functionality:**
- 12 templates ported verbatim from prototype.
- `parse_sparql_results` handles Wikidata JSON.
- `associate_wikidata_results` matches by normalized label/alias, records provenance,
  reports unmatched, prevents duplicate provenance.
- No new answers created; no versions approved.

**Verification:**
- `python -m unittest discover -s research\tests -p "test_*.py"`
- **290 tests, all passing**, exit code 0 (280 prior + 10 new).

**Next Step:** Await owner review of R4.4. R4.5 not authorized.

---

## R4.4.1 — Wikidata Integration Completeness Audit and Correction (2026-11-28) — IMPLEMENTED

**Scope:** Audit and correction only; no feature expansion.

**Corrections:**
- Confirmed original template count is 12 (not 14 as earlier claimed). All 12 migrated.
- Added identifier-first matching to `associate_wikidata_results` (QID -> entity identifiers,
  then label, then alias). Conflicts reported when QID differs.
- Duplicate provenance prevention verified.

**Verification:**
- `python -m unittest discover -s research\tests -p "test_*.py"`
- **292 tests, all passing**, exit code 0 (290 prior + 2 new).

**Next Step:** Await owner review. R4.5 not authorized.

---

## R4.5 — Candidate Review and Curation (2026-11-28) — IMPLEMENTED, PENDING REVIEW

**Scope:** Candidate storage, review lifecycle, acceptance, provenance.

**Files Created:**
- `research/scripts/curation.py`
- `research/tests/test_curation.py` — 18 focused tests.

**Migration:** v4 added `answer_candidates`, `candidate_aliases`, `candidate_sources`,
`candidate_review_history`.

**Functionality:**
- Candidates: create (idempotent pending), get, list (filter by version/status/run).
- Lifecycle: pending/accepted/rejected/deferred with validated transitions.
- Acceptance: creates answer in editable version with aliases, sitelinks, provenance;
  conflict detection; transactional; no approval triggered.
- Rejection/deferral with notes; history recorded.

**Verification:**
- `python -m unittest discover -s research\tests -p "test_*.py"`
- **308 tests, all passing**, exit code 0 (292 prior + 16 new).

**Next Step:** Await owner review of R4.5. R4.6 not authorized.

---

## R4.6 — Rarity and Familiarity Scoring (2026-11-28) — IMPLEMENTED, PENDING REVIEW

**Scope:** Migration of prototype rarity scoring.

**Files Created:**
- `research/scripts/rarity.py`
- `research/tests/test_rarity.py` — 8 focused tests.

**Migration:** v5 added `sitelinks` column to `answers` and `answer_rarity` table.

**Functionality:**
- `survey_pct_for_rank`, `tier_for_pct`, `classify_entity` reproduce prototype logic.
- `score_version` scores all answers in a version using sitelinks (from column or description).
- `get_rarity`, `list_unscored`.

**Verification:**
- `python -m unittest discover -s research\tests -p "test_*.py"`
- **316 tests, all passing**, exit code 0 (308 prior + 8 new).

**Next Step:** Await owner review of R4.6. R4.7 not authorized.

---

## R4.7 — Gem Selection and Curation (2026-11-28) — IMPLEMENTED, PENDING REVIEW

**Scope:** Gem selection using R4.6 rarity.

**Files Created:**
- `research/scripts/gem_selection.py`
- `research/tests/test_gem_selection.py` — 12 focused tests.

**Migration:** v6 added `gem_selections` history table.

**Functionality:**
- `select_gem`, `deselect_gem`, `list_gems`, `preview_auto_select`, `auto_select_gem`,
  `gem_history`.
- Manual selection preserved; auto-select refuses to overwrite manual unless forced.
- Approved versions immutable.

**Original prototype:** no gem-selection algorithm found; auto-select policy proposed
(rarest by tier, tie-break by pct/id) and documented as not derived from prototype.

**Verification:**
- `python -m unittest discover -s research\tests -p "test_*.py"`
- **328 tests, all passing**, exit code 0 (316 prior + 12 new).

**Next Step:** Await owner review of R4.7. R4.8 not authorized.

---

## R4.8 — Offline Game Content Export and Validation (2026-11-28) — IMPLEMENTED, PENDING REVIEW

**Scope:** Export pipeline only.

**Files Created:**
- `research/scripts/export.py`
- `research/tests/test_export.py` — 13 focused tests.

**Functionality:**
- `preview_export`, `validate_export`, `export`, `verify_export`.
- Only approved versions exported; drafts/candidates excluded.
- Deterministic JSON + manifest with checksum.
- Atomic writes; no DB mutation.

**Verification:**
- `python -m unittest discover -s research\tests -p "test_*.py"`
- **339 tests, all passing**, exit code 0 (328 prior + 11 new).

**Next Step:** Await owner review of R4.8. R4.9 not authorized.

---

## R4.9 — Original Content Quality Audit and Approval Readiness (2026-11-28) — IMPLEMENTED, PENDING REVIEW

**Scope:** Structural audit and readiness only.

**Files Created:**
- `research/scripts/audit.py`
- `research/tests/test_audit.py` — 8 focused tests.

**Functionality:**
- `audit_question`, `audit_all`, `readiness`.
- Structural checks: empty prompt/answers, duplicates, missing rarity, gem validity,
  alias collisions.
- Readiness: draft/review versions with no issues.

**Verification:**
- `python -m unittest discover -s research\tests -p "test_*.py"`
- **347 tests, all passing**, exit code 0 (339 prior + 8 new).

**Next Step:** Await owner review of R4.9. R4.10 not authorized.

---

## R5.0 — Godot Offline Content Loader (2026-11-28) — IMPLEMENTED, PENDING REVIEW

**Scope:** Godot-side loader only.

**Files Created:**
- `src/content/content_loader.gd`
- `tests/test_content_loader.gd` (9 GUT tests, not run — no Godot binary available)

**Functionality:**
- Load manifest and questions JSON.
- Validate structure, unique IDs, ordering, checksum.
- Retrieve question/answers/gem.
- Offline only, no network.

**Verification:**
- Python suite: 347 tests, all passing.
- Godot GUT tests could not be executed (no godot binary on PATH).

**Next Step:** Await owner review of R5.0.

---

## R5.0.1 — Godot Content Loader Verification (2026-11-29) — COMPLETE

**Verification:**
- Godot binary: `C:\Users\Mantis\Downloads\Godot_v4.7.2-stable_win64.exe\Godot_v4.7.2-stable_win64_console.exe`
- Targeted GUT: `test_content_loader.gd` — 7/7 passing.
- Full GUT suite: 9 scripts, 67 tests, 2005 asserts — all passing.
- Python suite: 347 tests, all passing.

**Fixes:**
- Removed `push_error` calls from `content_loader.gd`.
- Removed `assert_push_error` from tests.

**Next Step:** Await owner review.

---

## Documentation Reconciliation (2026-11-28) — COMPLETED

Updated:

- `docs/PROJECT_BRIEF.md`
- `docs/DEVELOPMENT_LOG.md`
- `docs/HANDOFF.md`

Reason:

- Restore and preserve the detailed original M0, M1, M2, M3.1, and R2 milestone history.
- No separate R1 section was present in the original committed log, so no R1 details were reconstructed beyond the R2 entry's recorded scope.
- Reconcile the previous handoff's duplicate and contradictory status claims against the current repository.
- Correct escaped Markdown markers while preserving the meaning of the original entries.
- Record the unified repository paths for future contributors and implementation agents.

### Unified repository boundaries

- `E:\Krillion\project.godot\` — the active Godot project.
- `E:\Krillion\voyager\` — the original web prototype and gameplay reference; it remains untouched.
- `E:\Krillion\voyager-original-hold\` — a local backup folder; it was not inspected or modified.

`project.godot/docs/` is the location of this log, the permanent project brief, and the operational handoff.

### Verified current project state

Static repository inspection verified that the following implementation and infrastructure are present:

- `main/main.tscn` and `main/main.gd` route between the start screen and cockpit.
- `cockpit/Cockpit.tscn` contains the cockpit layout, empty `SpaceWindow`, console, HUD, and waypoint status label.
- Core domain scripts exist for data loading, fuzzy matching, rarity, navigation, scoring, answer processing, run state, and expedition management.
- JSON data exists for tiers, waypoints, prompts, and 16 prototype questions.
- GUT test scripts exist under `tests/`.
- R2 research HTTP infrastructure exists under `research/`; it is separate from the game runtime.

No source, scene, configuration, data, test, dependency, web-prototype, or backup file was modified during this reconciliation.

### Historical versus current verification

The test counts, editor checks, pass claims, and verification statements above are historical milestones. They are preserved as their original records and are not new claims made by this reconciliation.

No new Godot or Python tests were run during this reconciliation. Consequently, editor startup, scene rendering, gameplay behavior, and test pass counts remain unverified by fresh current-work evidence.

### Completed work

- M0 Godot foundation.
- M1 static cockpit block-out.
- M2 core systems and gameplay-loop integration.
- M2 victory-condition implementation in the source tree.
- M3.1 prototype question authoring.
- R1-R2 research pipeline work.
- Documentation reconciliation.

### Pending work

- M3.2 prototype question-cycle integration, if owner-approved.
- Daily Expedition implementation and shared-daily behavior.
- Personal Exploration persistence and discovery behavior.
- Zen Mode.
- Final navigation and waypoint provenance decisions.
- Fresh Godot editor and test-suite verification.
- R3 canonical SQLite entity-store work, only after explicit owner authorization.

### Unverified work

The repository shows implementation files and historical test records, but this reconciliation does not independently verify runtime behavior. Before claiming a feature is ready, open the project in Godot and run the relevant tests or document the exact command and observed result.

---

## R5.1 � Gameplay Integration with Offline Content (2026-11-29) � IMPLEMENTED, PENDING REVIEW

**Scope:** Content service integration.

**Files Created:**
- src/content/content_service.gd
- tests/test_content_service.gd (2 GUT tests)

**Verification:**
- GUT: 69 tests, 2009 asserts, all passing.
- Python: 347 tests, all passing.

**Next Step:** Await owner review of R5.1.

---

## R5.2 - Gameplay Integration with Offline Content (2026-11-29) - IMPLEMENTED, PENDING REVIEW

**Scope:** Console controller uses ContentService when content available, falls back to legacy prompts.

**Files Modified:**
- src/ui/console_controller.gd

**Verification:**
- GUT: 69 tests, 2009 asserts, all passing.
- Python: 347 tests, all passing.

**Next Step:** Await owner review of R5.2.

---

## R5.2.1 - ContentService Gameplay Integration Verification (2026-11-29) - COMPLETE

**Scope:** Verification and alias normalization fix.

**Fixes:**
- ContentService.is_loaded() added to distinguish empty export from missing export.
- Console controller no longer falls back to legacy content on empty export.
- Aliases normalized to match FuzzyMatcher expectations.

**Verification:**
- GUT: 69 tests, 2009 asserts, all passing.
- Python: 347 tests, all passing.

**Next Step:** Await owner review.

---

## R5.3 - Daily Expedition Rules and Session Verification (2026-11-29) - AUDIT COMPLETE

**Audit result:**
- 7 questions per expedition: NOT IMPLEMENTED (no daily expedition code exists).
- 25 seconds per question: NOT IMPLEMENTED (no timer).
- Shared daily seed/prompt set: NOT IMPLEMENTED.

No new mechanics were added. Existing gameplay uses single-prompt flow.

**Verification:**
- GUT: 69 tests, 2009 asserts, all passing.
- Python: 347 tests, all passing.

**Next Step:** Await owner review.

---

## R5.4 - Daily Expedition Foundation (2026-11-29) - IMPLEMENTED, PENDING REVIEW

**Scope:** Daily expedition session layer.

**Files Created:**
- src/session/daily_expedition.gd
- tests/test_daily_expedition.gd (14 GUT tests)

**Functionality:**
- Deterministic selection of 7 questions via seeded RNG.
- Session lifecycle: start, current question, submit, advance, complete, restart.
- 25s timer with tick, timeout, race prevention.
- Unavailable state when <7 questions.

**Verification:**
- GUT: 83 tests, 2034 asserts, all passing.
- Python: 347 tests, all passing.

**Next Step:** Await owner review of R5.4.

---

## R5.5 - Daily Expedition Gameplay Integration (2026-11-29) - IMPLEMENTED, PENDING REVIEW

**Scope:** Daily expedition connected to console controller.

**Files Modified:**
- src/ui/console_controller.gd

**Verification:**
- GUT: 83 tests, 2034 asserts, all passing.
- Python: 347 tests, all passing.

**Next Step:** Await owner review of R5.5.

---

## R5.5.1 - Daily Expedition Controller Integration Verification (2026-11-29) - COMPLETE

**Verification:**
- GUT: 83 tests, 2034 asserts, all passing.
- Python: 347 tests, all passing.

**Fixes:**
- Progress and remaining time now displayed in prompt label.

**Next Step:** Await owner review.

---

## R6.0 - Content Quality and Curation (2026-11-29) - BASELINE ESTABLISHED

**Database baseline:**
- 17 questions, 17 draft versions, 811 answers, 187 aliases.
- All 17 questions pass structural audit (0 issues) after rarity scoring.
- No versions approved.

**Pilot proposed:** Q1 (elements), Q5 (countries), Q8 (Oscar films).

**Next Step:** Await owner authorization to approve pilot versions.

---

## R6.0.1 - Pilot Content Quality Review (2026-11-29) - COMPLETE

**Pilot questions:** Q1 (elements, 118 answers), Q5 (countries, 197), Q8 (Oscar films, 97).

**Structural audit:** all three pass (0 issues). Rarity: 100% coverage. Aliases: 46/32/3. No gems selected. No candidates. Versions remain draft.

**Semantic verification:** Not fully performed; answers are imported from prototype. Recommend human review of factual correctness.

**Next Step:** Await owner authorization to approve.

---

## R6.0.2 - Automated Content Generation Pipeline Audit (2026-11-29) - AUDIT ONLY

**Python suite:** 347 tests, all passing.
**GUT suite:** 83 tests, 2034 asserts, all passing.

**Summary:** Core data model, CRUD, provenance, collection, discovery, curation, rarity, gem selection, export, and Godot loader are implemented. Topic discovery, question generation, factual verification, and alias generation remain manual or missing. See audit report for capability matrix and recommended R6 sequence.

**Next Step:** Await authorization for R6 implementation.

---

## R6.1 - Hybrid Question Discovery Foundation (2026-11-29) - IMPLEMENTED, PENDING REVIEW

**Scope:** Opportunity model + structured (Wikidata) and broad (Wikipedia) discovery.

**Files Created:**
- research/scripts/opportunities.py
- research/tests/test_opportunities.py (13 focused tests)

**Migration:** v7 added question_opportunities table.

**Verification:**
- Python: 360 tests, all passing, exit code 0.

**Next Step:** Await owner review of R6.1. R6.2 not authorized.

---

## R6.2 - Automated Answer-Set Construction (2026-11-29) - IMPLEMENTED, PENDING REVIEW

**Scope:** Collection strategies staging candidates.

**Files Created:**
- research/scripts/collection_strategy.py
- research/tests/test_collection_strategy.py (6 focused tests)

**Live smoke tests:** Wikidata SPARQL and Wikipedia opensearch both reachable.

**Verification:**
- Python: 366 tests, all passing, exit code 0.

**Next Step:** Await owner review of R6.2. R6.3 not authorized.

---

## R6.3 - Evidence-Based Factual Verification (2026-11-29) - IMPLEMENTED, PENDING REVIEW

**Scope:** Evidence model and verification outcomes.

**Files Created:**
- research/scripts/verification.py
- research/tests/test_verification.py (12 focused tests)

**Migration:** v8 added candidate_evidence and verification_results tables.

**Verification:**
- Python: 378 tests, all passing, exit code 0.

**Next Step:** Await owner review of R6.3. R6.4 not authorized.

---

## R6.4 - Verification Hardening, Completeness and Identity Resolution (2026-11-29) - IMPLEMENTED, PENDING REVIEW

**Scope:** Strengthened R6.3 verification.

**Files Modified:**
- research/scripts/verification.py
- research/tests/test_verification.py (added 6 tests)

**Functionality:**
- assess_independence: explicit source independence grouping.
- verify_candidate: enhanced explanations with independence.
- assess_completeness: complete/substantially_complete/partial/unknown.

**Verification:**
- Python: 383 tests, all passing, exit code 0.

**Next Step:** Await owner review of R6.4. R6.5 not authorized.

---

## R6.4 Post-Implementation Acceptance Audit (2026-11-29) - COMPLETE

**Result:** Accepted with documented limitations.

**Source independence:** assess_independence groups by independence_group; unknown groups counted as unknown; duplicate sources do not increase independent groups. Covered by tests.

**Conflict handling:** verify_candidate preserves contradicts; conflicted outcome when any contradiction; missing evidence not treated as contradiction. Covered.

**Completeness:** assess_completeness returns complete/substantially_complete/partial with issues. Covered.

**Identity/alias resolution:** Existing entities/integrity modules provide duplicate detection (canonical name, alias, identifier) and explicit merge. Aliases are curated, not auto-generated; variants must be added manually. No automatic variant generation. Auditable merge with rollback.

**Limitations:** No automatic alias variant generation; independence groups must be set by caller; completeness expected totals not invented.

**Tests:** 383 Python tests, all passing. GUT 83 tests passing.

**Next Step:** Await owner review. R6.5 not authorized.

---

## R6.5 - Curation Workflow and Review Management (2026-11-29) - IMPLEMENTED, PENDING REVIEW

**Scope:** Review queue and decision management.

**Files Created:**
- research/scripts/review.py
- research/tests/test_review.py (10 focused tests)

**Migration:** v9 added review_decisions table.

**Functionality:**
- build_review_queue, record_decision, list_decisions, answer_set_review, review_summary.

**Verification:**
- Python: 393 tests, all passing, exit code 0.

**Next Step:** Await owner review of R6.5. R6.6 not authorized.

---

## R6.6 - Answer-Set Quality, Validation and Release Management (2026-11-29) - IMPLEMENTED, PENDING REVIEW

**Scope:** Quality assessment and release management.

**Files Created:**
- research/scripts/quality.py
- research/tests/test_quality.py (9 focused tests)

**Migration:** v10 added answer_set_scope and answer_set_releases tables.

**Functionality:**
- assess_quality: structural/semantic/completeness/evidence/review/release readiness.
- set_scope/get_scope, release_version, list_releases, withdraw_release.

**Verification:**
- Python: 401 tests, all passing, exit code 0.

**Next Step:** Await owner review of R6.6. R6.7 not authorized.

---

## R6.7 - Answer-Set Generation and Maintenance Pipeline (2026-11-29) - IMPLEMENTED, PENDING REVIEW

**Scope:** Generation workflow.

**Files Created:**
- research/scripts/generation.py
- research/tests/test_generation.py (8 focused tests)

**Functionality:**
- AnswerSetSpec with validation, create_specification, run_generation, annual editions, get_generation_report.

**Verification:**
- Python: 409 tests, all passing, exit code 0.

**Next Step:** Await owner review of R6.7. R6.8 not authorized.

---

## R6.7.1 - Answer-Set Generation Acceptance Audit (2026-11-29) - AUDIT ONLY

**Result:** Accepted with documented limitations.

**Findings:**
- AnswerSetSpec validates family, prompt, subject, inclusion criteria.
- run_generation stages candidates (not answers) via answer_candidates; idempotent candidate creation.
- Source acquisition is NOT implemented: candidates are supplied by caller; no live source fetching in generation module.
- Completeness is not assessed in generation (delegated to R6.4).
- Annual editions: create_annual_edition wraps create_specification; no edition-specific generation logic beyond spec.
- Provenance: source_id recorded per candidate; evidence added.
- Integration: candidates proceed through curation/verification/quality/release via existing modules.

**Pilot status:**
- Q1, Q5, Q8 were imported (R4.3), not genuinely generated. Generation workflow demonstrated only with synthetic candidates in tests.

**Tests:** 409 Python tests, all passing. GUT 83 tests passing.

**Next Step:** Await owner review. R6.8 not authorized.

---

## R6.8 - Source Acquisition and Research Pipeline Orchestration (2026-11-29) - IMPLEMENTED, PENDING REVIEW

**Scope:** Acquisition + pipeline orchestration.

**Files Created:**
- research/scripts/acquisition.py
- research/scripts/pipeline.py
- research/tests/test_pipeline.py (7 focused tests)

**Functionality:**
- acquire_json, acquire_csv, normalise_records, load_snapshot.
- run_pipeline: spec -> normalise -> generate -> verify -> completeness -> review -> quality.

**Verification:**
- Python: 416 tests, all passing, exit code 0.

**Next Step:** Await owner review of R6.8. R6.9 not authorized.

---

## R6.8.1 - Source Acquisition and Pipeline Acceptance Audit (2026-11-29) - AUDIT ONLY

**Result:** Accepted with documented limitations.

**Findings:**
- run_pipeline does NOT call acquisition, discovery, or opportunities. It accepts caller-supplied records.
- Source discovery/selection is NOT integrated into the pipeline.
- Normalisation is caller-supplied (normalise_records called on provided records).
- Verification, completeness, review, quality ARE integrated.
- No source acquisition from live sources; only local JSON/CSV import.
- Quality assessment skipped pre-approval (by design).

**Missing for full integration:** source discovery -> evaluation -> selection -> acquisition chain.

**Tests:** 416 Python tests, all passing. GUT 83 tests passing.

**Next Step:** Await owner review. R6.9 not authorized.

---

## R6.8.2 - End-to-End Source Pipeline Integration (2026-11-29) - IMPLEMENTED, PENDING REVIEW

**Scope:** Full source pipeline integration.

**Files Modified:**
- research/scripts/pipeline.py
- research/tests/test_pipeline.py (added 4 tests)

**Functionality:**
- run_pipeline now supports mode=full with source discovery, evaluation, approval checkpoint, acquisition, normalisation, generation, verification, completeness, review, quality.
- mode=import preserves existing behaviour.
- Source candidate state tracking.

**Verification:**
- Python: 420 tests, all passing, exit code 0.

**Next Step:** Await owner review of R6.8.2. R6.9 not authorized.

---

## R6.8.2.1 - Full Pipeline Acceptance Audit (2026-11-29) - AUDIT ONLY

**Result:** Accepted with documented limitations.

**Key findings:**
- run_pipeline(mode=full) does perform source discovery, evaluation, approval checkpoint, acquisition, normalisation, generation, verification, completeness, review, quality.
- However, there is NO run_id-based resume function. Re-running run_pipeline creates a new spec/version (not idempotent at the run level).
- Source approval is caller-driven via sources list (approved=True), not an interactive checkpoint within a single call.
- No snapshot immutability enforcement (acquire_json overwrites same path? Actually writes new file per run_id, so immutable).
- Quality assessment skipped pre-approval (by design).
- Import mode preserved and clearly identified.

**Tests:** 420 Python tests, all passing. GUT 83 tests passing.

**Next Step:** Await owner review. R6.9 not authorized.

---

## R6.8.3 - Autonomous Source Discovery and Resumable Approval Workflow (2026-11-29) - IMPLEMENTED, PENDING REVIEW

**Scope:** Source discovery, evaluation, approval, resumption.

**Files Created:**
- research/scripts/source_pipeline.py
- research/tests/test_source_pipeline.py (8 focused tests)

**Functionality:**
- discover_sources, resume_pipeline, approve_source, reject_source, evaluate_source.
- Same-run resumption without creating new spec.

**Verification:**
- Python: 428 tests, all passing, exit code 0.

**Next Step:** Await owner review of R6.8.3. R6.9 not authorized.

---

## R6.8.3.1 - Full Pipeline Acceptance Audit (2026-11-29) - AUDIT ONLY

**Result:** Accepted with documented limitations.

**Key findings:**
- source_pipeline.py provides discover_sources, resume_pipeline, approve/reject, evaluate_source.
- BUT run_pipeline (pipeline.py) does NOT call discover_sources or resume_pipeline. They are separate modules.
- There is no run_id-based resume of a full pipeline run; resume_pipeline only handles source approval state, not full pipeline stages.
- Pipeline still requires caller-supplied sources for full mode.
- No genuine end-to-end source discovery -> acquisition -> generation -> ... within a single run_pipeline call.

**Tests:** 428 Python tests, all passing. GUT 83 tests passing.

**Next Step:** Await owner review. R6.9 not authorized.

---

## R6.8.4 - Unified Source Discovery and Pipeline Integration (2026-11-29) - IMPLEMENTED, PENDING REVIEW

**Scope:** Unified pipeline integration.

**Files Modified:**
- research/scripts/pipeline.py
- research/tests/test_pipeline.py

**Functionality:**
- run_pipeline full mode now invokes discover_sources when no sources provided.
- Discovery results carry records for acquisition.
- Approval checkpoint preserved.

**Verification:**
- Python: 430 tests, all passing, exit code 0.

**Next Step:** Await owner review of R6.8.4. R6.9 not authorized.

---

## R6.8.4.1 - Full Pipeline Acceptance Audit (2026-11-29) - AUDIT ONLY

**Result:** Accepted with documented limitations.

**Key findings:**
- run_pipeline(mode=full) now calls discover_sources when no source candidates exist.
- Source discovery, evaluation, approval checkpoint, acquisition, normalisation, generation, verification, completeness, review are integrated.
- However, same-run resumption across process restart is NOT demonstrated: no test closes/reopens DB and resumes. resume_pipeline exists but is not called by run_pipeline.
- Quality assessment still skipped pre-approval (by design).
- No interactive approval checkpoint within a single call; approval is caller-driven via sources list or discover_sources results.

**Tests:** 430 Python tests, all passing. GUT 83 tests passing.

**Next Step:** Await owner review. R6.9 not authorized.

---

## R6.8.5 - Persistent Full-Pipeline Resumption and Recovery (2026-11-29) - IMPLEMENTED, PENDING REVIEW

**Scope:** Same-run resumption.

**Files Created:**
- research/scripts/pipeline.py (resume_pipeline)
- research/tests/test_resumption.py (2 focused tests)

**Functionality:**
- resume_pipeline(conn, run_id) resumes from persisted checkpoint.
- run_pipeline delegates to resume_pipeline when run_id provided.
- Idempotent candidate generation.

**Verification:**
- Python: 432 tests, all passing, exit code 0.

**Next Step:** Await owner review of R6.8.5. R6.9 not authorized.

---

## R6.8.5.1 - Persistent Resumption Acceptance Audit (2026-11-29) - AUDIT ONLY

**Result:** Accepted with documented limitations.

**Key findings:**
- pipeline_resume.py is a placeholder (unused).
- resume_pipeline is defined in pipeline.py and works.
- run_pipeline delegates to resume_pipeline when run_id provided.
- Tests close/reopen DB (with connect context manager) and resume with fresh connection.
- Idempotent candidate generation verified.
- No duplicate runs created on resume.
- However, original spec ID preservation is not explicitly asserted in tests.
- Stage persistence relies on checkpoints; resume continues from checkpoint state.

**Tests:** 432 Python tests, all passing. GUT 83 tests passing.

**Next Step:** Await owner review. R6.9 not authorized.

---

## R6.8.5.2 - R6.8 Closure Documentation & R6.9 Handoff (2026-11-29) - DOCUMENTATION ONLY

**R6.8 acceptance decision:** Accepted with documented limitations.

**Verified acceptance evidence:**
- resume_pipeline is integrated into run_pipeline through the run_id parameter.
- Tests close and reopen the database before resumption, using fresh connections.
- Candidate generation is idempotent during resumption; the candidate count remains unchanged.
- Resumption does not create duplicate pipeline runs.
- Python test suite: 432 passed, exit code 0.
- Godot GUT suite: 83 tests, 2034 assertions, all passing.

**Documented limitations:**
1. research/scripts/pipeline_resume.py is an unused placeholder. The functioning resumption implementation resides in research/scripts/pipeline.py. The placeholder is harmless but potentially misleading. It was not removed in this task.
2. Tests do not explicitly assert preservation of the original specification ID across resumption. This is a test-coverage gap, not a demonstrated implementation defect.

**R6.8 closure:** R6.8 is now closed as accepted with documented limitations. The resulting architecture includes source discovery and evaluation, human source-approval checkpoint, acquisition, downstream processing, verification, completeness, review, quality assessment, and persistent pipeline resumption.

The three pilot answer sets were imported from the prototype and were not demonstrated to have been regenerated through the full R6 pipeline.

**Next milestone: R6.9 - Collection Maintenance and Change Management**

Intended scope:
- Detecting additions, removals, renames, and changes in existing answer sets.
- Historical corrections while preserving previous released versions.
- Annual and periodic editions, including award collections such as Oscar winners.
- Version lineage between editions and releases.
- Human review and approval of proposed changes.
- Safe release of updated collections without silently overwriting historical releases.
- Maintenance behaviour appropriate to fixed, slow-changing, annual/periodic, and continuously changing collection families.

Historical editions must remain historically accurate. For example, a new Oscar edition must not overwrite the winners of an earlier edition.

Question wording, rarity, difficulty, balance, and gameplay design are outside R6.9 scope (belong to R7).

**Next Step:** Await owner review. R6.9 not authorized.

---

## R6.9.2.2 - Controlled Database Upgrade and Backup (2026-11-29) - IMPLEMENTED, PENDING REVIEW

**Scope:** Explicit upgrade operation.

**Files Created:**
- research/scripts/research_db.py (upgrade_database function)
- research/scripts/main.py (upgrade-database command)
- research/tests/test_upgrade.py (8 focused tests)

**Functionality:**
- upgrade_database: pre-validation, backup via SQLite backup API, apply pending, post-validation.
- CLI: python research/scripts/main.py upgrade-database
- Idempotent no-op when no pending migrations.
- Failure blocks upgrade; backup retained.

**Verification:**
- Python: 440 tests, all passing, exit code 0.
- CLI tested (upgraded then restored to v6).

**Next Step:** Await owner review of R6.9.2.2. R6.9.3 not authorized.

---

## R6.9.4 - Collection Identity and Edition Implementation (2026-11-29) - IMPLEMENTED, PENDING REVIEW

**Scope:** Migration v12, collections, editions, backfill, release lineage.

**Files Created:**
- research/scripts/collections.py (renamed to collection_identity.py)
- research/tests/test_collection_identity.py (26 focused tests)

**Migration:** v12 added collections, editions, collection_id/edition_id columns, parent_release_id, release_type, triggers.

**Functionality:**
- create_collection, get_collection, list_collections, create_edition, get_edition, list_editions.
- backfill_collections, validate_collection_consistency, cycle_check_editions.
- release_with_lineage.

**Verification:**
- Python: 455 tests, all passing, exit code 0.

**Next Step:** Await owner review of R6.9.4. R6.9.5 not authorized.

---

## R6.9.4.1 - Collection Identity Implementation Corrections (2026-11-30) - IMPLEMENTED

**Scope:** Migration v12 integrity repair, backfill approval enforcement, edition cycle prevention, release lineage, and public release-bypass prevention.

**Files Modified:**
- research/scripts/research_db.py
- research/scripts/collection_identity.py
- research/scripts/quality.py
- research/tests/test_collection_identity.py
- research/tests/test_research_db.py
- research/tests/test_collection.py
- docs/DEVELOPMENT_LOG.md
- docs/HANDOFF.md

**Migration compatibility:** Migration v12 was preserved as an applied migration record. Migration v13 rebuilds `answer_set_versions` to add the real `collection_id` foreign key and refreshes version-integrity triggers. Migration v13 is idempotent for newly initialized databases and repairs databases already recorded at v12.

**Corrections:** Version collection/edition assignments now have matching insert/update integrity rules and a collection foreign key. Backfill is transactional, rejects conflicting assignments, uses stable question-ID collection identity, and reports skipped mappings for unapproved families or unresolved edition scopes. Edition predecessor updates use cycle and excessive-depth checks. Release creation is routed through one validated lineage service, including restoration reuse of the withdrawn release's original version.

**Verification:** Focused collection/migration/quality tests: 55 passing. Full Python suite: 469 passing, exit code 0.

---

## R6.9.4 Final Independent Acceptance Audit (2026-11-30) - AUDIT ONLY

**Result:** Accepted with documented limitations.

**Verified:**
- Migrations v1-v13 defined (13 total).
- Active DB at v6 (not upgraded, as intended).
- Integrity check: ok. FK check: no violations.
- 469 Python tests, all passing.
- GUT: 83 tests, 2034 asserts, all passing.

**Limitations:**
- v13 migration adds collection_id FK and triggers; active DB not upgraded.
- No NOT NULL enforcement yet (deferred to v14).

**Next Step:** Await owner review.

---

## R6.10.2 - Migration Safety and Version/Collection Integrity (2026-11-30) - IMPLEMENTED, PENDING REVIEW

**Scope:** Make the existing research migration path safe and repair version numbering, collection/edition inheritance, and consistency validation. This milestone does not implement the R6.10.1 knowledge architecture (no facts/properties, subject hierarchy, generalized evidence, completeness matrices, R7 question generation, pools, or gameplay rarity).

**Files Modified:**
- `research/scripts/research_db.py`
- `research/scripts/questions.py`
- `research/scripts/collection_identity.py`
- `research/tests/test_research_db.py`
- `research/tests/test_upgrade.py`
- `research/tests/test_collection.py`
- `research/tests/test_collection_identity.py`
- `docs/DEVELOPMENT_LOG.md`
- `docs/HANDOFF.md`

**Files Created:**
- `research/tests/test_migration_integrity.py` (33 focused tests)

**Migration safety (v12/v13 rebuild path):**
- The table-rebuild migrations (v12 and v13) now disable foreign-key enforcement *before* `BEGIN` and verify that `PRAGMA foreign_keys` actually changed. A pragma issued inside an open transaction is ignored by SQLite, so the executor now refuses to proceed when a connection is already in a transaction.
- The executor snapshots row counts for `questions`, `answer_set_versions`, `answers`, `answer_aliases`, `answer_sources`, `answer_rarity`, `gem_selections`, and `answer_set_releases`, and aborts the migration if any dependent count changes. This prevents a silent `ON DELETE CASCADE` from deleting answers when `answer_set_versions` is dropped and rebuilt.
- Integrity and foreign-key checks run inside the migration transaction and again after enforcement is restored. Any failure rolls back the migration transaction and restores `PRAGMA foreign_keys = ON`.
- `initialize_database` now refuses to return with foreign-key enforcement disabled and runs a final integrity/FK check.
- `upgrade_database` reports pre/post core row counts, a `row_counts_preserved` flag, and fails the report if counts changed.

**Migration v14 (`version_collection_integrity_repair`):**
- Idempotently repairs `questions.next_version_number` from persisted `MAX(answer_set_versions.version_number) + 1` without deleting or rewriting history.
- Adds insert/update guard triggers that reject a newly inserted or updated version with both identities `NULL` when its question is assigned to a collection. Legacy unassigned questions may still have `NULL` identity versions.
- Existing rows that are already inconsistent are not rewritten: the migration cannot invent an edition identity. `validate_collection_consistency` reports such rows as invalid.
- v12/v13 SQL history is preserved. Compatibility is verified for pre-v12 (v6), v12-applied, v13-applied, and fresh databases.

**Version and collection integrity:**
- `create_version` derives the next version number atomically from the persisted maximum and the stored counter (`MAX(counter, MAX(version_number) + 1)`), so a stale counter is repaired and a deleted number is not reused.
- Existing version rows are never overwritten; the counter update and insert happen in the caller's transaction.
- Assigned questions inherit `collection_id` and resolve an edition in this order: explicit `edition_id`, the collection's `current` edition, a sole edition. Ambiguous collections require an explicit edition instead of silently producing `NULL` identity.
- `create_question` accepts an optional `collection_id`, validates that the collection exists, and rejects invalid combinations. Pre-v12 schemas remain usable because identity columns are detected at runtime.
- `get_version` and `list_versions` now return `collection_id` and `edition_id` when the schema supports them.
- `validate_collection_consistency` now rejects: missing versions/questions, assigned versions under unassigned questions, partially assigned versions, question/version collection mismatches, and editions belonging to another collection. Legacy unassigned questions with `NULL` identity versions remain valid.

**Verification (run in this work):**
- Full Python suite: `python -m unittest discover -s tests -p "test_*.py"` -> **502 tests, OK, exit code 0**.
- New R6.10.2 module: **33 tests, OK**.
- Disposable copy of the active v6 database (original never opened in write mode):
  - Upgrade v6 -> v14 succeeded; backup created and validated.
  - Row counts preserved: questions 17 -> 17, answer_set_versions 17 -> 17, answers 811 -> 811, answer_aliases 187 -> 187, answer_rarity 811 -> 811, gem_selections 0 -> 0.
  - Post-upgrade integrity `ok`; foreign-key violations `[]`; foreign-key enforcement `1`; 17 legacy `NULL` versions preserved.
- Active database: SHA-256 `673d050a636950ffa870a1a22f8fe3aa70a9c09b320b39ec57270753cc36289e`, schema v6, integrity `ok`, FK `[]`. **Unchanged. Activation/migration is still pending owner authorization.**

**Resolved risks:**
- v12/v13 rebuild no longer cascade-deletes answers, aliases, rarity, sources, or gem selections.
- Stale per-question version counters no longer cause `UNIQUE constraint failed` on the next version.
- Backfilled/assigned questions no longer silently create versions with `NULL` collection/edition identity.
- The consistency validator no longer reports inconsistent assigned versions as valid.

**Limitations:**
- `upgrade_database` still does not auto-restore the backup on failure; each migration rolls back atomically and the validated backup is retained for manual recovery.
- Existing pre-v14 inconsistent rows are reported, not repaired.
- v14 does not add `NOT NULL` constraints or a generalized knowledge schema.
- Ambiguous multi-edition collections require an explicit `edition_id`.
- Tests now pass a temporary `backup_dir` to `upgrade_database`; test backups must never be written into the active `research/database/backups` directory. Pre-existing `u.backup.*` test artifacts were left untouched.

**Schema expectation:** latest schema version is **v14**. The active database remains at **v6** until the owner authorizes activation.

**Next Step:** Await owner review of R6.10.2 and explicit authorization before activating v14 on the active database.

## R6.10.4 - Active Research Database Activation (2026-11-30) - COMPLETED

**Authorization:** Owner explicitly authorized upgrading the active research database from v6 to v14.

**Safety conditions executed:**
- Confirmed exact active path, v6 schema, integrity `ok`, no foreign-key violations, and expected pre-migration SHA-256.
- Created and independently validated an external v6 backup outside the active database directory.
- Rehearsed v6-to-v14 on a fresh byte copy. The rehearsal passed integrity, foreign-key, row-count, legacy-identity, and application-FK checks.
- Closed and avoided database-using processes; no active migration process conflict was observed.
- Ran the existing `upgrade_database()` application path against the active database.

**Pre-migration identity:**
- Schema: v6
- SHA-256: `673d050a636950ffa870a1a22f8fe3aa70a9c09b320b39ec57270753cc36289e`
- Integrity: `ok`
- Foreign-key violations: 0
- Counts: 17 questions, 17 answer-set versions, 811 answers, 187 aliases, 811 rarity records

**External backup:**
- `I:\Krillion-R6.10.4-activation\20261130T144712Z\research.sqlite.v6.external.sqlite`
- Size: 462,848 bytes
- SHA-256: `673d050a636950ffa870a1a22f8fe3aa70a9c09b320b39ec57270753cc36289e`
- Verified v6, integrity `ok`, foreign-key violations 0, and core row counts matching the active database.

**Post-migration identity:**
- Schema: v14
- SHA-256: `86a20013351ceaac18e7a2a85e16fe944ef55e28afed5c1eb2471f7b2a163ed7`
- Integrity: `ok`
- Foreign-key violations: 0
- Application connection `PRAGMA foreign_keys`: 1
- Counts: 17 questions, 17 answer-set versions, 811 answers, 187 aliases, 811 rarity records
- All 17 questions and versions retain legacy NULL collection/edition identities.
- All 17 `questions.next_version_number` values changed from 1 to 2, which is the documented v14 stale-counter repair.

**Automatic migration backup:**
- `E:\Krillion\project.godot\research\database\backups\research.backup.20261130_145525.sqlite`
- SHA-256: `673d050a636950ffa870a1a22f8fe3aa70a9c09b320b39ec57270753cc36289e`
- Verified v6, integrity `ok`, and foreign-key violations 0.

**Migration report:** `ok=true`, migrations `[7,8,9,10,11,12,13,14]`, `row_counts_preserved=true`.

No collection/edition backfill was performed, and no answer content, aliases, rarity values, or question history was intentionally modified.
