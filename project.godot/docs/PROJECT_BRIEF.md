# VOYAGER - Project Brief

> Permanent vision and requirements. Add dated clarifications rather than rewriting established design decisions.

## What VOYAGER is

VOYAGER is a space-exploration trivia game. Players type free-text answers. The rarity of each valid answer within its answer pool determines how far the ship travels, with progression from Low Earth Orbit toward the observable-universe horizon.

The Godot implementation is the active game project. The original web prototype at `E:\Krillion\voyager\` is a gameplay and behavior reference, not the implementation target. It remains untouched.

The web prototype's domain rules - fuzzy matching, pool-relative rarity, navigation, scoring, shields, and waypoint telemetry - inform the Godot design. Those rules remain established intent unless the project owner approves a specific design change.

## Core gameplay concept

The player enters valid answers to free-text trivia prompts. Answer handling should:

- Accept exact answers and configured aliases.
- Forgive a small, length-dependent number of typos.
- Use normalization and fuzzy matching consistently.
- Award greater progress for rarer valid answers.
- Prevent exceptional answers alone from making the expedition trivial.
- Preserve a minimum expedition length and meaningful progress safeguards.

The permanent product goal is not merely to reach a destination quickly. It is to combine broad knowledge, risk, scoring, and astronomical progression into a coherent exploration experience.

## Design pillars

1. **Typed answers, not multiple choice.** Answers are entered as text. Valid aliases and a bounded typo allowance must be supported.
2. **Rarity determines distance.** More obscure valid answers within an answer pool produce greater distance rewards.
3. **Progression prevents exploitation.** At least one waypoint per correct answer and a minimum expedition length protect the game from being won by only a few exceptional answers.
4. **Astronomy is represented honestly.** Waypoints carry provenance and knowledge labels: real, reconstructed, or procedural; and full telemetry, telescope-only, or frontier. The interface must not imply that data is available in situ when it is not.
5. **The cockpit is layered.** The space window, frame, hologram, console, displays, and reveal panel are independently controllable visual components. The window must not be a flattened cockpit image.
6. **Local-first operation.** The game must remain playable offline, and network use must be optional.

## Intended game experiences

The following are permanent product directions. Their schemas and interaction details remain unresolved design decisions unless this brief explicitly records otherwise.

| Mode | Intended experience |
| --- | --- |
| **Daily Expedition** | A shared daily challenge: seven questions per expedition, twenty-five seconds per question, and the same seed or prompt set for a calendar day shared across players. Rarity affects rewards and progression. |
| **Personal Exploration** | Persistent cumulative exploration through real astronomical objects and structures, including progress and discoveries across sessions. |
| **Zen Mode** | Relaxed procedural exploration with no trivia, countdown, score, or fail state. |

Unresolved:

- Shared-daily persistence and synchronization mechanism.
- Personal Exploration persistence schema.
- Whether Personal Exploration uses the same turn loop or a distinct interaction model.
- Zen Mode interactions and presentation.
- Final navigation fractions and waypoint selection rules.

## Visual direction

The target is a dark, cinematic, industrial spacecraft cockpit viewed from the first person:

- Heavy physical console and floor presence.
- Dark metallic grays and blacks.
- Deep red structural accents.
- Warm amber and orange holographic projections.
- Sparse cyan telemetry highlights.
- Angular struts and bezels framing the panoramic window.
- Angled, black-glass displays integrated into the console.
- A prominent central holographic projection.

The Empty Window Constraint is permanent: the panoramic window aperture remains empty of static visuals. No baked starfields, planets, or background images may be placed in the cockpit scene. The window is reserved for future animated or dynamically rendered space imagery.

The primary visual target is a layered 2D composition that creates a strong 3D feel. It is not a full ship simulation.

## Technical architecture and constraints

- **Engine:** Godot 4.7-compatible project; the exact historical build is recorded in `DEVELOPMENT_LOG.md`.
- **Language:** GDScript.
- **Primary target:** Windows 11 desktop.
- **Reference hardware:** i5-9600KF, GTX 1660 Super 6 GB, 16 GB RAM; target 60 FPS at 1080p.
- **Repository layout:** the unified repository contains `project.godot/` for the game and `voyager/` for the untouched web prototype.
- **Rendering:** the project currently uses Godot's Forward Plus renderer.
- **Testing:** GUT is enabled for Godot unit and integration tests.
- **Domain separation:** gameplay rules should remain independent from scene and UI concerns where practical.
- **Data:** JSON is used for current data and prototype question pools.
- **Research boundary:** `project.godot/research/` is a separate local knowledge and HTTP-infrastructure workstream. It is not the game runtime and must not alter gameplay data or code without explicit authorization.
- **Dependencies:** avoid dependency bloat. Any new plugin or external library requires written justification and project-owner approval.

## Permanent project principles

1. Preserve the original web prototype unchanged.
2. Do not couple domain logic directly to scene behavior.
3. Do not add gameplay code without a corresponding test in the Godot project.
4. Do not describe a feature as verified until it is opened and observed in the Godot editor or otherwise tested through a documented command.
5. Do not run or live-test a network collector unless explicitly authorized.
6. Stop and surface an ambiguity or architecture conflict instead of silently choosing a design.
7. Keep the project brief for vision and enduring requirements; keep the development log chronological; keep the handoff operational.

Last reconciled: 2026-11-28.
