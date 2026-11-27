# VOYAGER

**VOYAGER** is a cosmic rarity-based typing game. Players enter valid answers to category prompts; each answer's rarity within its question pool determines the scale of the ship's journey through the universe.

This repository brings together two separate implementations:

- **Godot project** (`project.godot/`) - the active game development project.
- **Web prototype** (`voyager/`) - the earlier browser-based implementation, preserved as a reference. It has its own README, dependencies, and workflow.

The two projects are independent. Instructions for one should not be assumed to apply to the other.

## Repository layout

```text
Krillion/
|-- README.md
|-- project.godot/               # Active Godot game
|   |-- project.godot            # Godot project configuration
|   |-- docs/                    # Project brief, development log, handoff
|   |-- tests/                   # Godot GUT tests
|   |-- research/                # Research tooling and Python tests
|   `-- addons/gut/              # Bundled GUT test framework
`-- voyager/                     # Preserved web prototype
    |-- README.md
    |-- package.json
    |-- package-lock.json
    |-- src/
    `-- tests/
```

## Active game: Godot

### Requirements

- Godot 4.7.
- Bundled GUT 9.7.1 testing add-on.

### Open and run

If Godot is already installed, open the Godot Project Manager, choose **Import**, and select `project.godot/project.godot` inside this repository.

Open the imported project and press **F5** to run the configured main scene, or **F6** to run the current scene.

The configured main scene is `res://main/main.tscn`.

### Godot tests

Eight GUT test scripts are located in `project.godot/tests/`.

Open the project in Godot and use the GUT panel/test runner provided by the enabled GUT add-on.

The repository also contains four Python test modules under `project.godot/research/tests/`. These exercise research infrastructure, not Godot gameplay.

From the `project.godot/` directory, run:

```powershell
python -m unittest discover -s research\tests -p "test_*.py" -v
```

The presence of test files does not mean they have passed recently. Refer to the development log and handoff for historical results and current verification status.

## Preserved web prototype

The browser prototype lives in `voyager/` and is maintained separately from the active Godot game.

### Requirements

- Node.js 20.19+, 22.12+, or 23.5+.
- npm, bundled with Node.js.

These versions reflect the supported ranges declared by the locked Vite toolchain.

### Install and run

From the repository root:

```powershell
cd voyager
npm ci
npm run dev
```

Vite prints the local development URL in the terminal. The prototype README documents port `5178`.

### Prototype checks and build

Run these from `voyager/`:

```powershell
npm test
npm run build
npm run preview
```

Other available scripts are documented in [voyager/README.md](voyager/README.md).

The web prototype's gameplay details and timing belong to that implementation and should not be treated as the current Godot game's specification.

## Current Godot design requirements and status

The current Daily Expedition design requirements are:

- **7 questions** per expedition.
- **25 seconds** per question.
- A common daily seed or prompt set for a calendar day, shared across players.

These are established design requirements, not a claim that the complete daily challenge, persistence, or cross-player synchronization has been implemented or verified.

Consult the handoff and development log for the distinction between implemented work, pending integration, and runtime verification still required.

## Project documentation

The active Godot project's maintained documentation is in `project.godot/docs/`:

- [PROJECT_BRIEF.md](project.godot/docs/PROJECT_BRIEF.md) - permanent project purpose, principles, and design direction.
- [DEVELOPMENT_LOG.md](project.godot/docs/DEVELOPMENT_LOG.md) - milestone history, technical decisions, and development record.
- [HANDOFF.md](project.godot/docs/HANDOFF.md) - current implementation status, verification caveats, and recommended next steps.

For web prototype-specific architecture and commands, see [voyager/README.md](voyager/README.md).

## Repository boundaries

- Treat `project.godot/` as the active Godot game project.
- Treat `voyager/` as the preserved web prototype; do not modify it as part of Godot gameplay work unless explicitly requested.
- Keep research tooling and its tests distinct from gameplay code and GUT tests.
- Do not treat historical test counts as current passing results. Record fresh results only after actually running the relevant tests.
