\# VOYAGER — Handoff



> Short, portable context for the next person or agent. Keep under a page.



\## Where we are



\- \*\*Milestone:\*\* M0 — \*\*complete and verified\*\*.

\- \*\*Godot version:\*\* 4.7 (exact build in DEVELOPMENT\_LOG.md).

\- \*\*Project path:\*\* `E:\\Krillion\\project.godot\\`

\- \*\*Web prototype (do not touch):\*\* `E:\\Krillion\\voyager\\`

\- \*\*Audit (technical reference for web behaviour):\*\* `VOYAGER\_PRE\_MIGRATION\_AUDIT.md`

\- \*\*Milestone:** M1 — Static Cockpit Block-out (Complete).

\- \*\*Stage:** M1.1 complete (Documentation updated).
 
\- \*\*Stage:** M1.5 complete. 

\- \*\*Godot version:** 4.7.2 (exact build in DEVELOPMENT_LOG.md).

\- \*\*Project path:** `E:\Krillion\project.godot\`

\- \*\*Web prototype (do not touch):** `E:\Krillion\voyager\`

\- \*\*Milestone:** M2 — Core Systems (In Progress).

\- \*\*Stage:** M2.2 complete (Domain logic and data are fully tested). 

\- \*\*Stage:** M2.3 is closed. M2.4 (Functional Console) is in progress.

\- \*\*Milestone:** M2 — Core Systems (In Progress).

\- \*\*Stage:** M2.5 (First complete gameplay loop) is complete and verified.

\- \*\*Milestone:** M3 — Question and Answer Intelligence (In Progress).

\- \*\*Stage:** M3.1 complete (Prototype content authored and validated). 

\- \*\*Godot version:** 4.7.2.

\- \*\*Project path:** `E:\Krillion\project.godot\`

\- \*\*Research pipeline:** R2 HTTP infrastructure implemented and tested (56 mocked tests
  passing); awaiting owner/ChatGPT review. R3 (canonical SQLite entity store) is not authorized.

\- \*\*Research docs:** `research/README.md` is current. `research/VOYAGER_RESEARCH_README.md`
  is a preserved historical handoff and is intentionally not kept in sync.







\## What exists

- **M0 Foundation:** `project.godot`, `main/main.tscn`, `screens/start_screen.tscn`, `themes/voyager_theme.tres`.
- **M1 Cockpit:** `cockpit/Cockpit.tscn` with a strictly empty `SpaceWindow`, physical frame block-out, and screen routing.
- **M2 Domain (Tested):** `DataLoader`, `FuzzyMatcher`, `Rarity`, `Navigation`, `Scoring`. All M2.2 and M2.3 logic is complete.
- **M2 Gameplay Loop (Tested & Integrated):**
  - `RunState`: Tracks score, streak, shields, distance.
  - `ExpeditionManager`: Headless turn processor. Returns `TurnResult` and enforces game-over.
  - `ConsoleController`: Reads input, runs the manager, updates HUD, and emits `waypoint_changed`.
  - `Cockpit`: Receives the signal and updates the floating `WaypointStatusLabel` (strictly outside `SpaceWindow`).
- **Testing:** GUT 9.x installed. 54 passing tests across 7 test scripts.


\## What does NOT exist yet



\- No gameplay UI (no typing console, no prompt display).

\- No game modes.

\- No persistence.

\- The cockpit is currently a static block-out with no interactive logic.

\- No gameplay, no data loading, no modes.

\- No autoloads, no tests, no audio.

\- No victory condition (reaching the horizon does not yet trigger a win screen).

\- No ship animations in the `SpaceWindow` (the label is the only visual representation of movement).

\- No game modes (Daily, Personal, Zen).



\## Immediate next action


**Gameplay:** Await approval for M3.2 (Integration).

The next phase will connect the newly authored `data/prototype_questions.json` to the game loop. This requires updating `AnswerProcessor` to accept manual tiers, and `ConsoleController` to cycle through the 16 questions.

**Research:** Await owner/ChatGPT review of R2. Do not start R3 (canonical SQLite entity store) until it is explicitly authorized. See `research/README.md` for R2 scope, test command, and limitations.


\## Rules for the next agent



\- Do not modify the web project.

\- Do not claim anything is tested unless it was opened in Godot and observed.

\- Do not start M1 before M0 is reviewed and approved.

\- Do not add GUT, autoloads, modes, gameplay, or the wider folder tree until a milestone requires them.

\- \*\*Prefer the Godot UI over hand-edited config files\*\* for version-sensitive sections (input map, autoload list, project settings). Hand-edited `.gd`, `.tscn`, `.tres` are fine; hand-edited `project.godot` sub-blocks are not.

\- When a decision has significant consequences, surface the alternatives before choosing.



\## Open design questions (not M0 blockers)



See DEVELOPMENT\_LOG.md §"Open decisions carried forward to M1+".

