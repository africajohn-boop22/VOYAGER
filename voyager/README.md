# VOYAGER — Cosmic Rarity Typing Odyssey

A Starfleet-themed typing game where the **rarity of your answer** decides how far the ship jumps. Type any valid answer, watch it get ranked against every other valid answer in that question's pool, and ride the resulting warp factor from Low Earth Orbit to the edge of the observable universe.

Built with **Vite + vanilla ES modules + Tailwind CSS v4**. No framework, no runtime CDN, no backend.

---

## Quick start

```bash
npm install
npm run dev      # http://localhost:5178
```

Production build and checks:

```bash
npm test         # unit + simulation + data-integrity tests
npm run build    # static output in dist/
npm run preview
```

---

## How the game works

1. **A prompt** asks for any member of a pool — a chemical element, a Best Picture winner, a US state, a Solar System moon, a Roman emperor, etc.
2. **Your answer** is matched against the pool with diacritic/punctuation folding, curated aliases, plural tolerance, and a small typo budget (0 edits for short answers, up to 2 for long ones).
3. **Rarity is pool-relative.** Answers are ranked by Wikipedia sitelink count as a popularity proxy, then mapped to a "sector survey" percentage:

   | Rank in pool | Survey % | Tier |
   | --- | --- | --- |
   | top ~22% | 90% → 45% | 1 · Common |
   | ~22–48% | 44% → 20% | 2 · Uncommon |
   | ~48–72% | 19% → 8% | 3 · Rare |
   | ~72–90% | 7% → 2% | 4 · Deep Cut |
   | bottom ~10% | 1.8% → 0.3% | 5 · One-in-a-Million |

   So "Hydrogen" is Common, "Oganesson" is One-in-a-Million. The pool is the whole sector — this is explicitly **sector survey rarity**, not a claim about real-world probability.

4. **The jump.** Turn 1 uses the blueprint's fixed ladder:

   | Tier | Destination |
   | --- | --- |
   | Common | The Moon |
   | Uncommon | Jupiter |
   | Rare | Neptune |
   | Deep Cut | Proxima Centauri |
   | One-in-a-Million | Crab Nebula |

   After that, each jump covers a fixed fraction of the **remaining logarithmic distance** (10% / 17% / 26% / 40% / 58%), with a one-waypoint floor so every valid answer makes visible progress. The ladder runs from `log10(408 km) = 2.61` to `log10(46.5 billion ly) = 23.64`.

5. **Pressure.** Three deflector shields. A wrong answer, duplicate answer, or expired 20-second clock costs one. Correct answers rebuild streaks (1.25× / 1.5× / 2×) and occasionally recharge a shield.

---

## What is in Milestone 1

- Working launch → flight → reveal → summary loop, no prototype blockers.
- 17 offline answer banks across 7 genres, with 800+ curated valid entities.
- Pool-relative rarity with all five tiers populated on large and small pools.
- 27 scientifically calibrated waypoints, each with catalog designation, object class, distance, light-travel time, three facts, a briefing, and a knowledge tier (`FULL TELEMETRY` / `TELESCOPE ONLY` / `FRONTIER`).
- 27 bundled NASA press photographs, with procedural planet art as an instant fallback.
- Responsive sensor dossier inside the reveal panel.
- Live canvas ascent: parallax starfield, warp streaks, explorer, destination orb, logarithmic altitude track.
- Nocturne Web Audio kit: chirps, shield hits, tier-scaled warp, victory and defeat cues.
- Persisted records and settings, keyboard-first flow, reduced-motion support.
- Universe atlas with all 27 nodes and sensor dossiers.
- Optional live Wikidata pools (off the source button). Curated entities for the same question are merged into live pools, so recent or weakly-linked answers are still accepted.

Deferred to later milestones: full sound design, interactive log ladder, ship classes, share cards, and additional live enrichment APIs.

---

## Project layout

```
voyager/
├─ index.html                  # single-page shell, all UI element IDs
├─ public/
│  ├─ favicon.svg
│  └─ img/waypoints/*.jpg      # 27 harvested NASA photographs
├─ scripts/fetch-imagery.mjs   # NASA Image Library harvester
├─ src/
│  ├─ main.js                  # boot, event wiring, single RAF loop
│  ├─ data/
│  │  ├─ waypoints.js          # 27-node ladder + telemetry
│  │  ├─ tiers.js              # rarity tiers, points, streak multipliers
│  │  ├─ imagery.json          # generated credit metadata
│  │  ├─ sparql.js             # optional live Wikidata queries
│  │  └─ prompts/              # curated offline banks by genre
│  ├─ game/
│  │  ├─ fuzzy.js              # normalisation + Damerau–Levenshtein matching
│  │  ├─ rarity.js             # pool rank → survey % → tier
│  │  ├─ navigation.js         # turn-one ladder + fractional warp math
│  │  ├─ state.js              # run state, localStorage records/settings
│  │  ├─ wikidata.js           # background live pool manager (opt-in)
│  │  ├─ nasa.js               # image candidates + live photo resolver (M3)
│  │  └─ flow.js               # round lifecycle / scoring / HUD updates
│  ├─ engine/
│  │  ├─ space.js              # DPR-aware canvas renderer
│  │  ├─ celestial.js          # image cache + destination art
│  │  └─ audio.js              # synthesised Web Audio bridge kit
│  ├─ ui/                      # dom, hud, console, dossier, atlas, screens
│  └─ styles/                  # Tailwind entry + LCARS bridge chrome
└─ tests/                      # fuzzy, rarity, navigation, prompts, wikidata, imagery
```

### Useful scripts

| Command | Purpose |
| --- | --- |
| `npm run dev` | Vite dev server on port 5178 |
| `npm run build` | Static production build |
| `npm test` | One-shot Vitest run |
| `npm run test:watch` | Watch mode |
| `npm run fetch:imagery` | Fill missing NASA waypoint photos |
| `npm run fetch:imagery -- --force` | Re-download all photos |

Add `?debug` to the URL for the debug strip: force a tier, jump directly to a waypoint, add/remove shields, or force a clock timeout.

---

## Scientific notes

- Distances use **logarithmic** spacing because the observable universe spans 23 orders of magnitude. A linear map would leave everything beyond Neptune as a single pixel.
- The 46.5 billion light-year horizon is the **comoving radius** of the observable universe, not the 13.8 billion light-year light-travel distance. The copy distinguishes emission time from present-day distance.
- `lightYears: 0` marks Solar System objects whose latency is better expressed in seconds/minutes/hours; the dossier uses each waypoint's `lightTime` for those.
- Waypoints below `TELESCOPE ONLY` or `FRONTIER` are labelled so the game never implies in-situ data that does not exist.
- "Particle Horizon" is used for the CMB surface; the atlas makes the logarithmic scale explicit.

---

## Accessibility and resilience

- Skip link to the typing console, labelled controls, live-region feedback, visible focus rings.
- `prefers-reduced-motion` removes warp streaks and ship sway and collapses animations.
- The clock pauses when the tab is hidden or the atlas is open.
- Audio starts only after a user gesture; every audio call fails silently.
- Offline-first: the game is fully playable with no network. Missing photos fall back to procedural art, never to a placeholder caption.
- Records/settings use `localStorage` defensively (private mode is fine).

---

## Credits

See [CREDITS.md](./CREDITS.md) for image provenance, fonts, and data sources.
