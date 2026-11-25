# Credits & provenance

## Imagery

All 27 waypoint photographs in `public/img/waypoints/` were downloaded from the **NASA Image and Video Library** (`images-api.nasa.gov`) by `scripts/fetch-imagery.mjs`. NASA content is generally not subject to copyright in the United States; use is subject to the [NASA Media Usage Guidelines](https://www.nasa.gov/nasa-brand-center/images-and-media/). NASA does not endorse this project.

Each file keeps its source URL, NASA ID, centre, and title in `src/data/imagery.json`. The in-game caption shows a short `NASA · <centre>` credit.

| Waypoint | File | NASA ID | Centre |
| --- | --- | --- | --- |
| Low Earth Orbit | `leo.jpg` | `iss074e0301064` | JSC |
| The Moon | `moon.jpg` | `as11-37-5545` | JSC |
| Venus | `venus.jpg` | `S91-50687` | JSC |
| Mars | `mars.jpg` | `S91-32389` | JSC |
| Ceres | `ceres.jpg` | `PIA21078` | JPL |
| Jupiter | `jupiter.jpg` | `PIA21770` | JPL |
| Saturn | `saturn.jpg` | `PIA22766` | JPL |
| Uranus | `uranus.jpg` | `PIA01984` | JPL |
| Neptune | `neptune.jpg` | `PIA01492` | JPL |
| Pluto | `pluto.jpg` | `PIA20545` | JPL |
| Heliopause | `heliopause.jpg` | `PIA17460` | JPL |
| Outer Oort Cloud | `oort.jpg` | `PIA17308` | JPL |
| Proxima Centauri | `proxima.jpg` | `GSFC_20171208_Archive_e000214` | GSFC |
| Sirius | `sirius.jpg` | `GSFC_20171208_Archive_e001783` | GSFC |
| TRAPPIST-1 | `trappist1.jpg` | `PIA22095` | JPL |
| Pleiades | `pleiades.jpg` | `PIA09262` | JPL |
| Orion Nebula | `orion.jpg` | `PIA04227` | JPL |
| Crab Nebula | `crab.jpg` | `PIA03606` | JPL |
| Pillars of Creation | `pillars.jpg` | `PIA25433` | JPL |
| Sagittarius A* | `sgrA.jpg` | `PIA13932` | JPL |
| Large Magellanic Cloud | `lmc.jpg` | `PIA14415` | JPL |
| Andromeda Galaxy | `andromeda.jpg` | `GSFC_20171208_Archive_e000833` | GSFC |
| Sombrero Galaxy | `sombrero.jpg` | `PIA15426` | JPL |
| Messier 87 | `virgo.jpg` | `PIA23122` | JPL |
| Coma Cluster | `coma.jpg` | `GSFC_20171208_Archive_e002070` | GSFC |
| TON 618 | `ton618.jpg` | `GSFC_20171208_Archive_e001152` | GSFC |
| Particle Horizon | `edge.jpg` | `PIA17449` | JPL |

Some images are artist concepts or instrument composites rather than direct photographs. The waypoint's `knowledge` field (`FULL TELEMETRY`, `TELESCOPE ONLY`, `FRONTIER`) states how much is directly measured.

The ship, starfield, altitude track, halos, and all fallback planet art are drawn procedurally on canvas — no third-party art assets.

## Typefaces

- **Inter** — SIL Open Font License 1.1, Rasmus Andersson.
- **JetBrains Mono** — SIL Open Font License 1.1, JetBrains.

Loaded from Google Fonts in `index.html`. The interface degrades to system sans/mono if the network is unavailable.

## Data & APIs

- **Wikidata** — optional live answer pools via the Wikidata Query Service (`query.wikidata.org`). Wikidata data is CC0. The game never blocks on it; the curated banks are the offline source of truth. Curated entities are merged into live pools to prevent false rejections.
- **Wikipedia sitelink counts** — used only as a within-pool popularity proxy for rarity ranking. Sitelinks are fetched as part of the optional SPARQL queries; no article text is used.
- **NASA Image and Video Library** — imagery only (`images-api.nasa.gov`).
- Astronomical facts and distances follow NASA, ESA, and IAU public reference values. Figures are rounded for display and labelled where a value is an estimate.

## Libraries

- [Vite](https://vite.dev/) — MIT
- [Tailwind CSS](https://tailwindcss.com/) — MIT
- [Vitest](https://vitest.dev/) — MIT

## Disclaimer

VOYAGER is an unofficial fan-made game. It is not affiliated with, endorsed by, or sponsored by NASA, ESA, CBS, Paramount, or the Star Trek franchise. “Starfleet”, “Starfleet-style”, and the delta motif are used descriptively; no Star Trek artwork or logos are included.

Rarity is **sector survey rarity** — a rank inside a particular question's answer pool. It is a game mechanic, not an empirical probability of a real-world event.
