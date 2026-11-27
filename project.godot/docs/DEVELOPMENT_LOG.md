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
