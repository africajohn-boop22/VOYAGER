# VOYAGER — Final Gameplay & Pre-Migration Design Audit

**Mode:** read-only assessment. No application source, documentation, assets, dependencies, Git configuration or directory structure were modified in producing this report. The only file created is this document.
**Date:** 2026-11-25 · **Web reference:** `E:\Krillion\voyager` (Milestone 0 + 1 complete) · **Target:** Godot 4.x, first-person cockpit presentation.

**How evidence in this report was produced**

- All formulas were read from the live source files (`src/game/navigation.js`, `rarity.js`, `fuzzy.js`, `state.js`, `flow.js`, `src/data/tiers.js`, `waypoints.js`, `prompts/index.js`).
- All simulations were executed **in memory** with `node --input-type=module -e …`, importing the *real* project modules (`COSMIC_WAYPOINTS`, `EDGE_LOGKM`, `nextLogKm`, `waypointIndexForLogKm`, `TIERS`, `streakMultiplier`). Candidate formulas were substituted as in-memory functions; **no file on disk was changed**. PRNG: mulberry32 with fixed per-cell seeds, so every number below is reproducible.
- `npm test` was re-run this session: **6 files, 41 tests, 41 passed (537 ms)**.
- Prompt inventory verified live: **17 prompts, 811 entities, 7 genres, pool sizes 8–197 (median 28)**.
- The six-answer flight log quoted in the previous audit was re-verified against the implementation (§3.3).

---

## 1. Executive summary

1. **The web prototype is complete, tested and healthy.** 41/41 tests pass, the build is clean, browser verification (play → reveal → dossier → atlas → victory → records), mobile layout and Lighthouse 100/100/100 were all confirmed in prior sessions. Git: `master`, 2 commits, no remote.
2. **The navigation defect is real but is only half the problem.** The tier-independent waypoint floor (`nextNode.logKm + 0.001`) makes several waypoints produce *identical destinations for every rarity tier* — at Coma Cluster and Virgo even the raw distance is identical for all five tiers under current fractions. The previously proposed **tier-scaled floor (K-coefficients) was simulated and is rejected**: it makes the game *faster* (minimum expedition drops from 5 answers to 4), lets a One-in-a-Million answer at Coma jump **directly to the Particle Horizon, skipping TON 618**, and reduces tie-cells only from 22 → 21.
3. **The deeper problem is pacing.** Current system: a balanced player finishes in **8.5 prompts**, an extraordinary player in **7.1**, and the theoretical minimum expedition is **5 answers**. This directly violates "rarity should accelerate exploration, not eliminate it".
4. **Recommended fix — five numbers, one file.** Change `fraction` in `src/data/tiers.js` from `0.10 / 0.17 / 0.26 / 0.40 / 0.58` to **`0.10 / 0.14 / 0.18 / 0.24 / 0.30`** (candidate **C7**, evaluated against 17 candidates). Nothing else in `navigation.js` changes. All 41 existing tests remain valid (verified: no test asserts fraction values; simulated test bounds pass: avg 10.46, min 7, max 16, 0 failures vs asserted `6 < avg < 45`, `min ≥ 5`, `max < 80`).
5. **C7 results (10,000 runs/cell, real shield-recharge rules):** normal expeditions (mostly-Common) average **16.8 prompts** (target 15–25 ✓); all-Common **17.8** (unchanged from today — Common players feel no change); skilled **13.3**; Deep-Cut specialists **11.8**; extraordinary **9.8** (42 % fewer than normal ✓ noticeable advantage); **minimum possible expedition = 7 answers even with seven straight One-in-a-Million hits** — two or three exceptional answers can never win ✓.
6. **The tier floor at the end of the ladder is structurally irreducible.** At Virgo/Coma/TON 618 no formula can differentiate tiers at *node-name* level without skipping waypoints (proof in §4.3). The correct fix is **presentation, not math**: record and display the per-answer jump distance (§9). The tier-independent floor is kept because it is simultaneously the "every correct answer advances ≥1 waypoint" guarantee **and** the monotonicity anchor.
7. **Seven One-in-a-Million** is feasible, spectacular and genuinely exceptional: a perfect all-transwarp expedition is *exactly* 7 questions / 7 OIM; probability of logging 7 OIM in a winning run is **0.15 % even for a player whose answers are already 30 % One-in-a-Million** (0.00 % at a still-generous 20 %). It is never required for victory (all-Common completes in 17–19). The counter already exists in code (`run.mythicCount`); only the award/UI is missing (§8).
8. **Godot migration is unblocked.** All domain logic is pure and DOM-free; the recommended change reduces to a JSON data value. §12–§13 give the scene architecture for the layered first-person cockpit, data formats, testing strategy and a 12-stage roadmap with dependencies.

---

## 2. Current technical state

| Area | State |
| --- | --- |
| Stack | Vite 8 + vanilla ES modules + Tailwind v4 (`@tailwindcss/vite`), zero runtime deps, 4 dev deps (vite, tailwindcss, @tailwindcss/vite, vitest) |
| Scripts | `dev` (port 5178), `build`, `preview`, `test`, `test:watch`, `fetch:imagery [-- --force]` |
| Tests | 6 files / **41 tests, all passing** (fuzzy, rarity, navigation incl. 10 000-run simulation, prompts, wikidata, imagery) |
| Build | `dist/` 18.09 kB HTML + 51.01 kB CSS + 97.03 kB JS, no warnings |
| Waypoints | **27** nodes, logKm 2.61 (408 km LEO) → 23.64 (46.5 B ly Particle Horizon) |
| Question banks | **17 prompts / 811 entities / 7 genres**, pools 8–197 (median 28), ranked by Wikidata sitelinks |
| Rarity | 5 tiers (Common/Uncommon/Rare/Deep Cut/One-in-a-Million), pool-relative survey % |
| Imagery | 27 bundled NASA JPEGs (2.8 MB) + `scripts/fetch-imagery.mjs` repeatable harvester + `CREDITS.md` provenance |
| Live data | Wikidata SPARQL pools **opt-in** (`enabled=false` default), unioned with curated banks via `mergeLocalEntities()` |
| Modes present | Timed toggle (20 s), genre picker, offline/Wikidata source toggle, hints, atlas modal, records in `localStorage` (`voyager_records_v2`, `voyager_settings_v2`), `?debug` strip |
| Modes absent | Daily Expedition, Personal Exploration (as a named mode), Zen Mode — **grep-confirmed absent** from `src/` and `public/` |
| Git | `master`, 2 commits (`b206b73` feat M0+M1, `f841663` a11y), 75 tracked files, **no remote**; single untracked dir `voyager-asset-pipeline/` (169 MB, disposition undecided) |
| Toolchain | Node v26.13.1, npm 11.20.0, Git 2.56.1 (PATH must be refreshed per PowerShell call) |

**Architecture (unchanged from handover):** `data → game → ui/engine`, wired by `src/main.js` (single RAF loop). Round lifecycle: `TYPING → REVEAL → (next prompt | end)` in `src/game/flow.js`; run state in `src/game/state.js`; pure math in `navigation.js` / `rarity.js` / `fuzzy.js`.

---

## 3. Verified gameplay behaviour

### 3.1 Automated evidence (re-verified this session)

`npm test` → **41 passed**. Coverage relevant to this audit:

- **Turn-1 blueprint**: exact destinations Moon 5.58 / Jupiter 8.89 / Neptune 9.65 / Proxima 13.60 / Crab 16.79 asserted numerically and by resolved id.
- **Later jumps**: ≥1 waypoint of progress for every tier at every node; monotone non-decreasing; bounded by `EDGE_LOGKM`; every tier reaches the horizon in < 80 steps.
- **10 000-run simulation**: every random voyage finishes; average ∈ (6, 45); min ≥ 5; max < 80.
- Progress/milestones, heliopause-crossing flag, victory flag at the horizon.
- Fuzzy matching (incl. single-char exact answers, `+`/`#` handling), rarity classification, prompt shape, live-template↔local-bank coverage, all 27 imagery files present with provenance.

### 3.2 Browser evidence (prior session)

Launch → play → reveal → dossier with real photo → timeout/shield handling → atlas (27 nodes, 8 zones) → **victory path** (jump to `edge`, correct answer → "Particle horizon reached", 46.5 B ly) → end screen → records persistence; zero console errors; mobile 390×844 no overflow; Lighthouse accessibility/best-practices/SEO = 100/100/100.

### 3.3 Six-answer flight log replay (previous audit, re-confirmed)

| # | Answer | Tier | Formula step | Result | Pts check |
| --- | --- | --- | --- | --- | --- |
| 00 | — | — | departure `cur = 2.61` | LEO | START |
| 01 | St. Louis | OIM 0.3 % | **turn-1 scripted** `TURN_ONE[5] = 16.79` | Crab Nebula ✓ | 1000×1.0 = 1 000 ✓ |
| 02 | My Neighbor Totoro | Common 82 % | 16.79 + 6.85×0.10 = 17.475 → snap ±0.15 → sgrA | Sagittarius A\* ✓ | 200×1.25 = 250 ✓ |
| 03 | Francis Halzen | OIM 0.3 % | 17.475 + 6.165×0.58 = 21.051 → last-passed virgo | Messier 87 ✓ | 1000×1.25 = 1 250 ✓ |
| 04 | Japan | Common 86 % | raw 21.310 < **floor** 21.481 → floor binds → coma | Coma Cluster ✓ | 200×1.5 = 300 ✓ |
| 05 | Up | Common 58 % | raw 21.697 < **floor** 23.011 → floor binds → ton618 | TON 618 ✓ | 200×1.5 = 300 ✓ |
| 06 | Augustus | Common 90 % | floor = edge+0.001 → clamp 23.64 → victory | Particle Horizon ✓ | 200×2.0 = 400 + `500 + shields×250` |

**Verdict: fully consistent.** This log also demonstrates both phenomena discussed below: a *later* Common answer (Coma, 321 M ly) lands farther than an *earlier* OIM answer (Virgo, 53.5 M ly) because destinations are cumulative (§4.1), and answers 04–06 are floor-bound (the tier-blind tail, §4.2).

### 3.4 Harness self-validation

The simulation harness reproduces every previously published figure from the real code: uniform-tier average **7.72** (published ≈7.7), all-OIM minimum **5**, all-Common **17**, tie-cells **22 of 26**, all-identical cells **3** (`virgo→coma`, `coma→ton618`, `ton618→edge`).

---

## 4. Navigation defect analysis

### 4.1 What the defect is (and is not)

**Is not a defect:** destinations never go backwards, and at any *fixed* position a higher tier never produces a strictly closer destination than a lower tier (verified by exhaustive sweep: 0 inversions over 26 nodes × 5 tiers × 4 jump indices; snap function also monotone).

**Is a defect (two parts):**

1. **Tier-blind cells.** The floor `nextNode.logKm + 0.001` is applied identically to all tiers. Whenever a tier's natural jump (`remaining × fraction`) is smaller than the gap to the next waypoint, *every* tier receives the identical result. Under current fractions **22 of 26 start nodes have fewer than 5 distinct destinations**, and at **3 nodes all five tiers produce byte-identical results** (`virgo→coma`, `coma→ton618`, `ton618→edge`). At Coma Cluster the raw `logKm` is identical too (23.011 for all tiers) — an OIM answer there travels exactly as far as a Common answer.
2. **Cumulative-destination confusion.** The flight log records *arrival nodes*, not per-answer jumps, so a Common answer given later always displays a farther destination than an OIM answer given earlier (§3.3 rows 03→04). This is presentation, not math.

### 4.2 Why the previously proposed tier-scaled floor is rejected

Proposal under test: `floor = currentLogKm + gap × K[tier]`, `K = {1: 1.0, 1.15, 1.35, 1.6, 2.0}` (candidate **C1**).

Measured against the current system (C0):

| Metric | C0 current | C1 K-proposal | Direction |
| --- | --- | --- | --- |
| Minimum expedition (all-OIM) | 5 answers | **4 answers** | ✗ worse |
| Minimum expedition (all-Deep-Cut) | 6 | **5** | ✗ worse |
| Mean prompts, balanced player | 8.5 | **7.9** | ✗ faster |
| Mean prompts, casual player | 15.2 | **14.8** | ✗ faster |
| Tie-cells (of 26) | 22 | 21 | ~ negligible |
| All-identical cells | 3 | 2 | ✗ "fixed" only by skipping |
| Waypoint skipping | — | **Coma + OIM → Particle Horizon directly, TON 618 skipped** | ✗ violates expedition integrity |

Mechanism: at Coma the gap to TON 618 is 1.531; `K₅ = 2.0` yields `21.48 + 3.062 = 24.54`, clamped to 23.64 = **edge**. Any `K₅ ≥ 1.315` at Coma skips the final waypoint. Meanwhile mild K variants (**C15** `K = {1, 1.15, 1.25, 1.3, 1.3}`, **C16** `K = {1, 1.10, 1.15, 1.20, 1.25}`, both on top of the recommended fractions) produced **zero measurable change**: identical tie counts (25/4), identical waypoint-landing rates (within 0.5 pp), identical pacing. A floor bonus smaller than one node boundary is invisible; a floor bonus larger than one node boundary skips waypoints. **There is no useful middle — the K-floor is rejected in both mild and aggressive forms.**

### 4.3 Structural proof: node-name ties cannot be removed by any formula

At a floor-bound cell, tiers differ only if a tier's result crosses a *different node boundary* than another tier's:

- **At Coma** (gap 1.531): under the recommended fractions the largest possible natural jump is `2.16 × 0.30 = 0.65 < 1.531` → floor binds for **all** tiers → identical raw 23.011 → identical node. Differentiation requires `step ≥ 2.01` (reach edge) → i.e. skipping TON 618.
- **At Virgo** (gap 0.781): T1–T4 are floor-bound (naturals 0.29–0.65 < 0.781) → 21.481; T5 natural 0.882 → 21.582. Both resolve to **Coma Cluster** (last-passed rule). Reaching a different node requires `step ≥ 2.16` → `K₅ ≥ 2.77`.
- **Generalising:** in a big-gap cell the only alternative to "the next waypoint" is "the waypoint after that", which *is* a skip. Therefore:

> **Any formula that preserves (a) ≥1-waypoint progress and (b) no waypoint skipping will leave the tail cells tier-identical at node-name level. The tier-differentiating signal at those cells must be moved into the presentation layer (per-answer jump distance, §9).**

Two alternatives were analysed and rejected:

- **Remove the floor** → low tiers stall: at Virgo a Common natural jump (0.29) resolves back to Virgo itself → *zero* progress, breaking the "every valid answer moves you" guarantee.
- **Round mid-gap results to the nearest node (drop the ±0.15 tolerance)** → does not remove ties (results are still `max(natural, floor)`), and rounding *down* would reintroduce stalls.

**The tier-independent floor is therefore retained**: it is the progress guarantee *and* the monotonicity anchor (`result_t = max(natural_t, floor)` with `natural` monotone ⇒ ordered by tier).

### 4.4 The final TON 618 → Particle Horizon transition

From TON 618 (23.011) the floor for every tier is `edge + 0.001`, clamped to 23.64 → **any correct answer completes the expedition**. Verified for all candidates. This is appropriate: the finale never stalls regardless of the player's knowledge, the last answer still awards points/streak, and the rarity advantage has already expressed itself in *reaching* the finale sooner. Keep as is. (The last ~3 answers — Virgo→Coma→TON 618→Horizon — are effectively a "final approach" sequence where all tiers converge; this is the same irreducible tail described in §4.3 and is acceptable as a closing beat.)

---

## 5. Candidate formula comparisons

All candidates keep the current structure — scripted turn-1, `raw = cur + max(0.12, remaining × fraction[tier])`, tier-independent floor, ±0.15 snap, `EDGE` clamp — and differ only in the fraction vector `f = [T1…T5]` and optionally a floor form (K or cap). "Ties" = start nodes where fewer than 5 distinct destinations exist (26 evaluated); "allTie" = nodes where all five tiers give the identical destination. Means are prompts-to-victory over 10 000 runs/cell.

| ID | fractions f1…f5 | floor | min exp. (OIM/DC/Common) | casual | balanced | extraord | ties/allTie | Verdict |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| **C0** | .10 .17 .26 .40 .58 | current | **5 / 6 / 17** | 15.2 | **8.5** | **7.1** | 22 / 3 | Baseline — too fast |
| **C1** | .10 .17 .26 .40 .58 | K 1/1.15/1.35/1.6/2.0 | 4 / 5 / 17 | 14.8 | 7.9 | 6.5 | 21 / 2 | **Rejected** — faster, skips TON 618 |
| C2 | .07 .119 .182 .28 .406 (×0.70) | current | 6 / 8 / 19 | 17.7 | 10.4 | 8.7 | 26 / 3 | Rejected — min exp. 6 |
| C3 | .055 .0935 .143 .22 .319 (×0.55) | current | 6 / 9 / 21 | 19.3 | 11.7 | 10.0 | 26 / 4 | Rejected — min exp. 6, Common slowed |
| C4 | .10 .17 .21 .28 .36 | current | 6 / 8 / 17 | 15.7 | 10.4 | 8.8 | 26 / 4 | Rejected — insufficient |
| C5 | .07 .11 .16 .23 .31 | K mild | 5 / 9 / 19 | 18.0 | 11.4 | 9.8 | 26 / 4 | Rejected — min exp. 5 |
| C6 | C0 fractions | **cap 1.5** | 7 / 9 / 17 | 16.5 | 11.8 | 10.4 | 26 / **18** | **Rejected** — global cap makes 18/26 cells tier-blind |
| **C7** | **.10 .14 .18 .24 .30** | current | **7 / 9 / 17** | **16.5** | **11.3** | **9.8** | 25 / 4 | **RECOMMENDED** |
| C8 | .08 .12 .17 .23 .30 | K mild | 7 / 9 / 19 | 17.6 | 11.5 | 9.8 | 26 / 4 | Rejected — no benefit over C7 |
| C9 | .10 .13 .17 .21 .26 | current | 7 / 10 / 17 | 16.7 | 12.1 | 10.6 | 25 / **10** | Rejected — allTie jumps to 10 |
| C10 | .10 .12 .15 .19 .24 | current | 7 / 10 / 17 | 17.0 | 12.5 | 11.1 | 26 / **11** | Rejected — allTie 11 |
| C11 | .09 .12 .15 .19 .24 | current | 7 / 10 / 18 | 17.3 | 12.6 | 11.1 | 26 / 10 | Rejected — as C10 |
| C12 | .08 .11 .14 .18 .23 | current | 8 / 10 / 19 | 18.2 | 12.9 | 11.4 | 26 / 13 | Rejected — allTie 13, casual too slow |
| C13 | .10 .14 .18 .22 .28 | current | 7 / 9 / 17 | 16.5 | 11.6 | 10.0 | 25 / 6 | Near-miss (6 allTie vs C7's 4) |
| C14 | .07 .10 .13 .17 .22 | current | 8 / 11 / 19 | 18.5 | 13.1 | 11.7 | 26 / 13 | Rejected — allTie 13 |
| C15 | C7 + K 1/1.15/1.25/1.3/1.3 | K mild | 7 / 9 / 17 | ≈16.5 | ≈11.3 | ≈9.8 | 25 / 4 | Rejected — **no measurable effect** |
| C16 | C7 + K 1/1.10/1.15/1.20/1.25 | K mild | 7 / 9 / 17 | ≈16.5 | ≈11.3 | ≈9.8 | 25 / 4 | Rejected — **no measurable effect** |

**Key trade-off discovered:** slowing the top tiers *necessarily* converts differentiated cells into tier-blind cells (floor dominates more often). C0 → C7 moves ties 22 → 25 and allTie 3 → 4; deeper compression (C9–C14) pushes allTie to 10–13, which would make the game feel tier-blind — the opposite of "rarity accelerates exploration". C7 is the point on this curve that satisfies every pacing target with the smallest tie regression. The tie regression is addressed by presentation (§9), not by math.

**Why C7 specifically:**

- `f1 = 0.10` **unchanged** → Common players experience byte-identical behaviour to today (all-Common run = 17 answers, same as C0). "Common: reliable, steady forward progress" is preserved exactly.
- Nearly linear tier ladder: jump distance ratio 1 : 1.26 : 1.54 : 1.99 : 2.46 (measured, see §6.3) — each tier reads as a clear step up without the current 1 : 4.7 stretch.
- Minimum expedition = **7** (all-OIM) and **9** (all-Deep-Cut) → "two or three exceptional answers" cannot win, by construction.
- Deep-Cut-only expeditions take 9 answers — "exceptional jumps" without trivialising.
- Only five values in one file change (`src/data/tiers.js` lines 14/25/36/47/62). `navigation.js`, its tests and every verified invariant stay untouched.

---

## 6. Expedition simulation — methodology and results

### 6.1 Methodology

- **Engine:** real `COSMIC_WAYPOINTS` (27), real `nextLogKm`/`waypointIndexForLogKm` (or the in-memory candidate replacing only the fraction/floor terms), real `TIERS`/`streakMultiplier`, real turn-1 ladder, real `EDGE_LOGKM`.
- **Run loop (mirrors `flow.js`/`state.js` exactly):** start `logKm = 2.61`, 3 shields, streak 0. Each *prompt*: draw tier from the profile distribution → with probability `1 − accuracy` the answer fails (shield −1, streak reset, no progress; run ends at shields 0) → otherwise advance navigation, `jumps += 1` (turn-1 uses `jumps == 0`), `streak += 1`, `score += round(basePts × streakMultiplier(streak))`, **shield recharge: `+1` when `shields < 3` and (`tier == 5` or `streak % 4 == 0`)** — the real rule from `flow.js:243-246` → victory bonus `500 + shields × 250` when the resolved node is `edge`. Duplicate answers are folded into the accuracy term.
- **Profiles (assumptions — tier distribution per prompt, and accuracy = P(correct within 20 s, non-duplicate)):

  | Profile | T1…T5 distribution | Accuracy | Represents |
  | --- | --- | --- | --- |
  | allcommon | 100 % Common | 0.95 | casual learner, familiar answers only |
  | casual | .70 .20 .08 .015 .005 | 0.90 | **"normal" player** |
  | balanced | .20 .20 .20 .20 .20 | 0.85 | strong generalist (20 % top-tier answers) |
  | skilled | .25 .25 .30 .15 .05 | 0.90 | frequent Rare answers |
  | deepcut | .15 .20 .25 .30 .10 | 0.90 | Deep-Cut specialist |
  | extraord | .10 .15 .20 .25 .30 | 0.95 | OIM-heavy savant |
  | sevenoim | .40 .35 .25 0 0 + forced OIM with p = 0.15 until 7 logged | 0.95 | engineered "7-OIM expedition" |
- **Sampling:** 10 000 runs per cell (20 000 for the economy table); mulberry32 PRNG, seed = `1000·candidate + 97·profile + 1` (reproducible).
- **Reported:** length stats are over *completed* runs; threshold percentages are over **all** runs (a failed run counts as not completed within any threshold).

### 6.2 Primary results — prompts to victory (with real shield recharge)

| Candidate / profile | mean | median | min | max | p90 | ≤10 | ≤15 | ≤20 | ≤25 | ≤30 | completion |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| C0 / allcommon | 17.8 | 18 | 17 | 22 | 19 | 0.0 % | 0.0 % | 97.3 % | 97.6 % | 97.6 % | 97.6 % |
| C0 / casual | 15.5 | 16 | 5 | 22 | 18 | 1.6 % | 41.6 % | 88.8 % | 89.0 % | 89.0 % | 89.0 % |
| C0 / balanced | **8.7** | 9 | **5** | 17 | 11 | 73.6 % | 89.5 % | 89.6 % | 89.6 % | 89.6 % | 89.6 % |
| C0 / skilled | 10.5 | 10 | 5 | 19 | 13 | 47.0 % | 93.2 % | 93.7 % | 93.7 % | 93.7 % | 93.7 % |
| C0 / deepcut | 8.8 | 9 | 5 | 16 | 11 | 79.3 % | 95.0 % | 95.0 % | 95.0 % | 95.0 % | 95.0 % |
| C0 / extraord | **7.1** | 7 | 5 | 15 | 9 | 97.5 % | 99.6 % | 99.6 % | 99.6 % | 99.6 % | 99.6 % |
| C0 / sevenoim | 10.1 | 10 | 5 | 18 | 14 | 59.5 % | 97.8 % | 99.2 % | 99.2 % | 99.2 % | 99.2 % |
| **C7** / allcommon | 17.8 | 18 | 17 | 22 | 19 | 0.0 % | 0.0 % | 97.5 % | 98.0 % | 98.0 % | 98.0 % |
| **C7** / casual | **16.8** | 17 | 8 | 22 | 19 | 0.4 % | 18.3 % | 86.7 % | 87.4 % | 87.4 % | 87.4 % |
| **C7** / balanced | 11.8 | 12 | 7 | 20 | 15 | 24.9 % | 81.7 % | 85.7 % | 85.7 % | 85.7 % | 85.7 % |
| **C7** / skilled | 13.3 | 13 | 7 | 20 | 16 | 7.1 % | 80.7 % | 91.1 % | 91.1 % | 91.1 % | 91.1 % |
| **C7** / deepcut | 11.8 | 12 | 7 | 19 | 14 | 23.7 % | 91.0 % | 93.1 % | 93.1 % | 93.1 % | 93.1 % |
| **C7** / extraord | 9.8 | 10 | 7 | 17 | 12 | 64.5 % | 99.5 % | 99.6 % | 99.6 % | 99.6 % | 99.6 % |
| **C7** / sevenoim | 12.8 | 13 | 7 | 19 | 15 | 15.7 % | 90.8 % | 99.0 % | 99.0 % | 99.0 % | 99.0 % |

**Against the design targets:**

| Target | Result under C7 | Verdict |
| --- | --- | --- |
| Normal expeditions ≈ 15–25 questions | casual **16.8** (median 17, p90 19); all-Common **17.8** | ✓ |
| Skilled players progress faster | skilled 13.3 < casual 16.8; deepcut 11.8; extraordinary 9.8 | ✓ |
| Exceptional answers give a noticeable advantage | extraordinary finishes **42 % sooner** than casual; per-jump 2.46× distance (§6.3) | ✓ |
| Two/three exceptional answers must not trivialise | minimum expedition = **7** answers (all-OIM), **9** (all-Deep-Cut) — 2–3 impossible | ✓ |
| Common-only runs must complete | 17–19 answers, **98 % completion**, behaviour **identical to today** | ✓ |
| Fastest observed completion | 7 (all-OIM) / 8 (casual min) / 7 (all-Common max run = 22 incl. wrongs) | ✓ no 5-answer sprints |

**Interpretation note (design decision #1):** the "balanced" profile draws 20 % top-tier answers — stronger play than the mostly-Common "normal" profile — so it lands at 11.8 rather than inside 15–25. Under any candidate that keeps casual ≤ 25, balanced cannot also reach 15 without the deep compression of C9–C14, which is rejected for tier-blindness (allTie 10–13). **Recommendation: define "normal" as the mostly-Common/all-Common player (16.8–17.8 ✓) and treat 9.8–13.3 as the "skilled players progress faster" band.** If playtesters insist the *balanced* profile exceed 15 questions, the clean lever is **more waypoints** (content, not math) — out of scope while the 27-node ladder is preserved.

### 6.3 Per-tier progression (does rarity produce meaningfully greater travel?)

Mean jump over a 52-position grid (every node + mid-gap probe), jump-index ≥ 1:

| Candidate | T1 Common | T2 Uncommon | T3 Rare | T4 Deep Cut | T5 OIM |
| --- | --- | --- | --- | --- | --- |
| C0 current | 1.25 logKm / 1.9 nodes | 1.84 / 2.5 | 2.68 / 3.4 | 4.09 / 5.5 | 5.89 / 8.3 |
| **C7 recommended** | 1.25 / 1.9 | 1.57 / 2.3 | 1.93 / 2.6 | 2.49 / 3.2 | **3.08 / 4.1** |

C7 keeps OIM at **2.46× the distance and 2.16× the waypoint progress of Common**, strictly monotone at every probed position (verified: 0 inversions). Raw-distance ordering also holds mid-gap because both terms (`natural`, `floor`) are monotone in tier.

### 6.4 Waypoint skipping (balanced profile, 10 000 runs)

| Metric | C0 | C7 |
| --- | --- | --- |
| Mean of per-run largest single-jump skip | 10.6 nodes | 9.3 nodes |
| Largest single jump observed | 16 nodes (turn-1 OIM: LEO → Crab) | 16 nodes (same, scripted) |
| Mean jumps per run skipping ≥ 3 nodes | 2.30 | 2.02 |
| Runs **never landing on** Heliopause | 69.2 % | 59.1 % |
| …never landing on Proxima Centauri | 77.1 % | 74.8 % |
| …never landing on Sagittarius A\* | 61.4 % | **41.7 %** |
| …never landing on Andromeda | 39.7 % | **3.7 %** |
| Mean distinct waypoints landed (of 27) | 7.6 | **10.3** |

Slower jumps land on markedly more of the ladder (exploration feel ↑). Heliopause/Proxima are rarely *landed on* because they are mostly passed at high speed (Proxima is a turn-1 destination for Deep-Cut only). Recommendation: mark nodes the ship *passes through* as "flyby" in the atlas/flight log rather than forcing landings (decision #4).

### 6.5 The seven-OIM expedition

Deterministic sequences under C7:

| Sequence | Questions | OIM logged | Note |
| --- | --- | --- | --- |
| All One-in-a-Million | **7** | **7** | Theoretical fastest expedition = the achievement itself |
| All Deep Cut | 9 | 0 | |
| All Common | 17 | 0 | |
| OIM, Common, OIM, Common… | 7 | 4 | |
| 3×OIM, Common, 3×OIM, Common… | 7 | 6 | |

Probabilities of logging ≥ 7 OIM in a **winning** run under C7 (10 000 runs/cell):

| Player's OIM share of answers | mean OIM/run | P(≥ 7 OIM) |
| --- | --- | --- |
| 20 % (already fantastical) | 2.10 | **0.00 %** |
| 30 % (extraord profile) | 2.79 | **0.15 %** |
| 40 % | 3.40 | 0.47 % |
| 50 % | 4.01 | 1.97 % |
| 70 % (absurd) | 5.36 | 15.75 % |

**The achievement remains exceptional** (≈1 in 650 wins for a 30 %-OIM player) while being structurally attainable (runs can and do exceed 7 answers; the counter exists). Under the *current* system P(≥ 7) ≈ 0.00 % at every profile because expeditions end after ~7–10 answers — the pacing fix is a prerequisite for the achievement to exist at all.

### 6.6 Score and shield economy (20 000 runs/cell, real recharge rules)

| Profile | C0 mean score | **C7 mean score** | C0 completion | **C7 completion** | C7 mean shields left |
| --- | --- | --- | --- | --- | --- |
| allcommon | 6 912 | 6 907 | 97.6 % | 98.0 % | 2.81 |
| casual | 7 785 | 8 423 | 89.0 % | 87.4 % | 2.62 |
| balanced | 7 890 | 10 719 | 89.6 % | 85.7 % | 2.63 |
| skilled | 8 892 | 11 307 | 93.7 % | 91.3 % | 2.66 |
| deepcut | 8 650 | 11 689 | 95.0 % | 93.0 % | 2.69 |
| extraord | 8 323 | 11 827 | 99.6 % | 99.6 % | 2.91 |
| sevenoim | 8 469 | 10 768 | 99.2 % | 99.0 % | 2.87 |

Observations: (a) score ordering by player skill is preserved and sharpened under C7 (6.9k → 11.8k across profiles); (b) scores rise ~10–40 % because runs contain more answers — records are pre-release so no migration concern; (c) completion drops 1.6–4 pp because longer runs accumulate more wrong answers — **85.7–99.6 % is acceptable but is flagged for playtest tuning (decision #3)**; (d) the three reward axes stay independent: **distance** (waypoint reached), **score** (points × streak + victory bonus), **achievement** (OIM count).

---

## 7. Complete gameplay specification

Status key: **[IV]** implemented & verified · **[IA]** implemented, adjustment recommended · **[PF]** proposed future feature · **[UD]** unresolved design decision.

### 7.1 Answer classification — [IV]
Matched entity is ranked inside its prompt's pool (entities sorted by Wikidata sitelinks descending at load, `prompts/index.js#normalizePrompt`); `rank → surveyPctForRank → tierForPct`. Pool-relative, no global rarity table. Keep unchanged.

### 7.2 Fuzzy matching — [IV]
`normalizeText` (lowercase, NFD diacritic fold, `&`→and, `+`→plus, `#`→sharp, strip punctuation and articles `the/a/an`, whitespace collapse) → exact match short-circuit → Damerau–Levenshtein via `tolerantDistance` (plural `-s` free) with `typoBudget` = 0 (<4 chars, so single-character answers are exact-only) / 1 (4–7) / 2 (≥8), plus length-delta pre-filter. Keep unchanged in the web build; **for Godot, pre-compute normalised labels/aliases in the export step** (GDScript lacks `String.normalize` NFD).

### 7.3 Rarity probabilities — [IV]
Rank ratio → survey %: `0–22 % → 90…45`, `22–48 % → 44…20`, `48–72 % → 19…8`, `72–90 % → 7…2`, `90–100 % → 1.8…0.3` (rounded to integers ≥ 10 %, 1 decimal below). % → tier: `≥45 → Common`, `≥20 → Uncommon`, `≥8 → Rare`, `≥2 → Deep Cut`, `<2 → One-in-a-Million`. Keep unchanged.

### 7.4 Scoring — [IV]
`earned = round(basePts[tier] × streakMultiplier(streak))`; basePts **200 / 420 / 680 / 880 / 1000**; victory bonus **500 + shields × 250**; wrong/timeout/duplicate = 0 pts. Unaffected by the navigation change; no adjustment recommended.

### 7.5 Streak multipliers — [IV]
×1.25 at streak ≥ 2, ×1.5 at ≥ 4, ×2.0 at ≥ 6 (cap ×2); streak resets to 0 on wrong/timeout/duplicate. Keep.

### 7.6 Shields — [IV] (difficulty tuning = [UD])
`MAX_SHIELDS = 3`; −1 per wrong/timeout/duplicate; **+1 when below max and (tier == 5 or streak % 4 == 0)**; shields 0 → run ends (`endVoyage('shields')`). Modeled completion 85.7–99.6 % (§6.6). Keep mechanics; validate the count with playtest data.

### 7.7 Timer — [IV]
`ROUND_SECONDS = 20`, decremented only when `settings.timed`; expiry submits a null answer (shield −1). Untimed mode already exists (feeds Zen Mode). Keep.

### 7.8 Navigation and jump calculation — **[IA] — the one required change**
Normative formula (turn-1 and all terms unchanged except `fraction`):

```
TURN_ONE = {1: 5.58, 2: 8.89, 3: 9.65, 4: 13.60, 5: 16.79}      // jumpIndex == 0, scripted
fraction = {1: 0.10, 2: 0.14, 3: 0.18, 4: 0.24, 5: 0.30}         // ← ONLY change (tiers.js)
R        = max(0, 23.64 − currentLogKm)
raw      = currentLogKm + max(0.12, R × fraction[tier])           // MIN_STEP 0.12
floor    = logKm(next waypoint after current) + 0.001             // tier-independent, KEPT
next     = min(23.64, max(raw, floor))
```
Properties (all verified by simulation): monotone in tier at every position; ≥ 1 waypoint of progress per correct answer; minimum expedition 7 (OIM) / 9 (DC) / 17 (Common); every tier reaches the horizon < 80 steps; all 41 existing tests pass unchanged (simulated bounds: uniform avg 10.46 ∈ (6,45), min 7 ≥ 5, max 16 < 80, 0 failures).

### 7.9 Waypoint resolution — [IV] (keep ±0.15) + [IA] presentation
Snap to nearest node within ±0.15 logKm, else report the last node passed. **Keep** — verified monotone; alternative resolvers neither remove ties nor preserve the progress guarantee (§4.3). Pair with the Δ-distance presentation of §9 so tier-blind cells still differentiate.

### 7.10 Flight logging — [IA]
Current entry: `{kind, waypoint, answer, tierName, pct, pts}`. Extend per §9 (prev/new cumulative distance, jump Δ, prev/new waypoint, tier level, streak multiplier). Rationale: it is the player-visible cure for the irreducible tail ties.

### 7.11 Victory and failure — [IV]
Victory: resolved node id == `edge` → reveal "Particle horizon reached" → `endVoyage('victory')` → bonus + records + end screen. Failure: shields 0. Voluntary end: `#btn-end` (`command`). Final hop from TON 618 completes for every tier (§4.4). Keep.

### 7.12 Seven One-in-a-Million achievement — [PF] (counter [IV])
`run.mythicCount` already increments on every tier-5 answer (`flow.js:228`) and `state.createRun()` initialises it. Add award, persistence and presentation per §8.

### 7.13 Daily Expedition — [PF]
Seeded daily run: date-seeded PRNG → prompt deck order (`shuffled(list, rng)` **already accepts an injected RNG** — only the seed plumbing is new), fixed settings (timed, ALL genre), local "today's best" record (`user://daily.cfg`), no server. Shares the same navigation rules (C7).

### 7.14 Personal Exploration — [IV as the default "Voyage"; naming/spec [PF]]
The current free-play expedition (genre picker, records, optional Wikidata source) *is* Personal Exploration. Formalise the name in UI copy; no mechanics change.

### 7.15 Zen Mode — [PF]
Untimed, **no fail state** (shields become a passive stat or are removed), no score pressure (score hidden or shown as distance only), calm audio mix, no timer ring. Builds on the existing `settings.timed = false` path; requires a `failState = off` branch in `flow.js` (web) / `Flow` (Godot).

### 7.16 Adjacent systems (all [IV])
Genre picker, hints (`useHint`), atlas modal (27 nodes/8 zones/detail view), sensor dossier, records (`voyager_records_v2`: bestLogKm, bestScore, bestStreak, runs), offline/Wikidata source toggle, `?debug` strip, `mergeLocalEntities()` curated-coverage guard, bundled imagery with credits.

---

## 8. Seven One-in-a-Million achievement design

**Principle:** a distinct milestone on its own axis — never a gate on victory.

- **Trigger:** `run.mythicCount >= 7` at any point in a single expedition. Award immediately when the seventh OIM answer is *accepted* (not only on victory), so a later shield-out still preserves the discovery; also mirror into records whether or not the run is won. *(Award timing on failed runs is decision #2; recommendation: award on log, show "expedition lost, discovery kept".)*
- **Feasibility (proven):** minimum expedition = 7 questions; a perfect all-transwarp expedition is exactly 7 questions / 7 OIM; longer runs make 7 OIM reachable with mixed answers. Probability ≈ 0.15 % of wins for a 30 %-OIM player, 0.00 % for ordinary play (§6.5) → genuinely legendary, structurally attainable, never required.
- **Rewards (stacking, all cosmetic/record — zero effect on distance math):**
  1. **Title:** `TRANSWARP CARTOGRAPHER` shown on the end screen and start-screen records line.
  2. **Ship designation:** hull registry suffix (e.g. `NCC-74656-VII`) appended to the ship name in the cockpit header and flight log.
  3. **Visual effect:** permanent amber transwarp glow on the console chrome + a one-shot warp-conduit burst animation at the moment of award (reuse `engine.warpBurst(5)` + a gold flash overlay).
  4. **Expedition record:** new persisted fields `bestMythic` (max OIM in one run) and `careerMythic` (lifetime total) in `voyager_records_v2` / Godot `user://records.cfg`, shown as "OIM: n / best n".
- **Presentation in the log:** OIM rows in the flight log get the amber `transwarp-glow` treatment already defined in `tiers.js`.
- **Explicit non-goal:** no requirement, bonus gate, or difficulty coupling to victory; all-Common expeditions must remain fully winnable (they are: 17–19 answers, 98 % completion).

---

## 9. Flight-log and presentation improvements (answers §5 of the brief)

**Adopt all of the following (proposed — not yet implemented):**

1. **Per-answer flight-log record** (replace the current `{kind, waypoint, answer, tierName, pct, pts}` arrival entry with):

   ```json
   { "index": 3, "kind": "arrival",
     "answer": "Japan", "tier": 1, "tierName": "COMMON", "pct": 86,
     "streak": 4, "mult": 1.5, "pts": 300,
     "fromLogKm": 21.0507, "deltaLogKm": 0.4303, "toLogKm": 21.4810,
     "fromWaypoint": "virgo", "toWaypoint": "coma",
     "deltaLabel": "+12.4 million ly · 0.43 log-units",
     "crossed": [] }
   ```
   The departure row keeps `kind: "departure"`. `deltaLabel` helper: `Δkm = 10^to − 10^from`, convert to ly (`÷ 9.461e12`), fall back to km/AU inside the solar system. **This is the player-visible proof of rarity→distance even at the four tier-blind nodes** where arrival nodes are identical.

2. **Reveal additions:** show `Jump: <deltaLabel>` under the arrival line, plus "closed *n* % of the remaining distance to the horizon" (`Δ / (23.64 − fromLogKm)`), which is exactly the tier fraction at natural jumps and honestly larger at floor jumps.

3. **Altitude track driven by raw `run.currentLogKm`, not the resolved node.** Today `space.js:80` sets `targetClimb = progressFraction(wp.logKm)` (node-quantised, eased `dt × 2.6` at `space.js:306`). Passing the raw scalar (extend `setDestination(wp, urls, progress)` or set `engine.targetClimb` from `flow.js`) makes the track continuous, shows partial progress between waypoints, and visually differentiates two answers that land on the same node (e.g. Virgo floor 21.481 vs OIM 21.582). Recommended for both web and Godot.

4. **Atlas flyby marking:** nodes the ship passes without landing show a dimmed "crossed" state instead of unvisited (§6.4 recommendation).

5. **Keep** the existing log row layout (rank #, name, distance, typed answer, tier, pct, points) — only *add* fields.

---

## 10. Preserve list — verified vs changed

| Item | Status | Evidence / action |
| --- | --- | --- |
| 27 astronomical waypoints + full telemetry | **Preserve — verified** | ladder read; imagery tests; atlas verified in browser |
| Logarithmic distance scale (2.61 → 23.64) | **Preserve — verified** | `progressFraction` tests, milestone tests |
| Five rarity tiers | **Preserve — verified** | `tierForPct` boundary tests |
| Scripted first-turn ladder | **Preserve — verified** | tests assert exact logKm and resolved ids for all 5 tiers |
| Offline question banks (17 / 811 entities) | **Preserve — verified** | counted live this session; prompt-shape tests |
| Local curated answer coverage (`mergeLocalEntities`) | **Preserve — verified** | wikidata tests; live views never reject curated answers |
| ±0.15 waypoint snapping | **Preserve — verified** | monotone sweep; alternatives analysed and rejected (§4.3) |
| Tier-independent floor (≥ 1 waypoint) | **Preserve — verified** | progress-guarantee test; it is also the monotonicity anchor |
| Particle Horizon victory condition | **Preserve — verified** | victory-flag test + browser victory path |
| Fuzzy matching, scoring, streaks, shields, timer, records, atlas, dossier, audio kit | **Preserve — verified** | 41 tests + browser pass |
| **Tier jump fractions** | **CHANGE (5 values)** | `src/data/tiers.js`: `0.10/0.17/0.26/0.40/0.58 → 0.10/0.14/0.18/0.24/0.30` (§5, §7.8) |
| Flight log fields + reveal Δ + raw altitude track | **CHANGE (presentation)** | §9 — additive, no gameplay effect |
| K-scaled floor, global per-answer cap | **Do not adopt** | simulated and rejected (§4.2, §5) |

**Proposed regression tests to add alongside the change** (ranges, not exact values, to avoid brittleness):

```js
// all-OIM expedition takes 7..12 answers; all-Deep-Cut 8..14; all-Common 15..25
// minimum expedition across100k uniform runs is >= 7   ← guards against re-opening trivialisation
// TIERS[t].fraction strictly increasing with t
// destination node index non-decreasing across tiers at every node and mid-gap probe
// (existing 41 tests must stay green — they already cover turn-1, floor, monotone, termination)
```

---

## 11. Unresolved decisions

1. **Definition of "normal" pacing** — recommend "mostly-Common/all-Common = 16.8–17.8 prompts" (§6.2). If the balanced (20 % top-tier) profile must also exceed 15, options are: deeper fraction compression (C9–C14, rejected for allTie 10–13), or **adding waypoints** (content change; conflicts with preserving the 27-node ladder). *Needs a designer ruling.*
2. **7-OIM award semantics** — award on seventh log even if the expedition later fails (recommended) vs victory-only; exact title/ship-registry wording; whether `careerMythic` counts failed runs. *Cosmetic scope decision.*
3. **Shield difficulty** — modeled completion 85.7–99.6 % hinges on assumed accuracies (0.85–0.95) that no playtest has validated. If ordinary players fail too often: 4th shield, recharge on tier ≥ 3, or shield loss only on timeout. *Needs playtest data.*
4. **Flyby marking** for passed-but-not-landed waypoints (atlas + log) — recommended yes; changes the meaning of "visited". *Small design ruling.*
5. **Acceptance of the tier-blind tail** (Virgo/Coma/TON 618 arrive identically for all tiers) — recommended: accept, with Δ-distance presentation (§9). The alternative (K-floor) is rejected with evidence. *Formal sign-off.*
6. **Daily Expedition scope** — seed-only local daily record (recommended) vs any sharing/leaderboard; timezone handling. *Scope ruling.*
7. **Zen Mode fail-state rules** — shields off vs cosmetic; whether records count. *Scope ruling.*
8. **Live Wikidata pools in Godot** — web version keeps them opt-in; Godot v1 could defer (`HTTPRequest` makes CORS moot, but offline-first is the shipped default). *Recommend defer to post-parity.*
9. **`voyager-asset-pipeline/` (untracked, 169 MB)** — commit / ignore / relocate; whether its `assets-manifest.json` parallax hints are wanted in Godot. *Still open from the previous handover.*
10. **Score inflation under C7** — records are pre-release and per-store (web localStorage vs Godot ConfigFile); no migration needed, but web and Godot leaderboards (if ever added) would not be comparable across the fraction change. *Note only.*

---

## 12. Godot 4 migration architecture

**Guiding decisions:** layered scene (never a flattened cockpit image); domain logic as *pure* GDScript (no node dependencies) so GUT can test it headlessly; data as generated JSON from the web repo (single source of truth until parity, then invert); web prototype stays untouched and playable as the reference implementation.

### 12.1 Project layout

```
voyager-godot/
├─ project.godot                 # 1920×1080, stretch mode canvas_items, Windows export preset
├─ export_presets.cfg
├─ assets/
│  ├─ images/waypoints/*.jpg     # 27 NASA photos copied from web public/
│  ├─ fonts/                     # Inter + JetBrains Mono (OFL)
│  ├─ audio/sfx/*.wav, music/*.ogg
│  ├─ sprites/                   # ship, LCARS rails, icons (SVG→Texture2D)
│  └─ themes/voyager_theme.tres  # single Theme: colors, styleboxes, font sizes (LCARS tokens from bridge.css)
├─ data/                         # GENERATED by tools/export_data.mjs — committed
│  ├─ waypoints.json  tiers.json  imagery.json
│  └─ prompts/*.json             # 17 banks, each entity carries pre-computed "norm"/"normAliases"
├─ src/
│  ├─ autoload/game.gd           # settings, records, achievements (ConfigFile, user://)
│  ├─ autoload/flow.gd           # run state machine: TYPING → REVEAL → IDLE; mirrors flow.js
│  ├─ autoload/sfx.gd            # AudioStreamPlayer pool, unlock-on-first-input
│  ├─ domain/                    # PURE logic, no Node base required
│  │  ├─ navigation.gd           # next_log_km / resolve_waypoint / advance_voyage (C7 fractions)
│  │  ├─ rarity.gd  fuzzy.gd  state.gd (RunState Resource)
│  ├─ data/data.gd               # JSON → typed Resources (Waypoint, Tier, Prompt) at boot
│  ├─ cockpit/cockpit.tscn       # the layered cockpit (below)
│  ├─ ui/ start.tscn  end.tscn  atlas.tscn  console.tscn  dossier.tscn  hud.gd  screens.gd
│  └─ space/ parallax.tscn  starfield.gd  warp_fx.gd  altitude_track.gd  destination_orb.gd
├─ tests/                        # GUT: test_navigation.gd test_fuzzy.gd test_rarity.gd
│                                 #       test_prompts.gd test_state.gd test_simulation.gd
└─ tools/ export_data.mjs        # imports ../voyager/src/data/*.js → data/*.json
```

### 12.2 Scene hierarchy — first-person cockpit (layered)

```
Main (Node)
├─ Screens (CanvasLayer)
│  ├─ StartScreen (Control)          # title, records line, genre/mode pickers, Start button
│  ├─ GameScreen (Control, full-rect)
│  │  └─ Cockpit (Control)
│  │     ├─ WindowLayer (Node2D)     # PARALLAX, never a flat image:
│  │     │   ├─ ParallaxBackground → StarField (Line2D/Sprite tiling + shader twinkle)
│  │     │   ├─ NebulaSprites (parallax layers, destination-zone tint)
│  │     │   ├─ DestinationOrb (Sprite2D + glow shader, drifts toward centre on approach)
│  │     │   ├─ Ship (Polygon2D/Sprite: bow struts framing the window, subtle bank/roll)
│  │     │   └─ WarpFX (GPUParticles2D streaks; burst keyed by tier 1..5)
│  │     ├─ Frame (Control)          # white console bezel: NinePatchRect side rails, window mask
│  │     ├─ HoloTop (Control)        # small holographic readouts: distance, zone, timer ring,
│  │     │                           #   shields, streak, score (Label3D-style glow optional)
│  │     ├─ Console (PanelContainer) # physical central console: prompt, answer LineEdit,
│  │     │                           #   spectrum bar, feedback line, hint, source/mode buttons
│  │     ├─ Reveal (PanelContainer)  # tier badge, warp label, +pts, jump Δ, dossier, Next button
│  │     ├─ AltitudeTrack (Control)  # log-scale track + milestone ticks, RAW progress driven
│  │     └─ DebugStrip (Control, debug builds only)
│  ├─ EndScreen (Control)            # score, records deltas, flight log scroll list
│  └─ AtlasModal (Control)           # 27 nodes + zones + detail panel (mouse/keyboard navigable)
├─ ScreenFade (CanvasLayer, shader)  # transitions between screens
└─ (autoloads: Game, Flow, Sfx)
```

Focus/input: the answer `LineEdit` grabs focus each prompt; `ui_accept` submits; `Esc` opens atlas/pause; timer ring is a TextureProgressBar.

### 12.3 Data, matching and navigation

- `tools/export_data.mjs` converts the **existing JS modules** to JSON, including running `normalizeText` at export time so every entity ships `norm` + `normAliases` (solves GDScript's missing NFD). `waypoints.json`, `tiers.json` (with the **C7 fractions**), `prompts/*.json` (17), `imagery.json`.
- `domain/fuzzy.gd`: exact match on `norm` → Damerau–Levenshtein with `typo_budget` (0/1/2) — a direct port; the algorithm is ASCII-safe once pre-normalised.
- `domain/navigation.gd`: direct port of `next_log_km` / `resolve_waypoint` / `advance_voyage` with `TURN_ONE` and `MIN_STEP = 0.12`, `SNAP = 0.15`, `EDGE = 23.64`. Pure static functions; the 10 000-run simulation runs in milliseconds under GUT.
- `RunState` Resource replaces the `run` object; `Game` autoload replaces `state.js` persistence (`ConfigFile` at `user://records.cfg`, `user://settings.cfg`).

### 12.4 UI and effects mapping (web → Godot)

| Web | Godot |
| --- | --- |
| Tailwind classes + `bridge.css` LCARS | one `Theme` resource (styleboxes/colors/font sizes), containers for layout |
| `engine/space.js` canvas 2D (stars, `drawShip`, streaks, altitude) | `StarField` shader/tiles, ship as `Polygon2D`/`Sprite2D`, `WarpFX` GPUParticles2D, `AltitudeTrack` Control `_draw` |
| `engine/celestial.js` image cache + procedural fallback | `ImageTexture` + `GradientTexture2D` fallback |
| `engine/audio.js` oscillators/noise | authored `.wav` SFX (M2 sound design) or `AudioStreamGenerator` for procedural blips |
| `main.js` RAF loop | `_process(delta)`; `flow.tick(dt)` already takes seconds and clamps to 0.1 |
| `wikidata.js` `fetch()` (opt-in) | `HTTPRequest`; keep `enabled = false` default and the local-bank union |
| `localStorage` | `ConfigFile` in `user://` |
| `?debug` strip | debug-build-only `DebugStrip` scene |
| a11y (landmarks, `aria-*`, reduced motion) | Godot accessibility settings + one `reduced_motion` flag gating particles/tweens |

### 12.5 Testing strategy

1. **Port the 41 tests first** (they define behaviour): fuzzy, rarity, navigation, prompts, imagery-integrity, plus the 10 000-run simulation with bounds updated to the C7 regime (assert `7 ≤ min ≤ 30`, `0 failures`).
2. **Add the new regression guards** from §10 (minimum expedition ≥ 7 — the anti-trivialisation invariant; strictly increasing fractions; tier monotonicity sweep).
3. **Data integrity test**: 27 waypoints, 811 entities across 17 prompts, every `imagery.json` path exists, every entity has `norm`.
4. **Golden flight-log test**: replay the six-answer log of §3.3 and assert every arrival node and point value (locks the economy).
5. Keep the web repo's `npm test` green as the reference oracle until Godot parity is declared.

### 12.6 Asset pipeline

- **Data:** `tools/export_data.mjs` (node, zero deps) — run whenever web data changes; generated JSON committed so Godot builds need no node step.
- **Imagery:** copy the 27 committed JPEGs; keep `scripts/fetch-imagery.mjs` as the harvester of record (NASA Image API, public domain, credited in `CREDITS.md`).
- **Audio (M2):** authored SFX into `assets/audio/sfx/` (warp tiers 1–5, chirp, alert, shield hit, victory, defeat).
- **Fonts:** Inter + JetBrains Mono TTFs (OFL) into `assets/fonts/`.
- **Do not** import `voyager-asset-pipeline/` (169 MB, untracked, disposition undecided — decision #9); its `assets-manifest.json` parallax hints are optional future input.

---

## 13. Migration roadmap (staged, with dependencies)

| # | Stage | Depends on | Exit criteria |
| --- | --- | --- | --- |
| 1 | **Foundation & folder structure** — `project.godot`, folders of §12.1, theme skeleton, GUT installed, Windows export preset, `tools/export_data.mjs` producing `data/` | — | Project opens clean; export template builds an empty window; `data/*.json` generated |
| 2 | **Static cockpit at desktop resolution** — layered `cockpit.tscn` (WindowLayer/Frame/HoloTop/Console placeholders), white interior, panoramic window mask, 1920×1080 + stretch | 1 | Screenshot matches the layout spec; all layers are separate nodes |
| 3 | **Main menu & screen transitions** — StartScreen, GameScreen, EndScreen switching + `ScreenFade` | 2 | Full click-through without gameplay |
| 4 | **Space window & environmental animation** — StarField, nebulae parallax, DestinationOrb, ship bow, warp burst particles | 2 | Idle scene animates at 60 fps; reduced-motion flag respected |
| 5 | **Central console & gameplay HUD** — prompt, answer input, spectrum, timer ring, shields, streak, score, altitude track (raw-driven), feedback states | 2, 3 | Can type answers against placeholder data; reveal panel renders |
| 6 | **Data import & answer matching** — JSON → Resources, `fuzzy.gd`, export-time normalisation, prompt deck + genre picker | 1 | GUT fuzzy/prompts suites green; typed answers classify correctly |
| 7 | **Rarity, scoring & navigation** — `rarity.gd`, `navigation.gd` (**C7 fractions**), `flow.gd` state machine, shields/streak/timer/victory wiring, 10 k simulation test | 5, 6 | Full loop playable end-to-end; minimum-expedition ≥ 7 guard green; golden §3.3 replay green |
| 8 | **Flight log, records & achievements** — extended log fields (§9), end-screen log, records via `ConfigFile`, 7-OIM award (§8) | 7 | Records persist; log shows Δ per answer; award fires at `mythicCount == 7` |
| 9 | **Audio & visual effects** — SFX set, warp tier sounds, dossier imagery, atlas modal (27 nodes) | 5 | Atlas + dossier + audio complete; NASA images loading |
| 10 | **Modes** — Daily Expedition (seeded deck), Personal Exploration (naming), Zen Mode (no-fail untimed) | 7, 8 | All three selectable and persisted separately |
| 11 | **Testing, optimisation, Windows packaging** — full GUT suite, perf pass (texture memory, draw calls), input polish, installer export | 4–10 | All tests green; 60 fps on target hardware; packaged build ships |
| 12 | **Parity & reference pass** — side-by-side against the web build (kept untouched at `E:\Krillion\voyager`), tuning decisions #1–#3 resolved from playtest data | 11 | Behavioural parity document signed off; tuning decisions recorded |

Parallelism: stages 4 and 5 can proceed in parallel after 2; stage 6 can start after 1 (data tooling) independent of UI.

---

## 14. Risks and assumptions

**Assumptions**

- Profile distributions and accuracies of §6.1 are *scenarios, not measurements*; absolute prompt counts will shift with real player data, but the **relative ordering, minimum-ex expedition bounds and completion structure are properties of the formula** and were verified deterministically.
- Simulation counted duplicate answers inside the accuracy term; timer expiry, duplicates and typos otherwise behave identically to `flow.js`.
- Turn-1 is the first *correct* answer (matches `run.jumps` semantics); failed prompts still count toward question totals.
- NASA imagery is public domain (credited in `CREDITS.md`); fonts are OFL.

**Risks**

| Risk | Mitigation |
| --- | --- |
| GDScript cannot NFD-normalise like JS | Pre-compute `norm`/`normAliases` in `export_data.mjs` (§12.3); fuzzy tests port 1:1 |
| Playtest shows ordinary players fail too often (completion 85.7–99.6 % in model) | Decision #3; tuning knobs are isolated in `state.js`/`flow.js` constants |
| Someone "fixes" the tail ties later with a K-floor and re-opens trivialisation | Ship the minimum-expedition ≥ 7 regression test (§10); this audit's C1/C15/C16 evidence documents why |
| Fraction change shifts score records between web and Godot | Records are per-store and pre-release; no migration (decision #10) |
| Untracked 169 MB `voyager-asset-pipeline/` accidentally committed | Decision #9 before any new commit |
| Scope creep (full audio design, share cards, live enrichment) | Explicitly deferred to M2/M3 as before; roadmap stages 1–12 are the contract |
| Daily Expedition RNG leaks non-determinism | Seed everything from one date integer; property test: same seed → same deck |
| Tail-console UTF-8 mojibake in PowerShell | Display-only; files are correct UTF-8 (noted in prior handover) |

---

*End of audit. The recommended implementation of §7.8 is five values in `src/data/tiers.js`; it was deliberately not applied in this read-only pass. Everything else in this document is either verified behaviour of the current build or explicitly labelled as proposed/unresolved.*
