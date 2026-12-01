# VOYAGER - Handoff

> Concise operational context for the next developer or AI coding agent.

## 1. What VOYAGER is

VOYAGER is a Godot 4 space-exploration trivia game. Players type answers, valid rarer answers advance farther through a progression of astronomical waypoints, and score/shields determine the result of an expedition.

The permanent product vision is in `PROJECT_BRIEF.md`.

## 2. Unified repository layout

- `E:\Krillion\` - unified repository root.
- `E:\Krillion\project.godot\` - active Godot project.
- `E:\Krillion\voyager\` - original Vite web prototype and gameplay behavior reference.
- `E:\Krillion\voyager-original-hold\` - local backup; do not inspect or modify as part of implementation work.

The Godot project is at `project.godot/`, not `voyager-godot/`.

## 3. Current implementation status

Verified as present from static repository inspection:

- Main scene: `main/main.tscn`; routed by `main/main.gd`.
- Start and cockpit scenes exist.
- Cockpit scene includes an empty `SpaceWindow`, frame, hologram placeholder, console UI, HUD, and waypoint label.
- Core domain scripts exist for data loading, fuzzy matching, rarity, navigation, scoring, answer processing, run state, and expedition management.
- JSON data exists for tiers, waypoints, prompts, and 16 prototype questions.
- `ConsoleController` loads data and integrates typed answers with the expedition manager.
- Victory state and victory bonus logic exist in `ExpeditionManager` and the console UI.
- GUT test scripts exist under `tests/`.
- R2 research HTTP infrastructure exists under `research/`; it is separate from gameplay.

Not evidenced as implemented:

- Daily Expedition shared-daily behavior.
- The established requirements are seven questions per expedition, twenty-five seconds per question, and the same seed or prompt set shared across players for each calendar day.
- Persistence and synchronization implementation for Daily Expedition remain unresolved.
- Personal Exploration persistence and discovery state.
- Zen Mode.
- A complete M3.2 prototype-question cycle across all 16 questions.
- Main-menu mode selection.
- Runtime confirmation of scene behavior or test pass counts.

Do not mark a feature fully verified solely because source or scene files exist.

## 4. Architecture and constraints

- Godot 4.7-compatible GDScript project.
- Main scene and window settings are in `project.godot`.
- GUT is enabled through `addons/gut/plugin.cfg`.
- `src/domain/` should remain separate from scene/UI behavior.
- `cockpit/Cockpit.tscn` is the primary cockpit scene.
- `SpaceWindow` must remain empty of baked static visuals.
- `research/` is not the game runtime. R6.10.2 migration-safety and version/collection
  integrity work is implemented and pending review: latest schema is v14, Python 502
  tests pass, and the active DB remains at v6. Activation of v14 is still pending
  owner authorization.
- Preserve `E:\Krillion\voyager\` unchanged.
- Prefer Godot's editor UI for version-sensitive Project Settings and Input Map changes.

## 5. Tests and verification

The repository contains 8 GUT test scripts in `tests/` and 32 Python unittest modules in `research/tests/`.

- Historical M2.2 GUT result: 43 tests and 66 assertions.
- Historical R2 Python result: 56 mocked tests.
- R6.10.2 current result: `python -m unittest discover -s tests -p "test_*.py"` -> **502 tests, OK, exit code 0**.
- R6.10.2 added `tests/test_migration_integrity.py` with 33 focused migration/version-integrity tests.

Migration tests must use disposable temporary databases and a temporary backup directory. Never run migrations against `research/database/research.sqlite` and never write test backups into `research/database/backups`.

Runtime verification remains pending.

Do not claim a test result unless it was run in the current work:

- Godot tests: use the GUT panel or documented project command after owner authorization.
- Research tests, if needed: `python -m unittest discover -s research\tests -p "test_*.py" -v`

No live research network requests were part of the existing R2 implementation.

## 6. Known issues and open decisions

- The old M0/M1/M2 status claims have been reconciled, but editor and gameplay behavior still need fresh verification.
- `AnswerProcessor` is designed to recognize manually assigned prototype question tiers before falling back to rank-based rarity calculation.
- Integration of all 16 prototype questions into a complete question cycle remains pending.
- Daily sharing, Personal persistence, and Zen Mode are unresolved product decisions.
- Navigation fractions, waypoint provenance rules, and Personal Exploration schema need owner decisions.
- The R2 HTTP infrastructure is implemented and pending review; R3 must not begin without explicit approval.
- Historical UID or engine warnings do not prove a runtime defect.
- Active research DB is now at schema v14. Pre-migration SHA-256 was `673d050a636950ffa870a1a22f8fe3aa70a9c09b320b39ec57270753cc36289e`; post-migration SHA-256 is `86a20013351ceaac18e7a2a85e16fe944ef55e28afed5c1eb2471f7b2a163ed7`. Integrity is `ok`, FK violations are 0, and application foreign-key enforcement is ON.
- R6.10.4 activation completed on 2026-11-30 using a verified external v6 backup and successful disposable-copy rehearsal.
- External backup: `I:\Krillion-R6.10.4-activation\20261130T144712Z\research.sqlite.v6.external.sqlite`, SHA-256 `673d050a636950ffa870a1a22f8fe3aa70a9c09b320b39ec57270753cc36289e`.
- Automatic migration backup: `E:\Krillion\project.godot\research\database\backups\research.backup.20261130_145525.sqlite`, SHA-256 `673d050a636950ffa870a1a22f8fe3aa70a9c09b320b39ec57270753cc36289e`.
- `upgrade_database` migrations v7-v14 were applied successfully; core row counts were preserved and all 17 legacy NULL collection/edition identities remain NULL.
- v14 repaired all 17 `questions.next_version_number` values from 1 to 2.
- `upgrade_database` does not auto-restore its backup on failure. Each migration rolls back atomically; the validated backup remains for manual recovery.
- Pre-v14 inconsistent rows (for example, an assigned question whose version has `NULL` identity) are reported by `validate_collection_consistency`, not repaired. Existing legacy unassigned questions and their `NULL` identity versions remain valid.

## 7. Recommended next steps

1. Obtain owner/editor verification of the current Godot project: startup, start-to-cockpit routing, prompt/input/HUD behavior, victory/game-over states, and GUT results.
2. Use the now-activated v14 database for read-only inspection and owner-authorized application work only; do not perform collection/edition backfills or knowledge population unless separately authorized.
3. Reconcile any runtime findings with this handoff and development log.
4. Decide and document the M3.2 scope before integrating the prototype question cycle.
5. Resolve navigation and data-decision gaps before designing new modes.
6. Decide whether Daily, Personal, and Zen persistence belongs to separate milestones.
7. Review R2; start R3 only with explicit owner authorization.

## 8. Restrictions for implementation agents

- Do not modify files outside the owner's approved scope.
- Do not modify the web prototype.
- Do not modify backup folders or Git remotes.
- Do not change project data, scenes, scripts, or configuration unless explicitly authorized.
- Do not install packages or run migrations as a side effect of documentation tasks.
- Do not access live research sources unless explicitly authorized.
- Do not claim implementation or test success without direct evidence.
- Stop and report architecture conflicts or ambiguous requirements rather than inventing a decision.
