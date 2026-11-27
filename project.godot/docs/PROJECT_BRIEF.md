\# VOYAGER — Project Brief



> Permanent vision and requirements. Do not rewrite between milestones; append clarifications with a date.



\## What VOYAGER is



A space-exploration trivia game. Players type free-text answers. The \*\*rarity of each valid answer within its answer pool\*\* decides how far the ship travels, from Low Earth Orbit out toward the observable-universe horizon at 46.5 billion light-years.



The web prototype at `E:\\Krillion\\voyager\\` (Vite + vanilla ES modules) is the \*\*gameplay reference\*\*. It is not the technical target and must not be modified. Its domain rules — fuzzy matching, pool-relative rarity, navigation formula, scoring, shields, waypoint telemetry — are the behaviour Godot must reproduce (unless a design decision supersedes it; see DEVELOPMENT\_LOG.md).



\## Design pillars



1\. \*\*Typed answers, not multiple choice.\*\* A valid answer must always be accepted. Typos within a small budget must be forgiven.

2\. \*\*Rarity = distance.\*\* The more obscure a valid answer, the farther the ship jumps. Common answers advance steadily; exceptional answers leap.

3\. \*\*Two or three exceptional answers must not win the game.\*\* Progression guarantees (at least one waypoint per correct answer, minimum expedition length) protect this.

4\. \*\*Real astronomy, honestly labelled.\*\* Waypoints carry `provenance` (real / reconstructed / procedural) and `knowledge` (full telemetry / telescope-only / frontier) tags. The game must never imply in-situ data it does not have.

5\. \*\*Cockpit presentation is layered, not painted.\*\* The space window, cockpit frame, holographic readouts, console and reveal panel are separately controllable nodes. Never a single flattened image.



\## The three experiences



| Mode | Intent |

| --- | --- |

| \*\*Daily Expedition\*\* | Seven questions, twenty-five seconds each, a single shared daily challenge per calendar day. Rarer answers produce greater rewards. |

| \*\*Personal Exploration\*\* | Persistent cumulative exploration through real astronomical objects and large-scale structures. Progress and discoveries persist between sessions. |

| \*\*Zen Mode\*\* | Relaxing procedural exploration. No questions, countdowns, scoring or fail state. |



Mode design, persistence schema and the shared-daily mechanism are \*\*not yet finalised\*\*. See HANDOFF.md.



## Visual direction

Sitting inside a dark, cinematic, industrial spacecraft cockpit, looking out through a massive panoramic window.

- **First-person cockpit perspective:** Heavy, physical presence with a visible foreground console and floor.
- **Color palette:** Dark metallic grays and blacks, deep red structural accents, warm amber/orange holographic projections, and sparse cyan highlights. 
- **Window framing:** Angular, dark metallic struts and bezels that segment the view.
- **Displays:** Multiple angled, black-glass screens integrated into the physical console.
- **Hologram:** A prominent, warm amber/orange central holographic projection in the console.
- **The Empty Window Constraint:** The panoramic window aperture must remain strictly empty of static visuals. No starfields, planets, or background images will be baked into the cockpit scene. The window is reserved for future animated space imagery.

Target: **layered 2D composition with a 3D feel**. Not a fully simulated 3D ship.



\## Technical constraints



\- \*\*Engine:\*\* Godot 4.7 (exact build recorded in DEVELOPMENT\_LOG.md).

\- \*\*Language:\*\* GDScript.

\- \*\*Primary target:\*\* Windows 11 desktop.

\- \*\*Target hardware:\*\* i5-9600KF, GTX 1660 Super 6GB, 16GB RAM — must run smoothly at 60 fps at 1080p.

\- \*\*Local-first.\*\* Network use, if any, must be optional. The game must be fully playable offline.

\- \*\*No dependency bloat.\*\* Any new plugin or external library needs a written justification and project-director approval.



\## Non-negotiables



1\. The original web project is untouched.

2\. No gameplay code lands without a corresponding test in the Godot project (test framework: GUT, to be added after M0 review).

3\. No "verified" claim on any feature until it has been opened in the Godot editor and observed.



\*Last updated: 2026-11-25 (M0 complete).\*

