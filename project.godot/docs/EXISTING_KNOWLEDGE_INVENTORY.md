# Existing Knowledge Inventory

> Read-only inventory of every question, answer, alias, and rarity record currently stored in the VOYAGER/Krillion repository. No source data was merged, normalized, deduplicated, corrected, or deleted. Original spelling and capitalization are preserved in every inventory table.

## Inspection Metadata

| Field | Value |
|---|---|
| Inspection date | 2026-12-01 |
| Repository | E:\Krillion |
| Branch | main |
| Git commit | `01c32913034f77a28d1d67a4c68f3d4fb74ada1b` (`01c3291`) |
| Commit subject | docs: close R6.10.7 knowledge schema integrity gaps |
| Remote tracking | `main...origin/main` (in sync at inspection) |
| Active database | `project.godot/research/database/research.sqlite` |
| Database size | 585,728 bytes |
| Database SHA-256 | `86a20013351ceaac18e7a2a85e16fe944ef55e28afed5c1eb2471f7b2a163ed7` |
| Database schema version | 14 (`version_collection_integrity_repair`); `PRAGMA user_version` = 0 |
| Integrity checks | `PRAGMA integrity_check` = `ok`; `PRAGMA foreign_key_check` = no rows |
| Journal mode | `delete` |
| Database access | SQLite URI `mode=ro`; read-only for the entire inspection |

### Sources inspected

| Source | Kind | Questions / prompts | Answer / entity rows | Alias rows | Rarity rows |
|---|---|---|---|---|---|
| `project.godot/research/database/research.sqlite` | SQLite database (active) | 17 | 811 | 187 | 811 |
| `voyager/src/data/prompts/*.js` (7 files) | JavaScript prompt banks | 17 | 812 | 187 | 0 |
| `project.godot/data/prototype_questions.json` | JSON prototype | 16 | 201 | 74 | 0 |
| `project.godot/data/prompts.json` | JSON prompt | 1 | 118 | 122 | 0 |

Also inspected and excluded from knowledge totals:

- `voyager/src/data/tiers.js` — rarity tier definitions and percentile thresholds; used only to cross-check `answer_rarity` tier assignment.
- `project.godot/research/config/categories.json` — collector/Wikidata category taxonomy; not question records.
- `project.godot/research/snapshots/run_1_Src.json` and `run_2_pipeline.json` — pipeline fixtures/snapshots; not production knowledge.
- `voyager/voyager-asset-pipeline/output/candidates-pool.json` and `assets-manifest.json` — imagery asset candidates; not answers.
- GDScript tests under `project.godot/tests/` contain inline entity fixtures; these are test data, not shipped knowledge.

### Methodology and normalization

The database was opened with `sqlite3.connect("file:...?mode=ro", uri=True)` and every query was a `SELECT` or `PRAGMA`. Schema was read independently from `sqlite_master` and `PRAGMA table_info`; counts were recomputed from the live file rather than copied from earlier reports.

Three comparison levels are used throughout. They are analysis keys only; no stored value is rewritten.

| Level | Name | Definition | Used for |
|---|---|---|---|
| N0 | Exact | The bytes of the stored string, unchanged. | `COUNT(DISTINCT canonical_text)`; exact duplicate claims. |
| N1 | Casefold + whitespace | `" ".join(text.strip().split()).casefold()` — the same normalization used by `research/scripts/questions.py` for `answers.normalized_text`. | Headline duplicate and overlap counts; question matching. |
| N2 | Punctuation/accent-insensitive | N1, then NFKD accent removal, every non-`[a-z0-9]` character replaced by a space, and whitespace collapsed. | Candidate cross-source matching only; manually reviewed because it over-merges `C`, `C++`, and `C#`. |

Duplicate terms used in this report:

- **Duplicate group** — one N1 key shared by two or more rows.
- **Surplus rows** — `rows − distinct N1 keys`; the number of rows that would disappear if that key were made unique.
- **Within-pool duplicate** — duplicate inside one question's answer set (the only place the DB enforces uniqueness).
- **Cross-pool duplicate** — the same answer label in two different question pools; expected for country answers and not an error by itself.
- **Alias duplicate** — the same N1 alias text attached to two different answers.
- **Alias collision** — an alias text that equals a different answer's canonical/normalized label.
- **Question duplicate** — the same N1 prompt text; **semantic question duplicate** — different wording for the same answer domain (listed explicitly, never inferred silently).

Reproduction queries:

```sql
SELECT COUNT(*) FROM questions;
SELECT COUNT(*) FROM answer_set_versions;
SELECT COUNT(*) FROM answers;
SELECT COUNT(*) FROM answer_aliases;
SELECT COUNT(*) FROM answer_rarity;
SELECT canonical_text, COUNT(*) c FROM answers GROUP BY normalized_text HAVING c > 1;
SELECT normalized_alias, COUNT(*) c FROM answer_aliases GROUP BY normalized_alias HAVING c > 1;
SELECT MAX(version), name FROM schema_migrations;
```

File hash: `Get-FileHash project.godot/research/database/research.sqlite -Algorithm SHA256` produced `86A20013351CEAAC18E7A2A85E16FE944EF55E28AFED5C1EB2471F7B2A163ED7`.

## A. Executive Inventory

### A.1 Current totals by source

| Source | Questions | Answer/entity rows | Distinct answers (N1) | Alias rows | Distinct aliases (N1) | Rarity rows |
|---|---|---|---|---|---|---|
| Active SQLite DB | 17 | 811 | 776 | 187 | 186 | 811 |
| VOYAGER JS banks | 17 | 812 | 776 | 187 | 186 | 0 |
| `prototype_questions.json` | 16 | 201 | 201 | 74 | 74 | 0 |
| `prompts.json` | 1 | 118 | 118 | 122 | 122 | 0 |
| Row totals (no cross-source dedupe) | 51 | 1,942 | — | 570 | — | 811 |
| Union across all sources | 28 semantic (33 exact strings) | — | 882 | — | 314 | 811 |

The 882 figure is the N1 union. Merging the single apostrophe-style pair (`Howl's Moving Castle` / `Howl’s Moving Castle`) gives 881 human-reviewed distinct answer labels. The punctuation-insensitive N2 union is 879 because it additionally collapses `C`, `C++`, and `C#` into one key; that collapse is an artifact, not three duplicate answers.

### A.2 Rarity distribution (DB only)

| Tier | Rows | Share | Observed pct range | Threshold in `tiers.js` |
|---|---|---|---|---|
| 1 COMMON | 182 | 22.4% | 45.0–90.0 | pct >= 45 |
| 2 UNCOMMON | 208 | 25.6% | 20.0–44.0 | 20 <= pct < 45 |
| 3 RARE | 191 | 23.6% | 8.0–19.0 | 8 <= pct < 20 |
| 4 DEEP CUT | 141 | 17.4% | 2.1–6.9 | 2 <= pct < 8 |
| 5 ONE-IN-A-MILLION | 89 | 11.0% | 0.3–1.8 | pct < 2 |

All 811 rarity rows use `scoring_method = 'pool_relative_sitelinks'`, `scoring_version = '1'`, and `total` equal to the size of that question's answer pool. No rarity rows exist for the JS, prototype, or `prompts.json` sources.

### A.3 Database questions at a glance

| ID | Prompt | Genre (description) | Answers | Aliases | Tiers 1/2/3/4/5 | Question status | Version | Version status |
|---|---|---|---|---|---|---|---|---|
| 1 | Name any chemical element. | Genre: Science & Nature | 118 | 46 | 26/31/28/21/12 | draft | 1 | draft |
| 2 | Name any moon in the Solar System (excluding Earth’s Moon). | Genre: Science & Nature | 32 | 0 | 7/8/8/5/4 | draft | 1 | draft |
| 3 | Name any Nobel laureate in Physics. | Genre: Science & Nature | 52 | 36 | 12/13/12/9/6 | draft | 1 | draft |
| 4 | Name any confirmed exoplanet. | Genre: Science & Nature | 18 | 6 | 4/5/4/3/2 | draft | 1 | draft |
| 5 | Name any country in the world. | Genre: Geography | 197 | 32 | 44/51/47/35/20 | draft | 1 | draft |
| 6 | Name any US state. | Genre: Geography | 50 | 0 | 11/13/12/9/5 | draft | 1 | draft |
| 7 | Name any current member state of the European Union. | Genre: Geography | 27 | 1 | 6/7/6/5/3 | draft | 1 | draft |
| 8 | Name any film that won the Academy Award for Best Picture. | Genre: Pop Culture & Cinema | 97 | 3 | 22/25/23/17/10 | draft | 1 | draft |
| 9 | Name any feature film produced by Pixar Animation Studios. | Genre: Pop Culture & Cinema | 28 | 1 | 6/7/7/5/3 | draft | 1 | draft |
| 10 | Name any feature film produced by Studio Ghibli. | Genre: Pop Culture & Cinema | 23 | 1 | 5/6/5/4/3 | draft | 1 | draft |
| 11 | Name any studio album by The Beatles. | Genre: Music | 13 | 4 | 3/3/3/2/2 | draft | 1 | draft |
| 12 | Name any NASA astronaut who walked on the Moon. | Genre: History & Myth | 12 | 12 | 3/3/2/2/2 | draft | 1 | draft |
| 13 | Name any emperor of the Roman Empire (27 BC – AD 476). | Genre: History & Myth | 57 | 9 | 13/14/14/10/6 | draft | 1 | draft |
| 14 | Name any programming language. | Genre: Gaming & Geek | 45 | 10 | 10/12/10/8/5 | draft | 1 | draft |
| 15 | Name any Star Trek television series. | Genre: Gaming & Geek | 11 | 24 | 3/2/3/1/2 | draft | 1 | draft |
| 16 | Name any country that has won the FIFA Men’s World Cup. | Genre: Food & Sports | 8 | 1 | 2/2/2/1/1 | draft | 1 | draft |
| 17 | Name any city that has hosted the Summer Olympic Games. | Genre: Food & Sports | 23 | 1 | 5/6/5/4/3 | draft | 1 | draft |

## B. Complete Question Inventory

### B.1 Active database (17 questions)

| ID | Prompt | Description | Version | Question status | Version status | Next version | Created at |
|---|---|---|---|---|---|---|---|
| 1 | Name any chemical element. | Genre: Science & Nature | v1 (id 1) | draft | draft | 2 | 2026-11-29 07:26:24 |
| 2 | Name any moon in the Solar System (excluding Earth’s Moon). | Genre: Science & Nature | v1 (id 2) | draft | draft | 2 | 2026-11-29 07:26:24 |
| 3 | Name any Nobel laureate in Physics. | Genre: Science & Nature | v1 (id 3) | draft | draft | 2 | 2026-11-29 07:26:24 |
| 4 | Name any confirmed exoplanet. | Genre: Science & Nature | v1 (id 4) | draft | draft | 2 | 2026-11-29 07:26:24 |
| 5 | Name any country in the world. | Genre: Geography | v1 (id 5) | draft | draft | 2 | 2026-11-29 07:26:24 |
| 6 | Name any US state. | Genre: Geography | v1 (id 6) | draft | draft | 2 | 2026-11-29 07:26:24 |
| 7 | Name any current member state of the European Union. | Genre: Geography | v1 (id 7) | draft | draft | 2 | 2026-11-29 07:26:24 |
| 8 | Name any film that won the Academy Award for Best Picture. | Genre: Pop Culture & Cinema | v1 (id 8) | draft | draft | 2 | 2026-11-29 07:26:24 |
| 9 | Name any feature film produced by Pixar Animation Studios. | Genre: Pop Culture & Cinema | v1 (id 9) | draft | draft | 2 | 2026-11-29 07:26:24 |
| 10 | Name any feature film produced by Studio Ghibli. | Genre: Pop Culture & Cinema | v1 (id 10) | draft | draft | 2 | 2026-11-29 07:26:24 |
| 11 | Name any studio album by The Beatles. | Genre: Music | v1 (id 11) | draft | draft | 2 | 2026-11-29 07:26:24 |
| 12 | Name any NASA astronaut who walked on the Moon. | Genre: History & Myth | v1 (id 12) | draft | draft | 2 | 2026-11-29 07:26:24 |
| 13 | Name any emperor of the Roman Empire (27 BC – AD 476). | Genre: History & Myth | v1 (id 13) | draft | draft | 2 | 2026-11-29 07:26:24 |
| 14 | Name any programming language. | Genre: Gaming & Geek | v1 (id 14) | draft | draft | 2 | 2026-11-29 07:26:24 |
| 15 | Name any Star Trek television series. | Genre: Gaming & Geek | v1 (id 15) | draft | draft | 2 | 2026-11-29 07:26:25 |
| 16 | Name any country that has won the FIFA Men’s World Cup. | Genre: Food & Sports | v1 (id 16) | draft | draft | 2 | 2026-11-29 07:26:25 |
| 17 | Name any city that has hosted the Summer Olympic Games. | Genre: Food & Sports | v1 (id 17) | draft | draft | 2 | 2026-11-29 07:26:25 |

All 17 questions are `draft`, each has exactly one `draft` version (`version_number = 1`, `change_note = 'Imported from prototype'`), and every `next_version_number` is 2.

### B.2 VOYAGER JavaScript banks (17 prompts)

| Module group | Prompt id | Genre | Prompt | Entities | Aliases |
|---|---|---|---|---|---|
| science | elements | Science & Nature | Name any chemical element. | 118 | 46 |
| science | solar-moons | Science & Nature | Name any moon in the Solar System (excluding Earth’s Moon). | 32 | 0 |
| science | nobel-physics | Science & Nature | Name any Nobel laureate in Physics. | 53 | 36 |
| science | exoplanets | Science & Nature | Name any confirmed exoplanet. | 18 | 6 |
| geography | countries | Geography | Name any country in the world. | 197 | 32 |
| geography | us-states | Geography | Name any US state. | 50 | 0 |
| geography | eu-members | Geography | Name any current member state of the European Union. | 27 | 1 |
| cinema | best-picture | Pop Culture & Cinema | Name any film that won the Academy Award for Best Picture. | 97 | 3 |
| cinema | pixar-films | Pop Culture & Cinema | Name any feature film produced by Pixar Animation Studios. | 28 | 1 |
| cinema | ghibli-films | Pop Culture & Cinema | Name any feature film produced by Studio Ghibli. | 23 | 1 |
| music | beatles-albums | Music | Name any studio album by The Beatles. | 13 | 4 |
| history | moonwalkers | History & Myth | Name any NASA astronaut who walked on the Moon. | 12 | 12 |
| history | roman-emperors | History & Myth | Name any emperor of the Roman Empire (27 BC – AD 476). | 57 | 9 |
| geek | programming-languages | Gaming & Geek | Name any programming language. | 45 | 10 |
| geek | star-trek-series | Gaming & Geek | Name any Star Trek television series. | 11 | 24 |
| sports | world-cup-winners | Food & Sports | Name any country that has won the FIFA Men’s World Cup. | 8 | 1 |
| sports | olympic-host-cities | Food & Sports | Name any city that has hosted the Summer Olympic Games. | 23 | 1 |

The seven source modules are `science.js` (4), `geography.js` (3), `cinema.js` (3), `music.js` (1), `history.js` (2), `geek.js` (2), and `sports.js` (2), combined by `prompts/index.js`. The index de-duplicates entities by `label.toLowerCase()` before ranking.

### B.3 `prototype_questions.json` (16 questions)

| ID | Family | Prompt | Entities | Aliases |
|---|---|---|---|---|
| geo_south_america_01 | Geography | Name a country in South America. | 13 | 0 |
| geo_asia_01 | Geography | Name a country in Asia. | 14 | 4 |
| geo_europe_rivers_01 | Geography | Name a river in Europe. | 14 | 1 |
| ent_ghibli_01 | Entertainment | Name a Studio Ghibli film. | 10 | 5 |
| ent_best_picture_01 | Entertainment | Name a Best Picture Oscar winner. | 14 | 4 |
| sci_elements_01 | Science | Name a chemical element. | 14 | 15 |
| sci_moons_jupiter_01 | Science | Name a moon of Jupiter. | 7 | 0 |
| sci_planets_01 | Science | Name a planet in our Solar System. | 8 | 0 |
| food_pasta_01 | Food | Name a pasta dish. | 13 | 9 |
| food_cheese_01 | Food | Name a type of cheese. | 16 | 3 |
| hist_roman_emperors_01 | History | Name a Roman emperor. | 12 | 3 |
| hist_us_presidents_01 | History | Name a US President. | 16 | 18 |
| sports_olympic_cities_01 | Sports | Name a Summer Olympics host city. | 17 | 3 |
| sports_ball_01 | Sports | Name a sport played with a ball. | 16 | 4 |
| animal_big_cats_01 | Animals | Name a big cat. | 9 | 2 |
| animal_sharks_01 | Animals | Name a type of shark. | 8 | 3 |

### B.4 `prompts.json` (1 question)

| ID | Prompt | Entities | Aliases |
|---|---|---|---|
| elements | Name a chemical element. | 118 | 122 |

This file has no `family` or `tier` field; each entity has `label`, `norm`, `aliases`, and `rank`.

### B.5 Combined question groups (analysis view, not a stored record set)

A group is listed only when prompts are byte-identical, N1-equal, or represent the same answer domain. The representative prompt is the active DB wording where one exists.

| Group | Representative prompt | Records in group | Relationship |
|---|---|---|---|
| 1 | Name any chemical element. | DB Q01; JS `elements`; prompts.json `elements`; prototype `sci_elements_01` | DB = JS + semantic prompts.json/prototype |
| 2 | Name any moon in the Solar System (excluding Earth’s Moon). | DB Q02; JS `solar-moons` | DB = JS |
| 3 | Name any Nobel laureate in Physics. | DB Q03; JS `nobel-physics` | DB = JS |
| 4 | Name any confirmed exoplanet. | DB Q04; JS `exoplanets` | DB = JS |
| 5 | Name any country in the world. | DB Q05; JS `countries` | DB = JS |
| 6 | Name any US state. | DB Q06; JS `us-states` | DB = JS |
| 7 | Name any current member state of the European Union. | DB Q07; JS `eu-members` | DB = JS |
| 8 | Name any film that won the Academy Award for Best Picture. | DB Q08; JS `best-picture`; prototype `ent_best_picture_01` | DB = JS + semantic prototype |
| 9 | Name any feature film produced by Pixar Animation Studios. | DB Q09; JS `pixar-films` | DB = JS |
| 10 | Name any feature film produced by Studio Ghibli. | DB Q10; JS `ghibli-films`; prototype `ent_ghibli_01` | DB = JS + semantic prototype |
| 11 | Name any studio album by The Beatles. | DB Q11; JS `beatles-albums` | DB = JS |
| 12 | Name any NASA astronaut who walked on the Moon. | DB Q12; JS `moonwalkers` | DB = JS |
| 13 | Name any emperor of the Roman Empire (27 BC – AD 476). | DB Q13; JS `roman-emperors`; prototype `hist_roman_emperors_01` | DB = JS + semantic prototype |
| 14 | Name any programming language. | DB Q14; JS `programming-languages` | DB = JS |
| 15 | Name any Star Trek television series. | DB Q15; JS `star-trek-series` | DB = JS |
| 16 | Name any country that has won the FIFA Men’s World Cup. | DB Q16; JS `world-cup-winners` | DB = JS |
| 17 | Name any city that has hosted the Summer Olympic Games. | DB Q17; JS `olympic-host-cities`; prototype `sports_olympic_cities_01` | DB = JS + semantic prototype |
| 18 | Name a country in South America. | prototype `geo_south_america_01` only | Prototype only |
| 19 | Name a country in Asia. | prototype `geo_asia_01` only | Prototype only |
| 20 | Name a river in Europe. | prototype `geo_europe_rivers_01` only | Prototype only |
| 21 | Name a moon of Jupiter. | prototype `sci_moons_jupiter_01` only | Prototype only |
| 22 | Name a planet in our Solar System. | prototype `sci_planets_01` only | Prototype only |
| 23 | Name a pasta dish. | prototype `food_pasta_01` only | Prototype only |
| 24 | Name a type of cheese. | prototype `food_cheese_01` only | Prototype only |
| 25 | Name a US President. | prototype `hist_us_presidents_01` only | Prototype only |
| 26 | Name a sport played with a ball. | prototype `sports_ball_01` only | Prototype only |
| 27 | Name a big cat. | prototype `animal_big_cats_01` only | Prototype only |
| 28 | Name a type of shark. | prototype `animal_sharks_01` only | Prototype only |

Result: 51 question records collapse to 33 distinct prompt strings and 28 semantic groups (17 DB/JS groups, of which 5 also have prototype counterparts, plus 11 prototype-only groups). `prompts.json` contributes no new group.

## C. Complete Answer Inventory

Every answer/entity row from every source is listed below. Rows are kept in source order (DB: `sort_order` within each version; JSON/JS: file order). No row is omitted, merged, or rewritten. Aliases are shown exactly as stored, joined with `, `.

### C.1 Active database — 811 answers

The `sitelinks` column of `answers` is `NULL` for all 811 rows; the value shown below is parsed from the stored `description` text (`sitelinks: N`). Rarity comes from `answer_rarity`.

#### Q01 · Name any chemical element.

Version 1 (v1, `draft`) · 118 answers · 46 aliases · Genre: Science & Nature

| ID | Canonical answer | Normalized | Aliases | Rarity tier | Pct | Rank | Total | Sitelinks |
|---|---|---|---|---|---|---|---|---|
| 1 | Oxygen | oxygen | o | 1 COMMON | 90.0 | 1 | 118 | 215 |
| 2 | Gold | gold | au | 1 COMMON | 88.0 | 2 | 118 | 210 |
| 3 | Hydrogen | hydrogen | h | 1 COMMON | 87.0 | 3 | 118 | 208 |
| 4 | Carbon | carbon | c | 1 COMMON | 85.0 | 4 | 118 | 205 |
| 5 | Iron | iron | fe | 1 COMMON | 83.0 | 5 | 118 | 204 |
| 6 | Silver | silver | ag | 1 COMMON | 81.0 | 6 | 118 | 198 |
| 7 | Helium | helium | he | 1 COMMON | 80.0 | 7 | 118 | 195 |
| 8 | Nitrogen | nitrogen | n | 1 COMMON | 78.0 | 8 | 118 | 192 |
| 9 | Copper | copper | cu | 1 COMMON | 76.0 | 9 | 118 | 190 |
| 10 | Mercury | mercury | hg | 1 COMMON | 74.0 | 10 | 118 | 185 |
| 11 | Uranium | uranium | u | 1 COMMON | 73.0 | 11 | 118 | 182 |
| 12 | Neon | neon | ne | 1 COMMON | 71.0 | 12 | 118 | 175 |
| 13 | Platinum | platinum | pt | 1 COMMON | 69.0 | 13 | 118 | 172 |
| 14 | Silicon | silicon | si | 1 COMMON | 67.0 | 14 | 118 | 170 |
| 15 | Titanium | titanium | ti | 1 COMMON | 66.0 | 15 | 118 | 168 |
| 16 | Sulfur | sulfur | sulphur, s | 1 COMMON | 64.0 | 16 | 118 | 165 |
| 17 | Plutonium | plutonium | pu | 1 COMMON | 62.0 | 17 | 118 | 162 |
| 18 | Aluminium | aluminium | aluminum, al | 1 COMMON | 60.0 | 18 | 118 | 160 |
| 19 | Chlorine | chlorine | cl | 1 COMMON | 59.0 | 19 | 118 | 160 |
| 20 | Sodium | sodium | na | 1 COMMON | 57.0 | 20 | 118 | 158 |
| 21 | Argon | argon | ar | 1 COMMON | 55.0 | 21 | 118 | 158 |
| 22 | Calcium | calcium | ca | 1 COMMON | 53.0 | 22 | 118 | 156 |
| 23 | Potassium | potassium | k | 1 COMMON | 52.0 | 23 | 118 | 155 |
| 24 | Magnesium | magnesium | mg | 1 COMMON | 50.0 | 24 | 118 | 152 |
| 25 | Krypton | krypton | kr | 1 COMMON | 48.0 | 25 | 118 | 152 |
| 26 | Nickel | nickel | ni | 1 COMMON | 46.0 | 26 | 118 | 150 |
| 27 | Xenon | xenon | xe | 2 UNCOMMON | 44.0 | 27 | 118 | 150 |
| 28 | Lead | lead | pb | 2 UNCOMMON | 43.0 | 28 | 118 | 150 |
| 29 | Cobalt | cobalt | — | 2 UNCOMMON | 42.0 | 29 | 118 | 148 |
| 30 | Zinc | zinc | zn | 2 UNCOMMON | 41.0 | 30 | 118 | 148 |
| 31 | Tin | tin | sn | 2 UNCOMMON | 41.0 | 31 | 118 | 148 |
| 32 | Tungsten | tungsten | wolfram, w | 2 UNCOMMON | 40.0 | 32 | 118 | 146 |
| 33 | Lithium | lithium | — | 2 UNCOMMON | 39.0 | 33 | 118 | 145 |
| 34 | Chromium | chromium | cr | 2 UNCOMMON | 38.0 | 34 | 118 | 145 |
| 35 | Iodine | iodine | i | 2 UNCOMMON | 37.0 | 35 | 118 | 145 |
| 36 | Phosphorus | phosphorus | p | 2 UNCOMMON | 37.0 | 36 | 118 | 142 |
| 37 | Fluorine | fluorine | — | 2 UNCOMMON | 36.0 | 37 | 118 | 140 |
| 38 | Manganese | manganese | mn | 2 UNCOMMON | 35.0 | 38 | 118 | 140 |
| 39 | Beryllium | beryllium | — | 2 UNCOMMON | 34.0 | 39 | 118 | 138 |
| 40 | Bromine | bromine | — | 2 UNCOMMON | 34.0 | 40 | 118 | 138 |
| 41 | Bismuth | bismuth | — | 2 UNCOMMON | 33.0 | 41 | 118 | 138 |
| 42 | Boron | boron | — | 2 UNCOMMON | 32.0 | 42 | 118 | 135 |
| 43 | Radium | radium | — | 2 UNCOMMON | 31.0 | 43 | 118 | 132 |
| 44 | Radon | radon | rn | 2 UNCOMMON | 30.0 | 44 | 118 | 130 |
| 45 | Thorium | thorium | — | 2 UNCOMMON | 30.0 | 45 | 118 | 130 |
| 46 | Polonium | polonium | — | 2 UNCOMMON | 29.0 | 46 | 118 | 128 |
| 47 | Americium | americium | — | 2 UNCOMMON | 28.0 | 47 | 118 | 122 |
| 48 | Neptunium | neptunium | — | 2 UNCOMMON | 27.0 | 48 | 118 | 120 |
| 49 | Californium | californium | — | 2 UNCOMMON | 26.0 | 49 | 118 | 118 |
| 50 | Curium | curium | — | 2 UNCOMMON | 26.0 | 50 | 118 | 115 |
| 51 | Einsteinium | einsteinium | — | 2 UNCOMMON | 25.0 | 51 | 118 | 112 |
| 52 | Arsenic | arsenic | — | 2 UNCOMMON | 24.0 | 52 | 118 | 110 |
| 53 | Palladium | palladium | — | 2 UNCOMMON | 23.0 | 53 | 118 | 110 |
| 54 | Fermium | fermium | — | 2 UNCOMMON | 22.0 | 54 | 118 | 108 |
| 55 | Selenium | selenium | — | 2 UNCOMMON | 22.0 | 55 | 118 | 105 |
| 56 | Rhodium | rhodium | — | 2 UNCOMMON | 21.0 | 56 | 118 | 105 |
| 57 | Cadmium | cadmium | — | 2 UNCOMMON | 20.0 | 57 | 118 | 105 |
| 58 | Caesium | caesium | cesium | 3 RARE | 19.0 | 58 | 118 | 105 |
| 59 | Barium | barium | — | 3 RARE | 18.0 | 59 | 118 | 105 |
| 60 | Lanthanum | lanthanum | — | 3 RARE | 18.0 | 60 | 118 | 105 |
| 61 | Cerium | cerium | — | 3 RARE | 17.0 | 61 | 118 | 105 |
| 62 | Francium | francium | — | 3 RARE | 17.0 | 62 | 118 | 105 |
| 63 | Mendelevium | mendelevium | — | 3 RARE | 17.0 | 63 | 118 | 105 |
| 64 | Gallium | gallium | — | 3 RARE | 16.0 | 64 | 118 | 102 |
| 65 | Molybdenum | molybdenum | mo | 3 RARE | 16.0 | 65 | 118 | 102 |
| 66 | Nobelium | nobelium | — | 3 RARE | 16.0 | 66 | 118 | 102 |
| 67 | Vanadium | vanadium | — | 3 RARE | 15.0 | 67 | 118 | 100 |
| 68 | Germanium | germanium | — | 3 RARE | 15.0 | 68 | 118 | 100 |
| 69 | Rubidium | rubidium | — | 3 RARE | 14.0 | 69 | 118 | 100 |
| 70 | Strontium | strontium | — | 3 RARE | 14.0 | 70 | 118 | 100 |
| 71 | Zirconium | zirconium | — | 3 RARE | 14.0 | 71 | 118 | 100 |
| 72 | Technetium | technetium | — | 3 RARE | 13.0 | 72 | 118 | 100 |
| 73 | Ruthenium | ruthenium | — | 3 RARE | 13.0 | 73 | 118 | 100 |
| 74 | Indium | indium | — | 3 RARE | 12.0 | 74 | 118 | 100 |
| 75 | Antimony | antimony | — | 3 RARE | 12.0 | 75 | 118 | 100 |
| 76 | Neodymium | neodymium | — | 3 RARE | 12.0 | 76 | 118 | 100 |
| 77 | Actinium | actinium | — | 3 RARE | 11.0 | 77 | 118 | 100 |
| 78 | Berkelium | berkelium | — | 3 RARE | 11.0 | 78 | 118 | 100 |
| 79 | Lawrencium | lawrencium | — | 3 RARE | 10.0 | 79 | 118 | 100 |
| 80 | Scandium | scandium | — | 3 RARE | 10.0 | 80 | 118 | 98 |
| 81 | Niobium | niobium | — | 3 RARE | 9.7 | 81 | 118 | 98 |
| 82 | Tellurium | tellurium | — | 3 RARE | 9.3 | 82 | 118 | 98 |
| 83 | Praseodymium | praseodymium | — | 3 RARE | 8.9 | 83 | 118 | 98 |
| 84 | Gadolinium | gadolinium | gd | 3 RARE | 8.5 | 84 | 118 | 98 |
| 85 | Astatine | astatine | — | 3 RARE | 8.1 | 85 | 118 | 98 |
| 86 | Yttrium | yttrium | — | 4 DEEP CUT | 6.8 | 86 | 118 | 96 |
| 87 | Samarium | samarium | — | 4 DEEP CUT | 6.6 | 87 | 118 | 96 |
| 88 | Rutherfordium | rutherfordium | — | 4 DEEP CUT | 6.3 | 88 | 118 | 96 |
| 89 | Promethium | promethium | — | 4 DEEP CUT | 6.1 | 89 | 118 | 95 |
| 90 | Europium | europium | — | 4 DEEP CUT | 5.9 | 90 | 118 | 95 |
| 91 | Protactinium | protactinium | — | 4 DEEP CUT | 5.6 | 91 | 118 | 95 |
| 92 | Seaborgium | seaborgium | — | 4 DEEP CUT | 5.4 | 92 | 118 | 95 |
| 93 | Thallium | thallium | — | 4 DEEP CUT | 5.2 | 93 | 118 | 94 |
| 94 | Dubnium | dubnium | — | 4 DEEP CUT | 4.9 | 94 | 118 | 94 |
| 95 | Terbium | terbium | — | 4 DEEP CUT | 4.7 | 95 | 118 | 92 |
| 96 | Dysprosium | dysprosium | — | 4 DEEP CUT | 4.4 | 96 | 118 | 92 |
| 97 | Hafnium | hafnium | — | 4 DEEP CUT | 4.2 | 97 | 118 | 92 |
| 98 | Iridium | iridium | ir | 4 DEEP CUT | 4.0 | 98 | 118 | 92 |
| 99 | Bohrium | bohrium | — | 4 DEEP CUT | 3.7 | 99 | 118 | 92 |
| 100 | Ytterbium | ytterbium | yb | 4 DEEP CUT | 3.5 | 100 | 118 | 90 |
| 101 | Tantalum | tantalum | — | 4 DEEP CUT | 3.3 | 101 | 118 | 90 |
| 102 | Osmium | osmium | os | 4 DEEP CUT | 3.0 | 102 | 118 | 90 |
| 103 | Hassium | hassium | — | 4 DEEP CUT | 2.8 | 103 | 118 | 90 |
| 104 | Holmium | holmium | — | 4 DEEP CUT | 2.5 | 104 | 118 | 88 |
| 105 | Erbium | erbium | — | 4 DEEP CUT | 2.3 | 105 | 118 | 88 |
| 106 | Lutetium | lutetium | — | 4 DEEP CUT | 2.1 | 106 | 118 | 88 |
| 107 | Rhenium | rhenium | — | 5 ONE-IN-A-MILLION | 1.7 | 107 | 118 | 88 |
| 108 | Meitnerium | meitnerium | — | 5 ONE-IN-A-MILLION | 1.6 | 108 | 118 | 88 |
| 109 | Oganesson | oganesson | og | 5 ONE-IN-A-MILLION | 1.5 | 109 | 118 | 88 |
| 110 | Thulium | thulium | — | 5 ONE-IN-A-MILLION | 1.3 | 110 | 118 | 86 |
| 111 | Darmstadtium | darmstadtium | — | 5 ONE-IN-A-MILLION | 1.2 | 111 | 118 | 86 |
| 112 | Copernicium | copernicium | — | 5 ONE-IN-A-MILLION | 1.1 | 112 | 118 | 86 |
| 113 | Roentgenium | roentgenium | — | 5 ONE-IN-A-MILLION | 0.9 | 113 | 118 | 84 |
| 114 | Flerovium | flerovium | — | 5 ONE-IN-A-MILLION | 0.8 | 114 | 118 | 84 |
| 115 | Nihonium | nihonium | — | 5 ONE-IN-A-MILLION | 0.7 | 115 | 118 | 82 |
| 116 | Moscovium | moscovium | — | 5 ONE-IN-A-MILLION | 0.6 | 116 | 118 | 80 |
| 117 | Livermorium | livermorium | — | 5 ONE-IN-A-MILLION | 0.4 | 117 | 118 | 80 |
| 118 | Tennessine | tennessine | — | 5 ONE-IN-A-MILLION | 0.3 | 118 | 118 | 78 |

#### Q02 · Name any moon in the Solar System (excluding Earth’s Moon).

Version 2 (v1, `draft`) · 32 answers · 0 aliases · Genre: Science & Nature

| ID | Canonical answer | Normalized | Aliases | Rarity tier | Pct | Rank | Total | Sitelinks |
|---|---|---|---|---|---|---|---|---|
| 119 | Titan | titan | — | 1 COMMON | 90.0 | 1 | 32 | 145 |
| 120 | Europa | europa | — | 1 COMMON | 83.0 | 2 | 32 | 138 |
| 121 | Io | io | — | 1 COMMON | 77.0 | 3 | 32 | 132 |
| 122 | Ganymede | ganymede | — | 1 COMMON | 70.0 | 4 | 32 | 130 |
| 123 | Callisto | callisto | — | 1 COMMON | 64.0 | 5 | 32 | 122 |
| 124 | Phobos | phobos | — | 1 COMMON | 57.0 | 6 | 32 | 118 |
| 125 | Deimos | deimos | — | 1 COMMON | 50.0 | 7 | 32 | 112 |
| 126 | Enceladus | enceladus | — | 2 UNCOMMON | 43.0 | 8 | 32 | 108 |
| 127 | Triton | triton | — | 2 UNCOMMON | 40.0 | 9 | 32 | 105 |
| 128 | Charon | charon | — | 2 UNCOMMON | 38.0 | 10 | 32 | 98 |
| 129 | Mimas | mimas | — | 2 UNCOMMON | 35.0 | 11 | 32 | 86 |
| 130 | Iapetus | iapetus | — | 2 UNCOMMON | 32.0 | 12 | 32 | 82 |
| 131 | Rhea | rhea | — | 2 UNCOMMON | 29.0 | 13 | 32 | 78 |
| 132 | Titania | titania | — | 2 UNCOMMON | 26.0 | 14 | 32 | 74 |
| 133 | Oberon | oberon | — | 2 UNCOMMON | 23.0 | 15 | 32 | 72 |
| 134 | Miranda | miranda | — | 3 RARE | 19.0 | 16 | 32 | 70 |
| 135 | Ariel | ariel | — | 3 RARE | 17.0 | 17 | 32 | 68 |
| 136 | Umbriel | umbriel | — | 3 RARE | 16.0 | 18 | 32 | 66 |
| 137 | Dione | dione | — | 3 RARE | 14.0 | 19 | 32 | 65 |
| 138 | Tethys | tethys | — | 3 RARE | 13.0 | 20 | 32 | 64 |
| 139 | Hyperion | hyperion | — | 3 RARE | 11.0 | 21 | 32 | 60 |
| 140 | Phoebe | phoebe | — | 3 RARE | 10.0 | 22 | 32 | 58 |
| 141 | Amalthea | amalthea | — | 3 RARE | 8.5 | 23 | 32 | 52 |
| 142 | Nereid | nereid | — | 4 DEEP CUT | 6.4 | 24 | 32 | 48 |
| 143 | Proteus | proteus | — | 4 DEEP CUT | 5.5 | 25 | 32 | 44 |
| 144 | Nix | nix | — | 4 DEEP CUT | 4.6 | 26 | 32 | 42 |
| 145 | Hydra | hydra | — | 4 DEEP CUT | 3.7 | 27 | 32 | 41 |
| 146 | Pan | pan | — | 4 DEEP CUT | 2.8 | 28 | 32 | 38 |
| 147 | Daphnis | daphnis | — | 5 ONE-IN-A-MILLION | 1.8 | 29 | 32 | 32 |
| 148 | Methone | methone | — | 5 ONE-IN-A-MILLION | 1.3 | 30 | 32 | 25 |
| 149 | Despina | despina | — | 5 ONE-IN-A-MILLION | 0.8 | 31 | 32 | 22 |
| 150 | Puck | puck | — | 5 ONE-IN-A-MILLION | 0.3 | 32 | 32 | 20 |

#### Q03 · Name any Nobel laureate in Physics.

Version 3 (v1, `draft`) · 52 answers · 36 aliases · Genre: Science & Nature

| ID | Canonical answer | Normalized | Aliases | Rarity tier | Pct | Rank | Total | Sitelinks |
|---|---|---|---|---|---|---|---|---|
| 151 | Albert Einstein | albert einstein | einstein | 1 COMMON | 90.0 | 1 | 52 | 220 |
| 152 | Marie Curie | marie curie | curie | 1 COMMON | 86.0 | 2 | 52 | 210 |
| 153 | Niels Bohr | niels bohr | bohr | 1 COMMON | 82.0 | 3 | 52 | 180 |
| 154 | Werner Heisenberg | werner heisenberg | heisenberg | 1 COMMON | 78.0 | 4 | 52 | 170 |
| 155 | Erwin Schrödinger | erwin schrödinger | schrodinger, schrödinger | 1 COMMON | 74.0 | 5 | 52 | 165 |
| 156 | Enrico Fermi | enrico fermi | fermi | 1 COMMON | 70.0 | 6 | 52 | 165 |
| 157 | Max Planck | max planck | planck | 1 COMMON | 66.0 | 7 | 52 | 160 |
| 158 | Richard Feynman | richard feynman | feynman | 1 COMMON | 62.0 | 8 | 52 | 158 |
| 159 | Wilhelm Röntgen | wilhelm röntgen | roentgen, röntgen | 1 COMMON | 58.0 | 9 | 52 | 150 |
| 160 | Paul Dirac | paul dirac | dirac | 1 COMMON | 54.0 | 10 | 52 | 150 |
| 161 | J. J. Thomson | j. j. thomson | thomson | 1 COMMON | 50.0 | 11 | 52 | 140 |
| 162 | Pierre Curie | pierre curie | — | 1 COMMON | 46.0 | 12 | 52 | 140 |
| 163 | Louis de Broglie | louis de broglie | de broglie, broglie | 2 UNCOMMON | 43.0 | 13 | 52 | 140 |
| 164 | Wolfgang Pauli | wolfgang pauli | pauli | 2 UNCOMMON | 41.0 | 14 | 52 | 140 |
| 165 | Chandrasekhar | chandrasekhar | subrahmanyan chandrasekhar | 2 UNCOMMON | 39.0 | 15 | 52 | 130 |
| 166 | Hans Bethe | hans bethe | bethe | 2 UNCOMMON | 37.0 | 16 | 52 | 130 |
| 167 | Steven Weinberg | steven weinberg | weinberg | 2 UNCOMMON | 35.0 | 17 | 52 | 130 |
| 168 | Max Born | max born | born | 2 UNCOMMON | 34.0 | 18 | 52 | 120 |
| 169 | Hendrik Lorentz | hendrik lorentz | lorentz | 2 UNCOMMON | 32.0 | 19 | 52 | 120 |
| 170 | Henri Becquerel | henri becquerel | becquerel | 2 UNCOMMON | 30.0 | 20 | 52 | 120 |
| 171 | Albert Michelson | albert michelson | — | 2 UNCOMMON | 28.0 | 21 | 52 | 120 |
| 172 | Gustav Hertz | gustav hertz | hertz | 2 UNCOMMON | 26.0 | 22 | 52 | 120 |
| 173 | Arthur Compton | arthur compton | compton | 2 UNCOMMON | 24.0 | 23 | 52 | 120 |
| 174 | Ernest Lawrence | ernest lawrence | lawrence | 2 UNCOMMON | 23.0 | 24 | 52 | 120 |
| 175 | Lev Landau | lev landau | landau | 2 UNCOMMON | 21.0 | 25 | 52 | 120 |
| 176 | John Bardeen | john bardeen | bardeen | 3 RARE | 19.0 | 26 | 52 | 120 |
| 177 | Murray Gell-Mann | murray gell-mann | gell-mann | 3 RARE | 18.0 | 27 | 52 | 120 |
| 178 | Peter Higgs | peter higgs | higgs | 3 RARE | 17.0 | 28 | 52 | 120 |
| 179 | Abdus Salam | abdus salam | — | 3 RARE | 16.0 | 29 | 52 | 110 |
| 180 | Sheldon Glashow | sheldon glashow | — | 3 RARE | 15.0 | 30 | 52 | 110 |
| 181 | Julian Schwinger | julian schwinger | — | 3 RARE | 14.0 | 31 | 52 | 110 |
| 182 | Hideki Yukawa | hideki yukawa | yukawa | 3 RARE | 13.0 | 32 | 52 | 110 |
| 183 | C. T. R. Wilson | c. t. r. wilson | — | 3 RARE | 12.0 | 33 | 52 | 110 |
| 184 | Chen-Ning Yang | chen-ning yang | yang | 3 RARE | 11.0 | 34 | 52 | 110 |
| 185 | Roger Penrose | roger penrose | penrose | 3 RARE | 10.0 | 35 | 52 | 110 |
| 186 | Tsung-Dao Lee | tsung-dao lee | lee | 3 RARE | 9.5 | 36 | 52 | 105 |
| 187 | Sin-Itiro Tomonaga | sin-itiro tomonaga | — | 3 RARE | 8.6 | 37 | 52 | 100 |
| 188 | Pieter Zeeman | pieter zeeman | — | 4 DEEP CUT | 6.8 | 38 | 52 | 100 |
| 189 | James Franck | james franck | — | 4 DEEP CUT | 6.3 | 39 | 52 | 100 |
| 190 | C. V. Raman | c. v. raman | raman | 4 DEEP CUT | 5.8 | 40 | 52 | 100 |
| 191 | Arno Penzias | arno penzias | — | 4 DEEP CUT | 5.2 | 41 | 52 | 100 |
| 192 | Robert Woodrow Wilson | robert woodrow wilson | — | 4 DEEP CUT | 4.7 | 42 | 52 | 100 |
| 193 | François Englert | françois englert | englert | 4 DEEP CUT | 4.1 | 43 | 52 | 100 |
| 194 | Kip Thorne | kip thorne | thorne | 4 DEEP CUT | 3.6 | 44 | 52 | 100 |
| 195 | Charles Glover Barkla | charles glover barkla | — | 4 DEEP CUT | 3.0 | 45 | 52 | 90 |
| 196 | Barry Barish | barry barish | — | 4 DEEP CUT | 2.5 | 46 | 52 | 90 |
| 197 | Rainer Weiss | rainer weiss | — | 5 ONE-IN-A-MILLION | 1.8 | 47 | 52 | 90 |
| 198 | Anton Zeilinger | anton zeilinger | — | 5 ONE-IN-A-MILLION | 1.5 | 48 | 52 | 90 |
| 199 | Andre Geim | andre geim | — | 5 ONE-IN-A-MILLION | 1.2 | 49 | 52 | 90 |
| 200 | Alain Aspect | alain aspect | — | 5 ONE-IN-A-MILLION | 0.9 | 50 | 52 | 80 |
| 201 | John Clauser | john clauser | — | 5 ONE-IN-A-MILLION | 0.6 | 51 | 52 | 80 |
| 202 | Konstantin Novoselov | konstantin novoselov | — | 5 ONE-IN-A-MILLION | 0.3 | 52 | 52 | 80 |

#### Q04 · Name any confirmed exoplanet.

Version 4 (v1, `draft`) · 18 answers · 6 aliases · Genre: Science & Nature

| ID | Canonical answer | Normalized | Aliases | Rarity tier | Pct | Rank | Total | Sitelinks |
|---|---|---|---|---|---|---|---|---|
| 203 | Kepler-452b | kepler-452b | earth 2.0 | 1 COMMON | 90.0 | 1 | 18 | 100 |
| 204 | Kepler-186f | kepler-186f | — | 1 COMMON | 78.0 | 2 | 18 | 95 |
| 205 | Proxima Centauri b | proxima centauri b | proxima b | 1 COMMON | 66.0 | 3 | 18 | 90 |
| 206 | TRAPPIST-1e | trappist-1e | trappist-1 e | 1 COMMON | 54.0 | 4 | 18 | 85 |
| 207 | 51 Pegasi b | 51 pegasi b | dimidium | 2 UNCOMMON | 43.0 | 5 | 18 | 85 |
| 208 | Kepler-22b | kepler-22b | — | 2 UNCOMMON | 37.0 | 6 | 18 | 85 |
| 209 | TRAPPIST-1d | trappist-1d | — | 2 UNCOMMON | 32.0 | 7 | 18 | 80 |
| 210 | HD 209458 b | hd 209458 b | osiris | 2 UNCOMMON | 26.0 | 8 | 18 | 80 |
| 211 | 55 Cancri e | 55 cancri e | — | 2 UNCOMMON | 21.0 | 9 | 18 | 80 |
| 212 | TRAPPIST-1f | trappist-1f | — | 3 RARE | 17.0 | 10 | 18 | 78 |
| 213 | TRAPPIST-1g | trappist-1g | — | 3 RARE | 14.0 | 11 | 18 | 78 |
| 214 | Gliese 581g | gliese 581g | — | 3 RARE | 11.0 | 12 | 18 | 75 |
| 215 | K2-18b | k2-18b | — | 3 RARE | 8.6 | 13 | 18 | 75 |
| 216 | WASP-12b | wasp-12b | — | 4 DEEP CUT | 5.8 | 14 | 18 | 70 |
| 217 | GJ 1214 b | gj 1214 b | — | 4 DEEP CUT | 4.1 | 15 | 18 | 70 |
| 218 | Kepler-16b | kepler-16b | — | 4 DEEP CUT | 2.5 | 16 | 18 | 65 |
| 219 | TOI-700 d | toi-700 d | — | 5 ONE-IN-A-MILLION | 1.2 | 17 | 18 | 60 |
| 220 | PSR B1257+12 b | psr b1257+12 b | poltergeist | 5 ONE-IN-A-MILLION | 0.3 | 18 | 18 | 60 |

#### Q05 · Name any country in the world.

Version 5 (v1, `draft`) · 197 answers · 32 aliases · Genre: Geography

| ID | Canonical answer | Normalized | Aliases | Rarity tier | Pct | Rank | Total | Sitelinks |
|---|---|---|---|---|---|---|---|---|
| 221 | United States | united states | usa, us, america, united states of america | 1 COMMON | 90.0 | 1 | 197 | 300 |
| 222 | China | china | — | 1 COMMON | 89.0 | 2 | 197 | 290 |
| 223 | India | india | — | 1 COMMON | 88.0 | 3 | 197 | 290 |
| 224 | United Kingdom | united kingdom | uk, britain, great britain | 1 COMMON | 87.0 | 4 | 197 | 290 |
| 225 | France | france | — | 1 COMMON | 86.0 | 5 | 197 | 285 |
| 226 | Germany | germany | — | 1 COMMON | 85.0 | 6 | 197 | 285 |
| 227 | Russia | russia | — | 1 COMMON | 84.0 | 7 | 197 | 285 |
| 228 | Brazil | brazil | — | 1 COMMON | 83.0 | 8 | 197 | 280 |
| 229 | Japan | japan | — | 1 COMMON | 82.0 | 9 | 197 | 280 |
| 230 | Canada | canada | — | 1 COMMON | 81.0 | 10 | 197 | 275 |
| 231 | Italy | italy | — | 1 COMMON | 80.0 | 11 | 197 | 275 |
| 232 | Australia | australia | — | 1 COMMON | 79.0 | 12 | 197 | 265 |
| 233 | Mexico | mexico | — | 1 COMMON | 77.0 | 13 | 197 | 265 |
| 234 | Spain | spain | — | 1 COMMON | 76.0 | 14 | 197 | 265 |
| 235 | Indonesia | indonesia | — | 1 COMMON | 75.0 | 15 | 197 | 240 |
| 236 | Netherlands | netherlands | holland | 1 COMMON | 74.0 | 16 | 197 | 235 |
| 237 | Argentina | argentina | — | 1 COMMON | 73.0 | 17 | 197 | 230 |
| 238 | South Africa | south africa | — | 1 COMMON | 72.0 | 18 | 197 | 230 |
| 239 | South Korea | south korea | — | 1 COMMON | 71.0 | 19 | 197 | 230 |
| 240 | Switzerland | switzerland | — | 1 COMMON | 70.0 | 20 | 197 | 230 |
| 241 | Turkey | turkey | turkiye | 1 COMMON | 69.0 | 21 | 197 | 230 |
| 242 | Sweden | sweden | — | 1 COMMON | 68.0 | 22 | 197 | 225 |
| 243 | Belgium | belgium | — | 1 COMMON | 67.0 | 23 | 197 | 220 |
| 244 | Egypt | egypt | — | 1 COMMON | 66.0 | 24 | 197 | 220 |
| 245 | Greece | greece | — | 1 COMMON | 65.0 | 25 | 197 | 220 |
| 246 | Iran | iran | — | 1 COMMON | 64.0 | 26 | 197 | 220 |
| 247 | New Zealand | new zealand | — | 1 COMMON | 63.0 | 27 | 197 | 220 |
| 248 | Israel | israel | — | 1 COMMON | 62.0 | 28 | 197 | 215 |
| 249 | Poland | poland | — | 1 COMMON | 61.0 | 29 | 197 | 215 |
| 250 | Ukraine | ukraine | — | 1 COMMON | 60.0 | 30 | 197 | 215 |
| 251 | Colombia | colombia | — | 1 COMMON | 59.0 | 31 | 197 | 210 |
| 252 | Denmark | denmark | — | 1 COMMON | 58.0 | 32 | 197 | 210 |
| 253 | Norway | norway | — | 1 COMMON | 57.0 | 33 | 197 | 210 |
| 254 | Pakistan | pakistan | — | 1 COMMON | 56.0 | 34 | 197 | 210 |
| 255 | Portugal | portugal | — | 1 COMMON | 55.0 | 35 | 197 | 210 |
| 256 | Taiwan | taiwan | — | 1 COMMON | 53.0 | 36 | 197 | 210 |
| 257 | Ireland | ireland | — | 1 COMMON | 52.0 | 37 | 197 | 205 |
| 258 | Philippines | philippines | — | 1 COMMON | 51.0 | 38 | 197 | 205 |
| 259 | Saudi Arabia | saudi arabia | — | 1 COMMON | 50.0 | 39 | 197 | 205 |
| 260 | Thailand | thailand | — | 1 COMMON | 49.0 | 40 | 197 | 205 |
| 261 | Austria | austria | — | 1 COMMON | 48.0 | 41 | 197 | 200 |
| 262 | Bangladesh | bangladesh | — | 1 COMMON | 47.0 | 42 | 197 | 200 |
| 263 | Chile | chile | — | 1 COMMON | 46.0 | 43 | 197 | 200 |
| 264 | Finland | finland | — | 1 COMMON | 45.0 | 44 | 197 | 200 |
| 265 | Morocco | morocco | — | 2 UNCOMMON | 44.0 | 45 | 197 | 200 |
| 266 | Nigeria | nigeria | — | 2 UNCOMMON | 43.0 | 46 | 197 | 200 |
| 267 | Vietnam | vietnam | — | 2 UNCOMMON | 43.0 | 47 | 197 | 200 |
| 268 | Malaysia | malaysia | — | 2 UNCOMMON | 42.0 | 48 | 197 | 195 |
| 269 | Singapore | singapore | — | 2 UNCOMMON | 42.0 | 49 | 197 | 195 |
| 270 | Afghanistan | afghanistan | — | 2 UNCOMMON | 41.0 | 50 | 197 | 190 |
| 271 | Cuba | cuba | — | 2 UNCOMMON | 41.0 | 51 | 197 | 190 |
| 272 | Czech Republic | czech republic | czechia | 2 UNCOMMON | 40.0 | 52 | 197 | 190 |
| 273 | Hungary | hungary | — | 2 UNCOMMON | 40.0 | 53 | 197 | 190 |
| 274 | Iraq | iraq | — | 2 UNCOMMON | 39.0 | 54 | 197 | 190 |
| 275 | North Korea | north korea | — | 2 UNCOMMON | 39.0 | 55 | 197 | 190 |
| 276 | United Arab Emirates | united arab emirates | uae, emirates | 2 UNCOMMON | 38.0 | 56 | 197 | 190 |
| 277 | Ethiopia | ethiopia | — | 2 UNCOMMON | 38.0 | 57 | 197 | 185 |
| 278 | Peru | peru | — | 2 UNCOMMON | 37.0 | 58 | 197 | 185 |
| 279 | Algeria | algeria | — | 2 UNCOMMON | 37.0 | 59 | 197 | 180 |
| 280 | Romania | romania | — | 2 UNCOMMON | 37.0 | 60 | 197 | 180 |
| 281 | Venezuela | venezuela | — | 2 UNCOMMON | 36.0 | 61 | 197 | 180 |
| 282 | Azerbaijan | azerbaijan | — | 2 UNCOMMON | 36.0 | 62 | 197 | 175 |
| 283 | Bulgaria | bulgaria | — | 2 UNCOMMON | 35.0 | 63 | 197 | 175 |
| 284 | DR Congo | dr congo | drc, dr congo, democratic republic of the congo, zaire | 2 UNCOMMON | 35.0 | 64 | 197 | 175 |
| 285 | Ghana | ghana | — | 2 UNCOMMON | 34.0 | 65 | 197 | 175 |
| 286 | Iceland | iceland | — | 2 UNCOMMON | 34.0 | 66 | 197 | 175 |
| 287 | Kazakhstan | kazakhstan | — | 2 UNCOMMON | 33.0 | 67 | 197 | 175 |
| 288 | Kenya | kenya | — | 2 UNCOMMON | 33.0 | 68 | 197 | 175 |
| 289 | Myanmar | myanmar | burma | 2 UNCOMMON | 32.0 | 69 | 197 | 175 |
| 290 | Sri Lanka | sri lanka | — | 2 UNCOMMON | 32.0 | 70 | 197 | 175 |
| 291 | Belarus | belarus | — | 2 UNCOMMON | 31.0 | 71 | 197 | 170 |
| 292 | Croatia | croatia | — | 2 UNCOMMON | 31.0 | 72 | 197 | 170 |
| 293 | Serbia | serbia | — | 2 UNCOMMON | 30.0 | 73 | 197 | 170 |
| 294 | Syria | syria | — | 2 UNCOMMON | 30.0 | 74 | 197 | 170 |
| 295 | Bolivia | bolivia | — | 2 UNCOMMON | 29.0 | 75 | 197 | 165 |
| 296 | Cambodia | cambodia | — | 2 UNCOMMON | 29.0 | 76 | 197 | 165 |
| 297 | Georgia | georgia | — | 2 UNCOMMON | 29.0 | 77 | 197 | 165 |
| 298 | Palestine | palestine | — | 2 UNCOMMON | 28.0 | 78 | 197 | 165 |
| 299 | Sudan | sudan | — | 2 UNCOMMON | 28.0 | 79 | 197 | 165 |
| 300 | Tanzania | tanzania | — | 2 UNCOMMON | 27.0 | 80 | 197 | 165 |
| 301 | Angola | angola | — | 2 UNCOMMON | 27.0 | 81 | 197 | 160 |
| 302 | Bosnia and Herzegovina | bosnia and herzegovina | bosnia | 2 UNCOMMON | 26.0 | 82 | 197 | 160 |
| 303 | Ecuador | ecuador | — | 2 UNCOMMON | 26.0 | 83 | 197 | 160 |
| 304 | Jordan | jordan | — | 2 UNCOMMON | 25.0 | 84 | 197 | 160 |
| 305 | Nepal | nepal | — | 2 UNCOMMON | 25.0 | 85 | 197 | 160 |
| 306 | Uruguay | uruguay | — | 2 UNCOMMON | 24.0 | 86 | 197 | 160 |
| 307 | Armenia | armenia | — | 2 UNCOMMON | 24.0 | 87 | 197 | 155 |
| 308 | Estonia | estonia | — | 2 UNCOMMON | 23.0 | 88 | 197 | 155 |
| 309 | Lebanon | lebanon | — | 2 UNCOMMON | 23.0 | 89 | 197 | 155 |
| 310 | Lithuania | lithuania | — | 2 UNCOMMON | 22.0 | 90 | 197 | 155 |
| 311 | Luxembourg | luxembourg | — | 2 UNCOMMON | 22.0 | 91 | 197 | 155 |
| 312 | Albania | albania | — | 2 UNCOMMON | 21.0 | 92 | 197 | 150 |
| 313 | Cameroon | cameroon | — | 2 UNCOMMON | 21.0 | 93 | 197 | 150 |
| 314 | Costa Rica | costa rica | — | 2 UNCOMMON | 21.0 | 94 | 197 | 150 |
| 315 | Cyprus | cyprus | — | 2 UNCOMMON | 20.0 | 95 | 197 | 150 |
| 316 | Ivory Coast | ivory coast | cote divoire, côte divoire | 3 RARE | 19.0 | 96 | 197 | 150 |
| 317 | Latvia | latvia | — | 3 RARE | 19.0 | 97 | 197 | 150 |
| 318 | Madagascar | madagascar | — | 3 RARE | 18.0 | 98 | 197 | 150 |
| 319 | Mongolia | mongolia | — | 3 RARE | 18.0 | 99 | 197 | 150 |
| 320 | Mozambique | mozambique | — | 3 RARE | 18.0 | 100 | 197 | 150 |
| 321 | Slovakia | slovakia | — | 3 RARE | 18.0 | 101 | 197 | 150 |
| 322 | Slovenia | slovenia | — | 3 RARE | 17.0 | 102 | 197 | 150 |
| 323 | Somalia | somalia | — | 3 RARE | 17.0 | 103 | 197 | 150 |
| 324 | Tunisia | tunisia | — | 3 RARE | 17.0 | 104 | 197 | 150 |
| 325 | Guatemala | guatemala | — | 3 RARE | 17.0 | 105 | 197 | 145 |
| 326 | Libya | libya | — | 3 RARE | 16.0 | 106 | 197 | 145 |
| 327 | Oman | oman | — | 3 RARE | 16.0 | 107 | 197 | 145 |
| 328 | Qatar | qatar | — | 3 RARE | 16.0 | 108 | 197 | 145 |
| 329 | Bhutan | bhutan | — | 3 RARE | 16.0 | 109 | 197 | 140 |
| 330 | Botswana | botswana | — | 3 RARE | 16.0 | 110 | 197 | 140 |
| 331 | Congo | congo | republic of the congo, congo brazzaville | 3 RARE | 15.0 | 111 | 197 | 140 |
| 332 | Dominican Republic | dominican republic | — | 3 RARE | 15.0 | 112 | 197 | 140 |
| 333 | Haiti | haiti | — | 3 RARE | 15.0 | 113 | 197 | 140 |
| 334 | Jamaica | jamaica | — | 3 RARE | 15.0 | 114 | 197 | 140 |
| 335 | Kosovo | kosovo | — | 3 RARE | 14.0 | 115 | 197 | 140 |
| 336 | Kuwait | kuwait | — | 3 RARE | 14.0 | 116 | 197 | 140 |
| 337 | Laos | laos | — | 3 RARE | 14.0 | 117 | 197 | 140 |
| 338 | Namibia | namibia | — | 3 RARE | 14.0 | 118 | 197 | 140 |
| 339 | Panama | panama | — | 3 RARE | 13.0 | 119 | 197 | 140 |
| 340 | Paraguay | paraguay | — | 3 RARE | 13.0 | 120 | 197 | 140 |
| 341 | Senegal | senegal | — | 3 RARE | 13.0 | 121 | 197 | 140 |
| 342 | Uganda | uganda | — | 3 RARE | 13.0 | 122 | 197 | 140 |
| 343 | Uzbekistan | uzbekistan | — | 3 RARE | 12.0 | 123 | 197 | 140 |
| 344 | Vatican City | vatican city | vatican, holy see | 3 RARE | 12.0 | 124 | 197 | 140 |
| 345 | Yemen | yemen | — | 3 RARE | 12.0 | 125 | 197 | 140 |
| 346 | El Salvador | el salvador | — | 3 RARE | 12.0 | 126 | 197 | 135 |
| 347 | Kyrgyzstan | kyrgyzstan | — | 3 RARE | 12.0 | 127 | 197 | 135 |
| 348 | Malta | malta | — | 3 RARE | 11.0 | 128 | 197 | 135 |
| 349 | Rwanda | rwanda | — | 3 RARE | 11.0 | 129 | 197 | 135 |
| 350 | Bahamas | bahamas | the bahamas | 3 RARE | 11.0 | 130 | 197 | 130 |
| 351 | Bahrain | bahrain | — | 3 RARE | 11.0 | 131 | 197 | 130 |
| 352 | Benin | benin | — | 3 RARE | 10.0 | 132 | 197 | 130 |
| 353 | Brunei | brunei | — | 3 RARE | 10.0 | 133 | 197 | 130 |
| 354 | Burkina Faso | burkina faso | — | 3 RARE | 9.9 | 134 | 197 | 130 |
| 355 | Fiji | fiji | — | 3 RARE | 9.7 | 135 | 197 | 130 |
| 356 | Honduras | honduras | — | 3 RARE | 9.4 | 136 | 197 | 130 |
| 357 | Maldives | maldives | — | 3 RARE | 9.2 | 137 | 197 | 130 |
| 358 | Mauritius | mauritius | — | 3 RARE | 9.0 | 138 | 197 | 130 |
| 359 | Moldova | moldova | — | 3 RARE | 8.7 | 139 | 197 | 130 |
| 360 | Montenegro | montenegro | — | 3 RARE | 8.5 | 140 | 197 | 130 |
| 361 | North Macedonia | north macedonia | macedonia | 3 RARE | 8.3 | 141 | 197 | 130 |
| 362 | Papua New Guinea | papua new guinea | — | 3 RARE | 8.0 | 142 | 197 | 130 |
| 363 | South Sudan | south sudan | — | 4 DEEP CUT | 6.9 | 143 | 197 | 130 |
| 364 | Tajikistan | tajikistan | — | 4 DEEP CUT | 6.7 | 144 | 197 | 130 |
| 365 | Trinidad and Tobago | trinidad and tobago | trinidad | 4 DEEP CUT | 6.6 | 145 | 197 | 130 |
| 366 | Turkmenistan | turkmenistan | — | 4 DEEP CUT | 6.5 | 146 | 197 | 130 |
| 367 | Central African Republic | central african republic | — | 4 DEEP CUT | 6.3 | 147 | 197 | 125 |
| 368 | Chad | chad | — | 4 DEEP CUT | 6.2 | 148 | 197 | 125 |
| 369 | Mali | mali | — | 4 DEEP CUT | 6.0 | 149 | 197 | 125 |
| 370 | Nicaragua | nicaragua | — | 4 DEEP CUT | 5.9 | 150 | 197 | 125 |
| 371 | Barbados | barbados | — | 4 DEEP CUT | 5.7 | 151 | 197 | 120 |
| 372 | Belize | belize | — | 4 DEEP CUT | 5.6 | 152 | 197 | 120 |
| 373 | Burundi | burundi | — | 4 DEEP CUT | 5.5 | 153 | 197 | 120 |
| 374 | Eritrea | eritrea | — | 4 DEEP CUT | 5.3 | 154 | 197 | 120 |
| 375 | Gabon | gabon | — | 4 DEEP CUT | 5.2 | 155 | 197 | 120 |
| 376 | Guinea | guinea | — | 4 DEEP CUT | 5.0 | 156 | 197 | 120 |
| 377 | Guyana | guyana | — | 4 DEEP CUT | 4.9 | 157 | 197 | 120 |
| 378 | Malawi | malawi | — | 4 DEEP CUT | 4.7 | 158 | 197 | 120 |
| 379 | Monaco | monaco | — | 4 DEEP CUT | 4.6 | 159 | 197 | 120 |
| 380 | Niger | niger | — | 4 DEEP CUT | 4.5 | 160 | 197 | 120 |
| 381 | Zambia | zambia | — | 4 DEEP CUT | 4.3 | 161 | 197 | 120 |
| 382 | Zimbabwe | zimbabwe | — | 4 DEEP CUT | 4.2 | 162 | 197 | 120 |
| 383 | Liberia | liberia | — | 4 DEEP CUT | 4.0 | 163 | 197 | 115 |
| 384 | Andorra | andorra | — | 4 DEEP CUT | 3.9 | 164 | 197 | 110 |
| 385 | Cabo Verde | cabo verde | cape verde | 4 DEEP CUT | 3.8 | 165 | 197 | 110 |
| 386 | Equatorial Guinea | equatorial guinea | — | 4 DEEP CUT | 3.6 | 166 | 197 | 110 |
| 387 | Eswatini | eswatini | swaziland | 4 DEEP CUT | 3.5 | 167 | 197 | 110 |
| 388 | Gambia | gambia | — | 4 DEEP CUT | 3.3 | 168 | 197 | 110 |
| 389 | Sierra Leone | sierra leone | — | 4 DEEP CUT | 3.2 | 169 | 197 | 110 |
| 390 | Suriname | suriname | — | 4 DEEP CUT | 3.0 | 170 | 197 | 110 |
| 391 | Timor-Leste | timor-leste | east timor | 4 DEEP CUT | 2.9 | 171 | 197 | 110 |
| 392 | Djibouti | djibouti | — | 4 DEEP CUT | 2.8 | 172 | 197 | 105 |
| 393 | Liechtenstein | liechtenstein | — | 4 DEEP CUT | 2.6 | 173 | 197 | 105 |
| 394 | Mauritania | mauritania | — | 4 DEEP CUT | 2.5 | 174 | 197 | 105 |
| 395 | Seychelles | seychelles | — | 4 DEEP CUT | 2.3 | 175 | 197 | 105 |
| 396 | Togo | togo | — | 4 DEEP CUT | 2.2 | 176 | 197 | 105 |
| 397 | Lesotho | lesotho | — | 4 DEEP CUT | 2.1 | 177 | 197 | 100 |
| 398 | San Marino | san marino | — | 5 ONE-IN-A-MILLION | 1.8 | 178 | 197 | 100 |
| 399 | Solomon Islands | solomon islands | — | 5 ONE-IN-A-MILLION | 1.7 | 179 | 197 | 100 |
| 400 | Comoros | comoros | — | 5 ONE-IN-A-MILLION | 1.6 | 180 | 197 | 95 |
| 401 | Dominica | dominica | — | 5 ONE-IN-A-MILLION | 1.5 | 181 | 197 | 95 |
| 402 | Grenada | grenada | — | 5 ONE-IN-A-MILLION | 1.4 | 182 | 197 | 95 |
| 403 | Guinea-Bissau | guinea-bissau | — | 5 ONE-IN-A-MILLION | 1.4 | 183 | 197 | 95 |
| 404 | Marshall Islands | marshall islands | — | 5 ONE-IN-A-MILLION | 1.3 | 184 | 197 | 95 |
| 405 | Samoa | samoa | — | 5 ONE-IN-A-MILLION | 1.2 | 185 | 197 | 95 |
| 406 | Tonga | tonga | — | 5 ONE-IN-A-MILLION | 1.1 | 186 | 197 | 95 |
| 407 | Vanuatu | vanuatu | — | 5 ONE-IN-A-MILLION | 1.1 | 187 | 197 | 95 |
| 408 | Antigua and Barbuda | antigua and barbuda | — | 5 ONE-IN-A-MILLION | 1.0 | 188 | 197 | 90 |
| 409 | Micronesia | micronesia | — | 5 ONE-IN-A-MILLION | 0.9 | 189 | 197 | 90 |
| 410 | Saint Kitts and Nevis | saint kitts and nevis | — | 5 ONE-IN-A-MILLION | 0.8 | 190 | 197 | 90 |
| 411 | Saint Lucia | saint lucia | — | 5 ONE-IN-A-MILLION | 0.8 | 191 | 197 | 90 |
| 412 | Saint Vincent and the Grenadines | saint vincent and the grenadines | — | 5 ONE-IN-A-MILLION | 0.7 | 192 | 197 | 90 |
| 413 | Kiribati | kiribati | — | 5 ONE-IN-A-MILLION | 0.6 | 193 | 197 | 85 |
| 414 | Palau | palau | — | 5 ONE-IN-A-MILLION | 0.5 | 194 | 197 | 85 |
| 415 | Sao Tome and Principe | sao tome and principe | são tomé and príncipe, sao tome | 5 ONE-IN-A-MILLION | 0.5 | 195 | 197 | 85 |
| 416 | Nauru | nauru | — | 5 ONE-IN-A-MILLION | 0.4 | 196 | 197 | 70 |
| 417 | Tuvalu | tuvalu | — | 5 ONE-IN-A-MILLION | 0.3 | 197 | 197 | 70 |

#### Q06 · Name any US state.

Version 6 (v1, `draft`) · 50 answers · 0 aliases · Genre: Geography

| ID | Canonical answer | Normalized | Aliases | Rarity tier | Pct | Rank | Total | Sitelinks |
|---|---|---|---|---|---|---|---|---|
| 418 | California | california | — | 1 COMMON | 90.0 | 1 | 50 | 190 |
| 419 | Texas | texas | — | 1 COMMON | 86.0 | 2 | 50 | 190 |
| 420 | New York | new york | — | 1 COMMON | 82.0 | 3 | 50 | 185 |
| 421 | Florida | florida | — | 1 COMMON | 77.0 | 4 | 50 | 185 |
| 422 | Alaska | alaska | — | 1 COMMON | 73.0 | 5 | 50 | 175 |
| 423 | Hawaii | hawaii | — | 1 COMMON | 69.0 | 6 | 50 | 170 |
| 424 | Illinois | illinois | — | 1 COMMON | 65.0 | 7 | 50 | 170 |
| 425 | Pennsylvania | pennsylvania | — | 1 COMMON | 61.0 | 8 | 50 | 170 |
| 426 | Ohio | ohio | — | 1 COMMON | 57.0 | 9 | 50 | 165 |
| 427 | Georgia | georgia | — | 1 COMMON | 52.0 | 10 | 50 | 165 |
| 428 | Massachusetts | massachusetts | — | 1 COMMON | 48.0 | 11 | 50 | 165 |
| 429 | Michigan | michigan | — | 2 UNCOMMON | 44.0 | 12 | 50 | 160 |
| 430 | Washington | washington | — | 2 UNCOMMON | 42.0 | 13 | 50 | 160 |
| 431 | New Jersey | new jersey | — | 2 UNCOMMON | 40.0 | 14 | 50 | 160 |
| 432 | Virginia | virginia | — | 2 UNCOMMON | 38.0 | 15 | 50 | 160 |
| 433 | Arizona | arizona | — | 2 UNCOMMON | 36.0 | 16 | 50 | 155 |
| 434 | Colorado | colorado | — | 2 UNCOMMON | 34.0 | 17 | 50 | 155 |
| 435 | Maryland | maryland | — | 2 UNCOMMON | 32.0 | 18 | 50 | 150 |
| 436 | Tennessee | tennessee | — | 2 UNCOMMON | 30.0 | 19 | 50 | 150 |
| 437 | Indiana | indiana | — | 2 UNCOMMON | 29.0 | 20 | 50 | 150 |
| 438 | Minnesota | minnesota | — | 2 UNCOMMON | 27.0 | 21 | 50 | 150 |
| 439 | Missouri | missouri | — | 2 UNCOMMON | 25.0 | 22 | 50 | 145 |
| 440 | Wisconsin | wisconsin | — | 2 UNCOMMON | 23.0 | 23 | 50 | 145 |
| 441 | Louisiana | louisiana | — | 2 UNCOMMON | 21.0 | 24 | 50 | 145 |
| 442 | Oregon | oregon | — | 3 RARE | 19.0 | 25 | 50 | 145 |
| 443 | Connecticut | connecticut | — | 3 RARE | 18.0 | 26 | 50 | 145 |
| 444 | Nevada | nevada | — | 3 RARE | 17.0 | 27 | 50 | 145 |
| 445 | North Carolina | north carolina | — | 3 RARE | 16.0 | 28 | 50 | 145 |
| 446 | Kentucky | kentucky | — | 3 RARE | 15.0 | 29 | 50 | 140 |
| 447 | Oklahoma | oklahoma | — | 3 RARE | 14.0 | 30 | 50 | 140 |
| 448 | Utah | utah | — | 3 RARE | 13.0 | 31 | 50 | 140 |
| 449 | South Carolina | south carolina | — | 3 RARE | 12.0 | 32 | 50 | 140 |
| 450 | Alabama | alabama | — | 3 RARE | 11.0 | 33 | 50 | 140 |
| 451 | Iowa | iowa | — | 3 RARE | 10.0 | 34 | 50 | 135 |
| 452 | Arkansas | arkansas | — | 3 RARE | 9.2 | 35 | 50 | 135 |
| 453 | Mississippi | mississippi | — | 3 RARE | 8.3 | 36 | 50 | 135 |
| 454 | Kansas | kansas | — | 4 DEEP CUT | 6.6 | 37 | 50 | 135 |
| 455 | New Mexico | new mexico | — | 4 DEEP CUT | 6.0 | 38 | 50 | 135 |
| 456 | Nebraska | nebraska | — | 4 DEEP CUT | 5.5 | 39 | 50 | 130 |
| 457 | Idaho | idaho | — | 4 DEEP CUT | 4.9 | 40 | 50 | 130 |
| 458 | West Virginia | west virginia | — | 4 DEEP CUT | 4.3 | 41 | 50 | 130 |
| 459 | Maine | maine | — | 4 DEEP CUT | 3.8 | 42 | 50 | 130 |
| 460 | New Hampshire | new hampshire | — | 4 DEEP CUT | 3.2 | 43 | 50 | 130 |
| 461 | Montana | montana | — | 4 DEEP CUT | 2.6 | 44 | 50 | 130 |
| 462 | Rhode Island | rhode island | — | 4 DEEP CUT | 2.1 | 45 | 50 | 125 |
| 463 | Delaware | delaware | — | 5 ONE-IN-A-MILLION | 1.5 | 46 | 50 | 125 |
| 464 | South Dakota | south dakota | — | 5 ONE-IN-A-MILLION | 1.2 | 47 | 50 | 125 |
| 465 | North Dakota | north dakota | — | 5 ONE-IN-A-MILLION | 0.9 | 48 | 50 | 120 |
| 466 | Wyoming | wyoming | — | 5 ONE-IN-A-MILLION | 0.6 | 49 | 50 | 120 |
| 467 | Vermont | vermont | — | 5 ONE-IN-A-MILLION | 0.3 | 50 | 50 | 120 |

#### Q07 · Name any current member state of the European Union.

Version 7 (v1, `draft`) · 27 answers · 1 aliases · Genre: Geography

| ID | Canonical answer | Normalized | Aliases | Rarity tier | Pct | Rank | Total | Sitelinks |
|---|---|---|---|---|---|---|---|---|
| 468 | France | france | — | 1 COMMON | 90.0 | 1 | 27 | 285 |
| 469 | Germany | germany | — | 1 COMMON | 82.0 | 2 | 27 | 285 |
| 470 | Italy | italy | — | 1 COMMON | 74.0 | 3 | 27 | 275 |
| 471 | Spain | spain | — | 1 COMMON | 66.0 | 4 | 27 | 265 |
| 472 | Netherlands | netherlands | — | 1 COMMON | 59.0 | 5 | 27 | 235 |
| 473 | Sweden | sweden | — | 1 COMMON | 51.0 | 6 | 27 | 225 |
| 474 | Belgium | belgium | — | 2 UNCOMMON | 43.0 | 7 | 27 | 220 |
| 475 | Greece | greece | — | 2 UNCOMMON | 39.0 | 8 | 27 | 220 |
| 476 | Poland | poland | — | 2 UNCOMMON | 36.0 | 9 | 27 | 215 |
| 477 | Portugal | portugal | — | 2 UNCOMMON | 32.0 | 10 | 27 | 210 |
| 478 | Denmark | denmark | — | 2 UNCOMMON | 29.0 | 11 | 27 | 210 |
| 479 | Ireland | ireland | — | 2 UNCOMMON | 25.0 | 12 | 27 | 205 |
| 480 | Austria | austria | — | 2 UNCOMMON | 22.0 | 13 | 27 | 200 |
| 481 | Finland | finland | — | 3 RARE | 18.0 | 14 | 27 | 200 |
| 482 | Czech Republic | czech republic | czechia | 3 RARE | 16.0 | 15 | 27 | 190 |
| 483 | Hungary | hungary | — | 3 RARE | 15.0 | 16 | 27 | 190 |
| 484 | Romania | romania | — | 3 RARE | 13.0 | 17 | 27 | 180 |
| 485 | Bulgaria | bulgaria | — | 3 RARE | 11.0 | 18 | 27 | 175 |
| 486 | Croatia | croatia | — | 3 RARE | 9.3 | 19 | 27 | 170 |
| 487 | Lithuania | lithuania | — | 4 DEEP CUT | 6.7 | 20 | 27 | 155 |
| 488 | Estonia | estonia | — | 4 DEEP CUT | 5.6 | 21 | 27 | 155 |
| 489 | Luxembourg | luxembourg | — | 4 DEEP CUT | 4.6 | 22 | 27 | 155 |
| 490 | Slovakia | slovakia | — | 4 DEEP CUT | 3.5 | 23 | 27 | 150 |
| 491 | Slovenia | slovenia | — | 4 DEEP CUT | 2.4 | 24 | 27 | 150 |
| 492 | Latvia | latvia | — | 5 ONE-IN-A-MILLION | 1.5 | 25 | 27 | 150 |
| 493 | Cyprus | cyprus | — | 5 ONE-IN-A-MILLION | 0.9 | 26 | 27 | 150 |
| 494 | Malta | malta | — | 5 ONE-IN-A-MILLION | 0.3 | 27 | 27 | 135 |

#### Q08 · Name any film that won the Academy Award for Best Picture.

Version 8 (v1, `draft`) · 97 answers · 3 aliases · Genre: Pop Culture & Cinema

| ID | Canonical answer | Normalized | Aliases | Rarity tier | Pct | Rank | Total | Sitelinks |
|---|---|---|---|---|---|---|---|---|
| 495 | Casablanca | casablanca | — | 1 COMMON | 90.0 | 1 | 97 | 210 |
| 496 | Gone with the Wind | gone with the wind | — | 1 COMMON | 88.0 | 2 | 97 | 200 |
| 497 | The Godfather | the godfather | — | 1 COMMON | 86.0 | 3 | 97 | 200 |
| 498 | Titanic | titanic | — | 1 COMMON | 84.0 | 4 | 97 | 195 |
| 499 | The Lord of the Rings: The Return of the King | the lord of the rings: the return of the king | return of the king, lotr return of the king | 1 COMMON | 81.0 | 5 | 97 | 180 |
| 500 | The Godfather Part II | the godfather part ii | — | 1 COMMON | 79.0 | 6 | 97 | 175 |
| 501 | Schindler’s List | schindler’s list | — | 1 COMMON | 77.0 | 7 | 97 | 170 |
| 502 | Forrest Gump | forrest gump | — | 1 COMMON | 75.0 | 8 | 97 | 170 |
| 503 | Oppenheimer | oppenheimer | — | 1 COMMON | 73.0 | 9 | 97 | 165 |
| 504 | Gladiator | gladiator | — | 1 COMMON | 71.0 | 10 | 97 | 160 |
| 505 | Lawrence of Arabia | lawrence of arabia | — | 1 COMMON | 69.0 | 11 | 97 | 150 |
| 506 | The Sound of Music | the sound of music | — | 1 COMMON | 67.0 | 12 | 97 | 150 |
| 507 | Rocky | rocky | — | 1 COMMON | 64.0 | 13 | 97 | 150 |
| 508 | The Silence of the Lambs | the silence of the lambs | — | 1 COMMON | 62.0 | 14 | 97 | 150 |
| 509 | One Flew Over the Cuckoo’s Nest | one flew over the cuckoo’s nest | — | 1 COMMON | 60.0 | 15 | 97 | 140 |
| 510 | Braveheart | braveheart | — | 1 COMMON | 58.0 | 16 | 97 | 140 |
| 511 | Parasite | parasite | — | 1 COMMON | 56.0 | 17 | 97 | 140 |
| 512 | Ben-Hur | ben-hur | — | 1 COMMON | 54.0 | 18 | 97 | 135 |
| 513 | All Quiet on the Western Front | all quiet on the western front | — | 1 COMMON | 52.0 | 19 | 97 | 130 |
| 514 | West Side Story | west side story | — | 1 COMMON | 50.0 | 20 | 97 | 130 |
| 515 | The Departed | the departed | — | 1 COMMON | 47.0 | 21 | 97 | 130 |
| 516 | Everything Everywhere All at Once | everything everywhere all at once | eeaao | 1 COMMON | 45.0 | 22 | 97 | 130 |
| 517 | Hamlet | hamlet | — | 2 UNCOMMON | 43.0 | 23 | 97 | 120 |
| 518 | The Bridge on the River Kwai | the bridge on the river kwai | — | 2 UNCOMMON | 42.0 | 24 | 97 | 120 |
| 519 | Annie Hall | annie hall | — | 2 UNCOMMON | 41.0 | 25 | 97 | 120 |
| 520 | Amadeus | amadeus | — | 2 UNCOMMON | 40.0 | 26 | 97 | 120 |
| 521 | Rain Man | rain man | — | 2 UNCOMMON | 39.0 | 27 | 97 | 120 |
| 522 | Unforgiven | unforgiven | — | 2 UNCOMMON | 38.0 | 28 | 97 | 120 |
| 523 | American Beauty | american beauty | — | 2 UNCOMMON | 37.0 | 29 | 97 | 120 |
| 524 | No Country for Old Men | no country for old men | — | 2 UNCOMMON | 36.0 | 30 | 97 | 120 |
| 525 | Slumdog Millionaire | slumdog millionaire | — | 2 UNCOMMON | 35.0 | 31 | 97 | 120 |
| 526 | On the Waterfront | on the waterfront | — | 2 UNCOMMON | 34.0 | 32 | 97 | 115 |
| 527 | My Fair Lady | my fair lady | — | 2 UNCOMMON | 34.0 | 33 | 97 | 115 |
| 528 | Gandhi | gandhi | — | 2 UNCOMMON | 33.0 | 34 | 97 | 115 |
| 529 | A Beautiful Mind | a beautiful mind | — | 2 UNCOMMON | 32.0 | 35 | 97 | 115 |
| 530 | It Happened One Night | it happened one night | — | 2 UNCOMMON | 31.0 | 36 | 97 | 110 |
| 531 | Rebecca | rebecca | — | 2 UNCOMMON | 30.0 | 37 | 97 | 110 |
| 532 | The Sting | the sting | — | 2 UNCOMMON | 29.0 | 38 | 97 | 110 |
| 533 | 12 Years a Slave | 12 years a slave | — | 2 UNCOMMON | 28.0 | 39 | 97 | 110 |
| 534 | The Apartment | the apartment | — | 2 UNCOMMON | 27.0 | 40 | 97 | 105 |
| 535 | The French Connection | the french connection | — | 2 UNCOMMON | 26.0 | 41 | 97 | 105 |
| 536 | Platoon | platoon | — | 2 UNCOMMON | 25.0 | 42 | 97 | 105 |
| 537 | The King’s Speech | the king’s speech | — | 2 UNCOMMON | 24.0 | 43 | 97 | 105 |
| 538 | Argo | argo | — | 2 UNCOMMON | 23.0 | 44 | 97 | 105 |
| 539 | Moonlight | moonlight | — | 2 UNCOMMON | 22.0 | 45 | 97 | 105 |
| 540 | Wings | wings | — | 2 UNCOMMON | 21.0 | 46 | 97 | 100 |
| 541 | All About Eve | all about eve | — | 2 UNCOMMON | 20.0 | 47 | 97 | 100 |
| 542 | Midnight Cowboy | midnight cowboy | — | 3 RARE | 19.0 | 48 | 97 | 100 |
| 543 | The Deer Hunter | the deer hunter | — | 3 RARE | 18.0 | 49 | 97 | 100 |
| 544 | Dances with Wolves | dances with wolves | — | 3 RARE | 18.0 | 50 | 97 | 100 |
| 545 | Spotlight | spotlight | — | 3 RARE | 17.0 | 51 | 97 | 100 |
| 546 | Mutiny on the Bounty | mutiny on the bounty | — | 3 RARE | 17.0 | 52 | 97 | 95 |
| 547 | From Here to Eternity | from here to eternity | — | 3 RARE | 16.0 | 53 | 97 | 95 |
| 548 | Patton | patton | — | 3 RARE | 16.0 | 54 | 97 | 95 |
| 549 | Kramer vs. Kramer | kramer vs. kramer | — | 3 RARE | 15.0 | 55 | 97 | 95 |
| 550 | Million Dollar Baby | million dollar baby | — | 3 RARE | 15.0 | 56 | 97 | 95 |
| 551 | Birdman | birdman | — | 3 RARE | 14.0 | 57 | 97 | 95 |
| 552 | The Shape of Water | the shape of water | — | 3 RARE | 14.0 | 58 | 97 | 95 |
| 553 | Nomadland | nomadland | — | 3 RARE | 13.0 | 59 | 97 | 95 |
| 554 | An American in Paris | an american in paris | — | 3 RARE | 13.0 | 60 | 97 | 90 |
| 555 | In the Heat of the Night | in the heat of the night | — | 3 RARE | 12.0 | 61 | 97 | 90 |
| 556 | Chariots of Fire | chariots of fire | — | 3 RARE | 12.0 | 62 | 97 | 90 |
| 557 | Shakespeare in Love | shakespeare in love | — | 3 RARE | 11.0 | 63 | 97 | 90 |
| 558 | Chicago | chicago | — | 3 RARE | 11.0 | 64 | 97 | 90 |
| 559 | The Hurt Locker | the hurt locker | — | 3 RARE | 10.0 | 65 | 97 | 90 |
| 560 | Green Book | green book | — | 3 RARE | 10.0 | 66 | 97 | 90 |
| 561 | Anora | anora | — | 3 RARE | 9.5 | 67 | 97 | 90 |
| 562 | The Best Years of Our Lives | the best years of our lives | — | 3 RARE | 9.0 | 68 | 97 | 85 |
| 563 | The English Patient | the english patient | — | 3 RARE | 8.5 | 69 | 97 | 85 |
| 564 | The Artist | the artist | — | 3 RARE | 8.1 | 70 | 97 | 85 |
| 565 | CODA | coda | — | 4 DEEP CUT | 6.7 | 71 | 97 | 85 |
| 566 | Grand Hotel | grand hotel | — | 4 DEEP CUT | 6.5 | 72 | 97 | 80 |
| 567 | Around the World in 80 Days | around the world in 80 days | — | 4 DEEP CUT | 6.2 | 73 | 97 | 80 |
| 568 | Out of Africa | out of africa | — | 4 DEEP CUT | 5.9 | 74 | 97 | 80 |
| 569 | The Last Emperor | the last emperor | — | 4 DEEP CUT | 5.6 | 75 | 97 | 80 |
| 570 | Mrs. Miniver | mrs. miniver | — | 4 DEEP CUT | 5.3 | 76 | 97 | 75 |
| 571 | A Man for All Seasons | a man for all seasons | — | 4 DEEP CUT | 5.0 | 77 | 97 | 75 |
| 572 | Oliver! | oliver! | — | 4 DEEP CUT | 4.7 | 78 | 97 | 75 |
| 573 | Crash | crash | — | 4 DEEP CUT | 4.4 | 79 | 97 | 75 |
| 574 | You Can’t Take It with You | you can’t take it with you | — | 4 DEEP CUT | 4.1 | 80 | 97 | 70 |
| 575 | How Green Was My Valley | how green was my valley | — | 4 DEEP CUT | 3.9 | 81 | 97 | 70 |
| 576 | The Lost Weekend | the lost weekend | — | 4 DEEP CUT | 3.6 | 82 | 97 | 70 |
| 577 | All the King’s Men | all the king’s men | — | 4 DEEP CUT | 3.3 | 83 | 97 | 70 |
| 578 | Ordinary People | ordinary people | — | 4 DEEP CUT | 3.0 | 84 | 97 | 70 |
| 579 | Terms of Endearment | terms of endearment | — | 4 DEEP CUT | 2.7 | 85 | 97 | 70 |
| 580 | Driving Miss Daisy | driving miss daisy | — | 4 DEEP CUT | 2.4 | 86 | 97 | 70 |
| 581 | Gentleman’s Agreement | gentleman’s agreement | — | 4 DEEP CUT | 2.1 | 87 | 97 | 65 |
| 582 | The Broadway Melody | the broadway melody | — | 5 ONE-IN-A-MILLION | 1.7 | 88 | 97 | 60 |
| 583 | The Life of Emile Zola | the life of emile zola | — | 5 ONE-IN-A-MILLION | 1.6 | 89 | 97 | 60 |
| 584 | Going My Way | going my way | — | 5 ONE-IN-A-MILLION | 1.4 | 90 | 97 | 60 |
| 585 | Marty | marty | — | 5 ONE-IN-A-MILLION | 1.2 | 91 | 97 | 60 |
| 586 | Gigi | gigi | — | 5 ONE-IN-A-MILLION | 1.1 | 92 | 97 | 60 |
| 587 | Tom Jones | tom jones | — | 5 ONE-IN-A-MILLION | 0.9 | 93 | 97 | 60 |
| 588 | Cavalcade | cavalcade | — | 5 ONE-IN-A-MILLION | 0.8 | 94 | 97 | 55 |
| 589 | The Great Ziegfeld | the great ziegfeld | — | 5 ONE-IN-A-MILLION | 0.6 | 95 | 97 | 55 |
| 590 | The Greatest Show on Earth | the greatest show on earth | — | 5 ONE-IN-A-MILLION | 0.5 | 96 | 97 | 55 |
| 591 | Cimarron | cimarron | — | 5 ONE-IN-A-MILLION | 0.3 | 97 | 97 | 50 |

#### Q09 · Name any feature film produced by Pixar Animation Studios.

Version 9 (v1, `draft`) · 28 answers · 1 aliases · Genre: Pop Culture & Cinema

| ID | Canonical answer | Normalized | Aliases | Rarity tier | Pct | Rank | Total | Sitelinks |
|---|---|---|---|---|---|---|---|---|
| 592 | Toy Story | toy story | — | 1 COMMON | 90.0 | 1 | 28 | 190 |
| 593 | Finding Nemo | finding nemo | — | 1 COMMON | 82.0 | 2 | 28 | 180 |
| 594 | The Incredibles | the incredibles | — | 1 COMMON | 75.0 | 3 | 28 | 175 |
| 595 | WALL-E | wall-e | — | 1 COMMON | 67.0 | 4 | 28 | 175 |
| 596 | Ratatouille | ratatouille | — | 1 COMMON | 60.0 | 5 | 28 | 175 |
| 597 | Monsters, Inc. | monsters, inc. | monsters inc | 1 COMMON | 52.0 | 6 | 28 | 170 |
| 598 | Up | up | — | 2 UNCOMMON | 44.0 | 7 | 28 | 170 |
| 599 | Toy Story 2 | toy story 2 | — | 2 UNCOMMON | 40.0 | 8 | 28 | 165 |
| 600 | Inside Out | inside out | — | 2 UNCOMMON | 37.0 | 9 | 28 | 165 |
| 601 | Toy Story 3 | toy story 3 | — | 2 UNCOMMON | 34.0 | 10 | 28 | 160 |
| 602 | Cars | cars | — | 2 UNCOMMON | 30.0 | 11 | 28 | 160 |
| 603 | Coco | coco | — | 2 UNCOMMON | 27.0 | 12 | 28 | 160 |
| 604 | A Bug’s Life | a bug’s life | — | 2 UNCOMMON | 23.0 | 13 | 28 | 150 |
| 605 | Brave | brave | — | 3 RARE | 19.0 | 14 | 28 | 140 |
| 606 | Finding Dory | finding dory | — | 3 RARE | 17.0 | 15 | 28 | 130 |
| 607 | Incredibles 2 | incredibles 2 | — | 3 RARE | 16.0 | 16 | 28 | 130 |
| 608 | Toy Story 4 | toy story 4 | — | 3 RARE | 14.0 | 17 | 28 | 130 |
| 609 | Monsters University | monsters university | — | 3 RARE | 12.0 | 18 | 28 | 120 |
| 610 | Inside Out 2 | inside out 2 | — | 3 RARE | 10.0 | 19 | 28 | 120 |
| 611 | Soul | soul | — | 3 RARE | 8.7 | 20 | 28 | 120 |
| 612 | Turning Red | turning red | — | 4 DEEP CUT | 6.4 | 21 | 28 | 115 |
| 613 | Luca | luca | — | 4 DEEP CUT | 5.4 | 22 | 28 | 110 |
| 614 | Cars 2 | cars 2 | — | 4 DEEP CUT | 4.4 | 23 | 28 | 110 |
| 615 | Cars 3 | cars 3 | — | 4 DEEP CUT | 3.3 | 24 | 28 | 105 |
| 616 | Onward | onward | — | 4 DEEP CUT | 2.3 | 25 | 28 | 100 |
| 617 | Elemental | elemental | — | 5 ONE-IN-A-MILLION | 1.4 | 26 | 28 | 100 |
| 618 | The Good Dinosaur | the good dinosaur | — | 5 ONE-IN-A-MILLION | 0.9 | 27 | 28 | 95 |
| 619 | Lightyear | lightyear | — | 5 ONE-IN-A-MILLION | 0.3 | 28 | 28 | 95 |

#### Q10 · Name any feature film produced by Studio Ghibli.

Version 10 (v1, `draft`) · 23 answers · 1 aliases · Genre: Pop Culture & Cinema

| ID | Canonical answer | Normalized | Aliases | Rarity tier | Pct | Rank | Total | Sitelinks |
|---|---|---|---|---|---|---|---|---|
| 620 | Spirited Away | spirited away | — | 1 COMMON | 90.0 | 1 | 23 | 190 |
| 621 | My Neighbor Totoro | my neighbor totoro | — | 1 COMMON | 81.0 | 2 | 23 | 180 |
| 622 | Princess Mononoke | princess mononoke | — | 1 COMMON | 71.0 | 3 | 23 | 170 |
| 623 | Howl’s Moving Castle | howl’s moving castle | — | 1 COMMON | 62.0 | 4 | 23 | 165 |
| 624 | Castle in the Sky | castle in the sky | — | 1 COMMON | 53.0 | 5 | 23 | 150 |
| 625 | Nausicaä of the Valley of the Wind | nausicaä of the valley of the wind | nausicaa | 2 UNCOMMON | 43.0 | 6 | 23 | 150 |
| 626 | Kiki’s Delivery Service | kiki’s delivery service | — | 2 UNCOMMON | 39.0 | 7 | 23 | 150 |
| 627 | Grave of the Fireflies | grave of the fireflies | — | 2 UNCOMMON | 35.0 | 8 | 23 | 145 |
| 628 | Ponyo | ponyo | — | 2 UNCOMMON | 31.0 | 9 | 23 | 140 |
| 629 | The Wind Rises | the wind rises | — | 2 UNCOMMON | 27.0 | 10 | 23 | 120 |
| 630 | Porco Rosso | porco rosso | — | 2 UNCOMMON | 22.0 | 11 | 23 | 120 |
| 631 | The Boy and the Heron | the boy and the heron | — | 3 RARE | 18.0 | 12 | 23 | 120 |
| 632 | Whisper of the Heart | whisper of the heart | — | 3 RARE | 16.0 | 13 | 23 | 110 |
| 633 | The Tale of the Princess Kaguya | the tale of the princess kaguya | — | 3 RARE | 14.0 | 14 | 23 | 110 |
| 634 | The Cat Returns | the cat returns | — | 3 RARE | 12.0 | 15 | 23 | 100 |
| 635 | Arrietty | arrietty | — | 3 RARE | 9.8 | 16 | 23 | 100 |
| 636 | Pom Poko | pom poko | — | 4 DEEP CUT | 6.8 | 17 | 23 | 95 |
| 637 | Tales from Earthsea | tales from earthsea | — | 4 DEEP CUT | 5.5 | 18 | 23 | 95 |
| 638 | From Up on Poppy Hill | from up on poppy hill | — | 4 DEEP CUT | 4.3 | 19 | 23 | 95 |
| 639 | When Marnie Was There | when marnie was there | — | 4 DEEP CUT | 3.0 | 20 | 23 | 95 |
| 640 | Only Yesterday | only yesterday | — | 5 ONE-IN-A-MILLION | 1.7 | 21 | 23 | 90 |
| 641 | The Red Turtle | the red turtle | — | 5 ONE-IN-A-MILLION | 1.0 | 22 | 23 | 85 |
| 642 | Earwig and the Witch | earwig and the witch | — | 5 ONE-IN-A-MILLION | 0.3 | 23 | 23 | 70 |

#### Q11 · Name any studio album by The Beatles.

Version 11 (v1, `draft`) · 13 answers · 4 aliases · Genre: Music

| ID | Canonical answer | Normalized | Aliases | Rarity tier | Pct | Rank | Total | Sitelinks |
|---|---|---|---|---|---|---|---|---|
| 643 | Sgt. Pepper’s Lonely Hearts Club Band | sgt. pepper’s lonely hearts club band | sgt pepper, sergeant pepper | 1 COMMON | 90.0 | 1 | 13 | 185 |
| 644 | Abbey Road | abbey road | — | 1 COMMON | 73.0 | 2 | 13 | 185 |
| 645 | Revolver | revolver | — | 1 COMMON | 56.0 | 3 | 13 | 160 |
| 646 | The Beatles | the beatles | the white album, white album | 2 UNCOMMON | 41.0 | 4 | 13 | 160 |
| 647 | Rubber Soul | rubber soul | — | 2 UNCOMMON | 34.0 | 5 | 13 | 150 |
| 648 | Let It Be | let it be | — | 2 UNCOMMON | 26.0 | 6 | 13 | 150 |
| 649 | A Hard Day’s Night | a hard day’s night | — | 3 RARE | 18.0 | 7 | 13 | 140 |
| 650 | Please Please Me | please please me | — | 3 RARE | 14.0 | 8 | 13 | 130 |
| 651 | Help! | help! | — | 3 RARE | 10.0 | 9 | 13 | 130 |
| 652 | Magical Mystery Tour | magical mystery tour | — | 4 DEEP CUT | 6.2 | 10 | 13 | 130 |
| 653 | With the Beatles | with the beatles | — | 4 DEEP CUT | 3.9 | 11 | 13 | 125 |
| 654 | Beatles for Sale | beatles for sale | — | 5 ONE-IN-A-MILLION | 1.6 | 12 | 13 | 120 |
| 655 | Yellow Submarine | yellow submarine | — | 5 ONE-IN-A-MILLION | 0.3 | 13 | 13 | 120 |

#### Q12 · Name any NASA astronaut who walked on the Moon.

Version 12 (v1, `draft`) · 12 answers · 12 aliases · Genre: History & Myth

| ID | Canonical answer | Normalized | Aliases | Rarity tier | Pct | Rank | Total | Sitelinks |
|---|---|---|---|---|---|---|---|---|
| 656 | Neil Armstrong | neil armstrong | armstrong | 1 COMMON | 90.0 | 1 | 12 | 185 |
| 657 | Buzz Aldrin | buzz aldrin | aldrin, edwin aldrin | 1 COMMON | 71.0 | 2 | 12 | 148 |
| 658 | Alan Shepard | alan shepard | shepard | 1 COMMON | 53.0 | 3 | 12 | 104 |
| 659 | John Young | john young | — | 2 UNCOMMON | 39.0 | 4 | 12 | 82 |
| 660 | Eugene Cernan | eugene cernan | gene cernan, cernan | 2 UNCOMMON | 31.0 | 5 | 12 | 78 |
| 661 | Pete Conrad | pete conrad | charles conrad, conrad | 2 UNCOMMON | 22.0 | 6 | 12 | 72 |
| 662 | Harrison Schmitt | harrison schmitt | jack schmitt, schmitt | 3 RARE | 16.0 | 7 | 12 | 68 |
| 663 | David Scott | david scott | — | 3 RARE | 12.0 | 8 | 12 | 65 |
| 664 | Charles Duke | charles duke | charlie duke | 4 DEEP CUT | 6.8 | 9 | 12 | 62 |
| 665 | Alan Bean | alan bean | — | 4 DEEP CUT | 4.3 | 10 | 12 | 60 |
| 666 | James Irwin | james irwin | jim irwin | 5 ONE-IN-A-MILLION | 1.7 | 11 | 12 | 58 |
| 667 | Edgar Mitchell | edgar mitchell | — | 5 ONE-IN-A-MILLION | 0.3 | 12 | 12 | 56 |

#### Q13 · Name any emperor of the Roman Empire (27 BC – AD 476).

Version 13 (v1, `draft`) · 57 answers · 9 aliases · Genre: History & Myth

| ID | Canonical answer | Normalized | Aliases | Rarity tier | Pct | Rank | Total | Sitelinks |
|---|---|---|---|---|---|---|---|---|
| 668 | Augustus | augustus | octavian, gaius octavius | 1 COMMON | 90.0 | 1 | 57 | 190 |
| 669 | Nero | nero | — | 1 COMMON | 86.0 | 2 | 57 | 160 |
| 670 | Constantine the Great | constantine the great | constantine, constantine i | 1 COMMON | 83.0 | 3 | 57 | 160 |
| 671 | Marcus Aurelius | marcus aurelius | aurelius | 1 COMMON | 79.0 | 4 | 57 | 150 |
| 672 | Caligula | caligula | — | 1 COMMON | 75.0 | 5 | 57 | 140 |
| 673 | Trajan | trajan | — | 1 COMMON | 72.0 | 6 | 57 | 140 |
| 674 | Hadrian | hadrian | — | 1 COMMON | 68.0 | 7 | 57 | 140 |
| 675 | Tiberius | tiberius | — | 1 COMMON | 64.0 | 8 | 57 | 120 |
| 676 | Claudius | claudius | — | 1 COMMON | 61.0 | 9 | 57 | 120 |
| 677 | Diocletian | diocletian | — | 1 COMMON | 57.0 | 10 | 57 | 120 |
| 678 | Vespasian | vespasian | — | 1 COMMON | 53.0 | 11 | 57 | 100 |
| 679 | Titus | titus | — | 1 COMMON | 50.0 | 12 | 57 | 95 |
| 680 | Commodus | commodus | — | 1 COMMON | 46.0 | 13 | 57 | 90 |
| 681 | Julian | julian | julian the apostate | 2 UNCOMMON | 43.0 | 14 | 57 | 90 |
| 682 | Theodosius I | theodosius i | theodosius | 2 UNCOMMON | 41.0 | 15 | 57 | 90 |
| 683 | Domitian | domitian | — | 2 UNCOMMON | 40.0 | 16 | 57 | 85 |
| 684 | Septimius Severus | septimius severus | septimius severus | 2 UNCOMMON | 38.0 | 17 | 57 | 85 |
| 685 | Caracalla | caracalla | — | 2 UNCOMMON | 36.0 | 18 | 57 | 85 |
| 686 | Antoninus Pius | antoninus pius | — | 2 UNCOMMON | 35.0 | 19 | 57 | 80 |
| 687 | Severus Alexander | severus alexander | — | 2 UNCOMMON | 33.0 | 20 | 57 | 75 |
| 688 | Aurelian | aurelian | — | 2 UNCOMMON | 31.0 | 21 | 57 | 75 |
| 689 | Galba | galba | — | 2 UNCOMMON | 30.0 | 22 | 57 | 70 |
| 690 | Nerva | nerva | — | 2 UNCOMMON | 28.0 | 23 | 57 | 70 |
| 691 | Elagabalus | elagabalus | — | 2 UNCOMMON | 26.0 | 24 | 57 | 70 |
| 692 | Valerian | valerian | — | 2 UNCOMMON | 25.0 | 25 | 57 | 65 |
| 693 | Gallienus | gallienus | — | 2 UNCOMMON | 23.0 | 26 | 57 | 60 |
| 694 | Romulus Augustulus | romulus augustulus | romulus augustus | 2 UNCOMMON | 21.0 | 27 | 57 | 60 |
| 695 | Otho | otho | — | 3 RARE | 19.0 | 28 | 57 | 55 |
| 696 | Vitellius | vitellius | — | 3 RARE | 18.0 | 29 | 57 | 55 |
| 697 | Maximinus Thrax | maximinus thrax | — | 3 RARE | 17.0 | 30 | 57 | 55 |
| 698 | Gordian III | gordian iii | — | 3 RARE | 16.0 | 31 | 57 | 55 |
| 699 | Philip the Arab | philip the arab | — | 3 RARE | 16.0 | 32 | 57 | 55 |
| 700 | Decius | decius | — | 3 RARE | 15.0 | 33 | 57 | 55 |
| 701 | Maximian | maximian | — | 3 RARE | 14.0 | 34 | 57 | 55 |
| 702 | Constantius Chlorus | constantius chlorus | — | 3 RARE | 13.0 | 35 | 57 | 55 |
| 703 | Galerius | galerius | — | 3 RARE | 12.0 | 36 | 57 | 55 |
| 704 | Valentinian I | valentinian i | — | 3 RARE | 12.0 | 37 | 57 | 55 |
| 705 | Pertinax | pertinax | — | 3 RARE | 11.0 | 38 | 57 | 50 |
| 706 | Geta | geta | — | 3 RARE | 9.9 | 39 | 57 | 50 |
| 707 | Claudius Gothicus | claudius gothicus | — | 3 RARE | 9.1 | 40 | 57 | 50 |
| 708 | Tacitus | tacitus | — | 3 RARE | 8.3 | 41 | 57 | 50 |
| 709 | Probus | probus | — | 4 DEEP CUT | 6.7 | 42 | 57 | 50 |
| 710 | Valens | valens | — | 4 DEEP CUT | 6.2 | 43 | 57 | 50 |
| 711 | Gratian | gratian | — | 4 DEEP CUT | 5.7 | 44 | 57 | 50 |
| 712 | Honorius | honorius | — | 4 DEEP CUT | 5.2 | 45 | 57 | 50 |
| 713 | Didius Julianus | didius julianus | — | 4 DEEP CUT | 4.7 | 46 | 57 | 45 |
| 714 | Macrinus | macrinus | — | 4 DEEP CUT | 4.2 | 47 | 57 | 45 |
| 715 | Constantine II | constantine ii | — | 4 DEEP CUT | 3.7 | 48 | 57 | 45 |
| 716 | Arcadius | arcadius | — | 4 DEEP CUT | 3.2 | 49 | 57 | 45 |
| 717 | Valentinian III | valentinian iii | — | 4 DEEP CUT | 2.7 | 50 | 57 | 45 |
| 718 | Leo I | leo i | — | 4 DEEP CUT | 2.2 | 51 | 57 | 45 |
| 719 | Trebonianus Gallus | trebonianus gallus | — | 5 ONE-IN-A-MILLION | 1.6 | 52 | 57 | 40 |
| 720 | Carus | carus | — | 5 ONE-IN-A-MILLION | 1.4 | 53 | 57 | 40 |
| 721 | Constans | constans | — | 5 ONE-IN-A-MILLION | 1.1 | 54 | 57 | 40 |
| 722 | Jovian | jovian | — | 5 ONE-IN-A-MILLION | 0.8 | 55 | 57 | 40 |
| 723 | Magnentius | magnentius | — | 5 ONE-IN-A-MILLION | 0.6 | 56 | 57 | 35 |
| 724 | Marcian | marcian | — | 5 ONE-IN-A-MILLION | 0.3 | 57 | 57 | 35 |

#### Q14 · Name any programming language.

Version 14 (v1, `draft`) · 45 answers · 10 aliases · Genre: Gaming & Geek

| ID | Canonical answer | Normalized | Aliases | Rarity tier | Pct | Rank | Total | Sitelinks |
|---|---|---|---|---|---|---|---|---|
| 725 | Python | python | — | 1 COMMON | 90.0 | 1 | 45 | 190 |
| 726 | JavaScript | javascript | js | 1 COMMON | 85.0 | 2 | 45 | 185 |
| 727 | Java | java | — | 1 COMMON | 81.0 | 3 | 45 | 180 |
| 728 | C | c | — | 1 COMMON | 76.0 | 4 | 45 | 170 |
| 729 | C++ | c++ | cpp | 1 COMMON | 71.0 | 5 | 45 | 165 |
| 730 | C# | c# | csharp, c sharp | 1 COMMON | 67.0 | 6 | 45 | 160 |
| 731 | PHP | php | — | 1 COMMON | 62.0 | 7 | 45 | 150 |
| 732 | Rust | rust | — | 1 COMMON | 57.0 | 8 | 45 | 150 |
| 733 | Go | go | golang | 1 COMMON | 53.0 | 9 | 45 | 145 |
| 734 | Swift | swift | — | 1 COMMON | 48.0 | 10 | 45 | 140 |
| 735 | TypeScript | typescript | ts | 2 UNCOMMON | 43.0 | 11 | 45 | 140 |
| 736 | Ruby | ruby | — | 2 UNCOMMON | 41.0 | 12 | 45 | 140 |
| 737 | Kotlin | kotlin | — | 2 UNCOMMON | 39.0 | 13 | 45 | 135 |
| 738 | Perl | perl | — | 2 UNCOMMON | 37.0 | 14 | 45 | 130 |
| 739 | Assembly | assembly | asm, assembler | 2 UNCOMMON | 35.0 | 15 | 45 | 130 |
| 740 | Haskell | haskell | — | 2 UNCOMMON | 33.0 | 16 | 45 | 130 |
| 741 | Scala | scala | — | 2 UNCOMMON | 31.0 | 17 | 45 | 125 |
| 742 | Lua | lua | — | 2 UNCOMMON | 29.0 | 18 | 45 | 125 |
| 743 | Lisp | lisp | — | 2 UNCOMMON | 27.0 | 19 | 45 | 125 |
| 744 | Fortran | fortran | — | 2 UNCOMMON | 24.0 | 20 | 45 | 125 |
| 745 | R | r | — | 2 UNCOMMON | 22.0 | 21 | 45 | 120 |
| 746 | MATLAB | matlab | — | 2 UNCOMMON | 20.0 | 22 | 45 | 120 |
| 747 | COBOL | cobol | — | 3 RARE | 18.0 | 23 | 45 | 120 |
| 748 | Pascal | pascal | — | 3 RARE | 17.0 | 24 | 45 | 120 |
| 749 | Objective-C | objective-c | objc | 3 RARE | 16.0 | 25 | 45 | 115 |
| 750 | Visual Basic | visual basic | vb | 3 RARE | 15.0 | 26 | 45 | 115 |
| 751 | Scheme | scheme | — | 3 RARE | 14.0 | 27 | 45 | 110 |
| 752 | Erlang | erlang | — | 3 RARE | 13.0 | 28 | 45 | 110 |
| 753 | Elixir | elixir | — | 3 RARE | 12.0 | 29 | 45 | 110 |
| 754 | Dart | dart | — | 3 RARE | 11.0 | 30 | 45 | 110 |
| 755 | Prolog | prolog | — | 3 RARE | 9.8 | 31 | 45 | 105 |
| 756 | Julia | julia | — | 3 RARE | 8.7 | 32 | 45 | 105 |
| 757 | Clojure | clojure | — | 4 DEEP CUT | 6.8 | 33 | 45 | 100 |
| 758 | F# | f# | — | 4 DEEP CUT | 6.2 | 34 | 45 | 100 |
| 759 | OCaml | ocaml | — | 4 DEEP CUT | 5.5 | 35 | 45 | 95 |
| 760 | Ada | ada | — | 4 DEEP CUT | 4.9 | 36 | 45 | 95 |
| 761 | Groovy | groovy | — | 4 DEEP CUT | 4.3 | 37 | 45 | 90 |
| 762 | Delphi | delphi | — | 4 DEEP CUT | 3.6 | 38 | 45 | 90 |
| 763 | Scratch | scratch | — | 4 DEEP CUT | 3.0 | 39 | 45 | 90 |
| 764 | Zig | zig | — | 4 DEEP CUT | 2.4 | 40 | 45 | 90 |
| 765 | Solidity | solidity | — | 5 ONE-IN-A-MILLION | 1.7 | 41 | 45 | 85 |
| 766 | D | d | — | 5 ONE-IN-A-MILLION | 1.3 | 42 | 45 | 80 |
| 767 | Nim | nim | — | 5 ONE-IN-A-MILLION | 1.0 | 43 | 45 | 80 |
| 768 | Elm | elm | — | 5 ONE-IN-A-MILLION | 0.6 | 44 | 45 | 80 |
| 769 | Crystal | crystal | — | 5 ONE-IN-A-MILLION | 0.3 | 45 | 45 | 75 |

#### Q15 · Name any Star Trek television series.

Version 15 (v1, `draft`) · 11 answers · 24 aliases · Genre: Gaming & Geek

| ID | Canonical answer | Normalized | Aliases | Rarity tier | Pct | Rank | Total | Sitelinks |
|---|---|---|---|---|---|---|---|---|
| 770 | Star Trek: The Original Series | star trek: the original series | the original series, tos, star trek tos | 1 COMMON | 90.0 | 1 | 11 | 185 |
| 771 | Star Trek: The Next Generation | star trek: the next generation | the next generation, tng, next generation | 1 COMMON | 70.0 | 2 | 11 | 175 |
| 772 | Star Trek: Deep Space Nine | star trek: deep space nine | deep space nine, ds9 | 1 COMMON | 49.0 | 3 | 11 | 165 |
| 773 | Star Trek: Voyager | star trek: voyager | voyager, sto voyager | 2 UNCOMMON | 37.0 | 4 | 11 | 160 |
| 774 | Star Trek: Discovery | star trek: discovery | discovery, dis | 2 UNCOMMON | 27.0 | 5 | 11 | 140 |
| 775 | Star Trek: Enterprise | star trek: enterprise | enterprise, ent | 3 RARE | 18.0 | 6 | 11 | 140 |
| 776 | Star Trek: Picard | star trek: picard | picard, pic | 3 RARE | 14.0 | 7 | 11 | 130 |
| 777 | Star Trek: The Animated Series | star trek: the animated series | the animated series, tas | 3 RARE | 8.9 | 8 | 11 | 115 |
| 778 | Star Trek: Lower Decks | star trek: lower decks | lower decks, ld | 4 DEEP CUT | 4.8 | 9 | 11 | 105 |
| 779 | Star Trek: Strange New Worlds | star trek: strange new worlds | strange new worlds, snw | 5 ONE-IN-A-MILLION | 1.8 | 10 | 11 | 100 |
| 780 | Star Trek: Prodigy | star trek: prodigy | prodigy, pro | 5 ONE-IN-A-MILLION | 0.3 | 11 | 11 | 90 |

#### Q16 · Name any country that has won the FIFA Men’s World Cup.

Version 16 (v1, `draft`) · 8 answers · 1 aliases · Genre: Food & Sports

| ID | Canonical answer | Normalized | Aliases | Rarity tier | Pct | Rank | Total | Sitelinks |
|---|---|---|---|---|---|---|---|---|
| 781 | Brazil | brazil | — | 1 COMMON | 90.0 | 1 | 8 | 290 |
| 782 | Germany | germany | west germany | 1 COMMON | 61.0 | 2 | 8 | 285 |
| 783 | Italy | italy | — | 2 UNCOMMON | 38.0 | 3 | 8 | 280 |
| 784 | France | france | — | 2 UNCOMMON | 25.0 | 4 | 8 | 278 |
| 785 | Argentina | argentina | — | 3 RARE | 15.0 | 5 | 8 | 265 |
| 786 | Spain | spain | — | 3 RARE | 8.3 | 6 | 8 | 260 |
| 787 | England | england | — | 4 DEEP CUT | 3.2 | 7 | 8 | 245 |
| 788 | Uruguay | uruguay | — | 5 ONE-IN-A-MILLION | 0.3 | 8 | 8 | 225 |

#### Q17 · Name any city that has hosted the Summer Olympic Games.

Version 17 (v1, `draft`) · 23 answers · 1 aliases · Genre: Food & Sports

| ID | Canonical answer | Normalized | Aliases | Rarity tier | Pct | Rank | Total | Sitelinks |
|---|---|---|---|---|---|---|---|---|
| 789 | London | london | — | 1 COMMON | 90.0 | 1 | 23 | 190 |
| 790 | Paris | paris | — | 1 COMMON | 81.0 | 2 | 23 | 185 |
| 791 | Los Angeles | los angeles | — | 1 COMMON | 71.0 | 3 | 23 | 180 |
| 792 | Athens | athens | — | 1 COMMON | 62.0 | 4 | 23 | 180 |
| 793 | Tokyo | tokyo | — | 1 COMMON | 53.0 | 5 | 23 | 180 |
| 794 | Berlin | berlin | — | 2 UNCOMMON | 43.0 | 6 | 23 | 170 |
| 795 | Rome | rome | — | 2 UNCOMMON | 39.0 | 7 | 23 | 165 |
| 796 | Moscow | moscow | — | 2 UNCOMMON | 35.0 | 8 | 23 | 165 |
| 797 | Beijing | beijing | — | 2 UNCOMMON | 31.0 | 9 | 23 | 165 |
| 798 | Sydney | sydney | — | 2 UNCOMMON | 27.0 | 10 | 23 | 160 |
| 799 | Rio de Janeiro | rio de janeiro | rio | 2 UNCOMMON | 22.0 | 11 | 23 | 160 |
| 800 | Barcelona | barcelona | — | 3 RARE | 18.0 | 12 | 23 | 160 |
| 801 | Seoul | seoul | — | 3 RARE | 16.0 | 13 | 23 | 155 |
| 802 | Munich | munich | — | 3 RARE | 14.0 | 14 | 23 | 155 |
| 803 | Atlanta | atlanta | — | 3 RARE | 12.0 | 15 | 23 | 150 |
| 804 | Montreal | montreal | — | 3 RARE | 9.8 | 16 | 23 | 150 |
| 805 | Mexico City | mexico city | — | 4 DEEP CUT | 6.8 | 17 | 23 | 150 |
| 806 | Melbourne | melbourne | — | 4 DEEP CUT | 5.5 | 18 | 23 | 140 |
| 807 | Amsterdam | amsterdam | — | 4 DEEP CUT | 4.3 | 19 | 23 | 140 |
| 808 | Stockholm | stockholm | — | 4 DEEP CUT | 3.0 | 20 | 23 | 135 |
| 809 | Helsinki | helsinki | — | 5 ONE-IN-A-MILLION | 1.7 | 21 | 23 | 130 |
| 810 | Antwerp | antwerp | — | 5 ONE-IN-A-MILLION | 1.0 | 22 | 23 | 120 |
| 811 | St. Louis | st. louis | — | 5 ONE-IN-A-MILLION | 0.3 | 23 | 23 | 120 |

### C.2 `prototype_questions.json` — 201 entities

#### geo_south_america_01 · Name a country in South America.

Family `Geography` · 13 entities · 0 aliases

| Label | Norm | Aliases | Tier | Rank |
|---|---|---|---|---|
| Brazil | brazil | — | 1 | 1 |
| Argentina | argentina | — | 1 | 2 |
| Colombia | colombia | — | 1 | 3 |
| Peru | peru | — | 1 | 4 |
| Chile | chile | — | 1 | 5 |
| Venezuela | venezuela | — | 2 | 6 |
| Ecuador | ecuador | — | 2 | 7 |
| Bolivia | bolivia | — | 2 | 8 |
| Paraguay | paraguay | — | 3 | 9 |
| Uruguay | uruguay | — | 3 | 10 |
| Guyana | guyana | — | 4 | 11 |
| Suriname | suriname | — | 4 | 12 |
| French Guiana | french guiana | — | 5 | 13 |

#### geo_asia_01 · Name a country in Asia.

Family `Geography` · 14 entities · 4 aliases

| Label | Norm | Aliases | Tier | Rank |
|---|---|---|---|---|
| China | china | prc | 1 | 1 |
| India | india | — | 1 | 2 |
| Japan | japan | — | 1 | 3 |
| Russia | russia | russian federation | 1 | 4 |
| South Korea | south korea | korea | 2 | 5 |
| Indonesia | indonesia | — | 2 | 6 |
| Saudi Arabia | saudi arabia | — | 2 | 7 |
| Thailand | thailand | — | 3 | 8 |
| Vietnam | vietnam | — | 3 | 9 |
| Pakistan | pakistan | — | 3 | 10 |
| Kazakhstan | kazakhstan | — | 4 | 11 |
| Bhutan | bhutan | — | 4 | 12 |
| Timor-Leste | timor-leste | east timor | 5 | 13 |
| Brunei | brunei | — | 5 | 14 |

#### geo_europe_rivers_01 · Name a river in Europe.

Family `Geography` · 14 entities · 1 aliases

| Label | Norm | Aliases | Tier | Rank |
|---|---|---|---|---|
| Danube | danube | — | 1 | 1 |
| Rhine | rhine | — | 1 | 2 |
| Thames | thames | — | 1 | 3 |
| Seine | seine | — | 2 | 4 |
| Volga | volga | — | 2 | 5 |
| Loire | loire | — | 3 | 6 |
| Elbe | elbe | — | 3 | 7 |
| Rhone | rhone | — | 3 | 8 |
| Douro | douro | — | 4 | 9 |
| Tagus | tagus | tejo | 4 | 10 |
| Po | po | — | 4 | 11 |
| Oder | oder | — | 4 | 12 |
| Ural | ural | — | 5 | 13 |
| Dnieper | dnieper | — | 5 | 14 |

#### ent_ghibli_01 · Name a Studio Ghibli film.

Family `Entertainment` · 10 entities · 5 aliases

| Label | Norm | Aliases | Tier | Rank |
|---|---|---|---|---|
| Spirited Away | spirited away | — | 1 | 1 |
| My Neighbor Totoro | my neighbor totoro | totoro | 1 | 2 |
| Princess Mononoke | princess mononoke | mononoke | 1 | 3 |
| Howl's Moving Castle | howl's moving castle | howls moving castle | 2 | 4 |
| Ponyo | ponyo | — | 2 | 5 |
| Castle in the Sky | castle in the sky | laputa | 3 | 6 |
| The Wind Rises | the wind rises | — | 3 | 7 |
| The Tale of the Princess Kaguya | the tale of the princess kaguya | princess kaguya | 4 | 8 |
| Pom Poko | pom poko | — | 5 | 9 |
| Ocean Waves | ocean waves | — | 5 | 10 |

#### ent_best_picture_01 · Name a Best Picture Oscar winner.

Family `Entertainment` · 14 entities · 4 aliases

| Label | Norm | Aliases | Tier | Rank |
|---|---|---|---|---|
| Titanic | titanic | — | 1 | 1 |
| The Godfather | the godfather | godfather | 1 | 2 |
| Oppenheimer | oppenheimer | — | 2 | 3 |
| Parasite | parasite | — | 2 | 4 |
| The Lord of the Rings: The Return of the King | the lord of the rings: the return of the king | return of the king, lotr return of the king | 2 | 5 |
| Forrest Gump | forrest gump | — | 2 | 6 |
| Gladiator | gladiator | — | 3 | 7 |
| Moonlight | moonlight | — | 3 | 8 |
| Ben-Hur | ben-hur | — | 4 | 9 |
| The Hurt Locker | the hurt locker | hurt locker | 4 | 10 |
| Nomadland | nomadland | — | 4 | 11 |
| Wings | wings | — | 5 | 12 |
| Cimarron | cimarron | — | 5 | 13 |
| The Broadway Melody | the broadway melody | — | 5 | 14 |

#### sci_elements_01 · Name a chemical element.

Family `Science` · 14 entities · 15 aliases

| Label | Norm | Aliases | Tier | Rank |
|---|---|---|---|---|
| Hydrogen | hydrogen | h | 1 | 1 |
| Oxygen | oxygen | o | 1 | 2 |
| Carbon | carbon | c | 1 | 3 |
| Gold | gold | au | 1 | 4 |
| Iron | iron | fe | 1 | 5 |
| Uranium | uranium | u | 2 | 6 |
| Helium | helium | he | 2 | 7 |
| Neon | neon | ne | 2 | 8 |
| Titanium | titanium | ti | 3 | 9 |
| Tungsten | tungsten | w, wolfram | 3 | 10 |
| Plutonium | plutonium | pu | 3 | 11 |
| Americium | americium | am | 4 | 12 |
| Berkelium | berkelium | bk | 5 | 13 |
| Oganesson | oganesson | og | 5 | 14 |

#### sci_moons_jupiter_01 · Name a moon of Jupiter.

Family `Science` · 7 entities · 0 aliases

| Label | Norm | Aliases | Tier | Rank |
|---|---|---|---|---|
| Io | io | — | 1 | 1 |
| Europa | europa | — | 1 | 2 |
| Ganymede | ganymede | — | 1 | 3 |
| Callisto | callisto | — | 1 | 4 |
| Amalthea | amalthea | — | 3 | 5 |
| Himalia | himalia | — | 4 | 6 |
| Pasiphae | pasiphae | — | 5 | 7 |

#### sci_planets_01 · Name a planet in our Solar System.

Family `Science` · 8 entities · 0 aliases

| Label | Norm | Aliases | Tier | Rank |
|---|---|---|---|---|
| Earth | earth | — | 1 | 1 |
| Mars | mars | — | 1 | 2 |
| Jupiter | jupiter | — | 1 | 3 |
| Saturn | saturn | — | 1 | 4 |
| Venus | venus | — | 1 | 5 |
| Mercury | mercury | — | 1 | 6 |
| Uranus | uranus | — | 2 | 7 |
| Neptune | neptune | — | 2 | 8 |

#### food_pasta_01 · Name a pasta dish.

Family `Food` · 13 entities · 9 aliases

| Label | Norm | Aliases | Tier | Rank |
|---|---|---|---|---|
| Spaghetti | spaghetti | spaghetti bolognese, spaghetti and meatballs | 1 | 1 |
| Lasagna | lasagna | lasagne | 1 | 2 |
| Macaroni and Cheese | macaroni and cheese | mac and cheese, mac & cheese | 1 | 3 |
| Carbonara | carbonara | — | 2 | 4 |
| Fettuccine Alfredo | fettuccine alfredo | alfredo | 2 | 5 |
| Penne | penne | penne alla vodka | 3 | 6 |
| Ravioli | ravioli | — | 3 | 7 |
| Gnocchi | gnocchi | — | 3 | 8 |
| Linguine | linguine | linguini | 4 | 9 |
| Rigatoni | rigatoni | — | 4 | 10 |
| Puttanesca | puttanesca | — | 4 | 11 |
| Cacio e Pepe | cacio e pepe | — | 5 | 12 |
| Arrabbiata | arrabbiata | penne arrabbiata | 5 | 13 |

#### food_cheese_01 · Name a type of cheese.

Family `Food` · 16 entities · 3 aliases

| Label | Norm | Aliases | Tier | Rank |
|---|---|---|---|---|
| Cheddar | cheddar | — | 1 | 1 |
| Mozzarella | mozzarella | — | 1 | 2 |
| Parmesan | parmesan | parmigiano reggiano | 1 | 3 |
| Brie | brie | — | 2 | 4 |
| Feta | feta | — | 2 | 5 |
| Gouda | gouda | — | 2 | 6 |
| Swiss | swiss | swiss cheese | 2 | 7 |
| Blue Cheese | blue cheese | bleu cheese | 3 | 8 |
| Camembert | camembert | — | 3 | 9 |
| Gorgonzola | gorgonzola | — | 3 | 10 |
| Stilton | stilton | — | 4 | 11 |
| Manchego | manchego | — | 4 | 12 |
| Halloumi | halloumi | — | 4 | 13 |
| Roquefort | roquefort | — | 4 | 14 |
| Limburger | limburger | — | 5 | 15 |
| Vieux Boulogne | vieux boulogne | — | 5 | 16 |

#### hist_roman_emperors_01 · Name a Roman emperor.

Family `History` · 12 entities · 3 aliases

| Label | Norm | Aliases | Tier | Rank |
|---|---|---|---|---|
| Augustus | augustus | octavian | 1 | 1 |
| Nero | nero | — | 1 | 2 |
| Julius Caesar | julius caesar | caesar | 1 | 3 |
| Constantine | constantine | constantine the great | 2 | 4 |
| Marcus Aurelius | marcus aurelius | — | 2 | 5 |
| Caligula | caligula | — | 2 | 6 |
| Hadrian | hadrian | — | 3 | 7 |
| Trajan | trajan | — | 3 | 8 |
| Diocletian | diocletian | — | 4 | 9 |
| Vespasian | vespasian | — | 4 | 10 |
| Antoninus Pius | antoninus pius | — | 5 | 11 |
| Didius Julianus | didius julianus | — | 5 | 12 |

#### hist_us_presidents_01 · Name a US President.

Family `History` · 16 entities · 18 aliases

| Label | Norm | Aliases | Tier | Rank |
|---|---|---|---|---|
| George Washington | george washington | washington | 1 | 1 |
| Abraham Lincoln | abraham lincoln | lincoln | 1 | 2 |
| Thomas Jefferson | thomas jefferson | jefferson | 1 | 3 |
| Franklin D. Roosevelt | franklin d. roosevelt | fdr, roosevelt | 1 | 4 |
| John F. Kennedy | john f. kennedy | jfk, kennedy | 1 | 5 |
| Barack Obama | barack obama | obama | 1 | 6 |
| Ronald Reagan | ronald reagan | reagan | 2 | 7 |
| Donald Trump | donald trump | trump | 2 | 8 |
| Joe Biden | joe biden | biden | 2 | 9 |
| Richard Nixon | richard nixon | nixon | 2 | 10 |
| Jimmy Carter | jimmy carter | carter | 3 | 11 |
| John Adams | john adams | adams | 3 | 12 |
| Andrew Jackson | andrew jackson | jackson | 3 | 13 |
| Ulysses S. Grant | ulysses s. grant | grant | 3 | 14 |
| Chester A. Arthur | chester a. arthur | arthur | 5 | 15 |
| Millard Fillmore | millard fillmore | fillmore | 5 | 16 |

#### sports_olympic_cities_01 · Name a Summer Olympics host city.

Family `Sports` · 17 entities · 3 aliases

| Label | Norm | Aliases | Tier | Rank |
|---|---|---|---|---|
| Paris | paris | — | 1 | 1 |
| London | london | — | 1 | 2 |
| Tokyo | tokyo | — | 1 | 3 |
| Los Angeles | los angeles | la | 1 | 4 |
| Athens | athens | — | 1 | 5 |
| Rio de Janeiro | rio de janeiro | rio | 2 | 6 |
| Beijing | beijing | — | 2 | 7 |
| Sydney | sydney | — | 2 | 8 |
| Rome | rome | — | 3 | 9 |
| Berlin | berlin | — | 3 | 10 |
| Moscow | moscow | — | 3 | 11 |
| Seoul | seoul | — | 4 | 12 |
| Barcelona | barcelona | — | 4 | 13 |
| Atlanta | atlanta | — | 4 | 14 |
| St. Louis | st. louis | saint louis | 5 | 15 |
| Antwerp | antwerp | — | 5 | 16 |
| Helsinki | helsinki | — | 5 | 17 |

#### sports_ball_01 · Name a sport played with a ball.

Family `Sports` · 16 entities · 4 aliases

| Label | Norm | Aliases | Tier | Rank |
|---|---|---|---|---|
| Soccer | soccer | football, association football | 1 | 1 |
| Basketball | basketball | — | 1 | 2 |
| Baseball | baseball | — | 1 | 3 |
| Tennis | tennis | — | 1 | 4 |
| Golf | golf | — | 2 | 5 |
| Volleyball | volleyball | — | 2 | 6 |
| Cricket | cricket | — | 2 | 7 |
| Rugby | rugby | — | 3 | 8 |
| Bowling | bowling | — | 3 | 9 |
| Table Tennis | table tennis | ping pong | 3 | 10 |
| Lacrosse | lacrosse | — | 4 | 11 |
| Handball | handball | — | 4 | 12 |
| Squash | squash | — | 4 | 13 |
| Polo | polo | — | 5 | 14 |
| Jai Alai | jai alai | — | 5 | 15 |
| Basque Pelota | basque pelota | pelota | 5 | 16 |

#### animal_big_cats_01 · Name a big cat.

Family `Animals` · 9 entities · 2 aliases

| Label | Norm | Aliases | Tier | Rank |
|---|---|---|---|---|
| Lion | lion | — | 1 | 1 |
| Tiger | tiger | — | 1 | 2 |
| Leopard | leopard | — | 2 | 3 |
| Cheetah | cheetah | — | 2 | 4 |
| Jaguar | jaguar | — | 2 | 5 |
| Cougar | cougar | puma, mountain lion | 3 | 6 |
| Snow Leopard | snow leopard | — | 3 | 7 |
| Clouded Leopard | clouded leopard | — | 5 | 8 |
| Sunda Clouded Leopard | sunda clouded leopard | — | 5 | 9 |

#### animal_sharks_01 · Name a type of shark.

Family `Animals` · 8 entities · 3 aliases

| Label | Norm | Aliases | Tier | Rank |
|---|---|---|---|---|
| Great White Shark | great white shark | great white | 1 | 1 |
| Hammerhead Shark | hammerhead shark | hammerhead | 2 | 2 |
| Tiger Shark | tiger shark | — | 2 | 3 |
| Whale Shark | whale shark | — | 2 | 4 |
| Bull Shark | bull shark | — | 3 | 5 |
| Mako Shark | mako shark | mako | 4 | 6 |
| Goblin Shark | goblin shark | — | 5 | 7 |
| Megamouth Shark | megamouth shark | — | 5 | 8 |

### C.3 `prompts.json` — 118 entities

#### elements · Name a chemical element.

118 entities · 122 aliases

| Label | Norm | Aliases | Rank |
|---|---|---|---|
| Hydrogen | hydrogen | h | 1 |
| Helium | helium | he | 2 |
| Lithium | lithium | li | 3 |
| Beryllium | beryllium | be | 4 |
| Boron | boron | b | 5 |
| Carbon | carbon | c | 6 |
| Nitrogen | nitrogen | n | 7 |
| Oxygen | oxygen | o | 8 |
| Fluorine | fluorine | f | 9 |
| Neon | neon | ne | 10 |
| Sodium | sodium | na | 11 |
| Magnesium | magnesium | mg | 12 |
| Aluminium | aluminium | al, aluminum | 13 |
| Silicon | silicon | si | 14 |
| Phosphorus | phosphorus | p | 15 |
| Sulfur | sulfur | s, sulphur | 16 |
| Chlorine | chlorine | cl | 17 |
| Argon | argon | ar | 18 |
| Potassium | potassium | k | 19 |
| Calcium | calcium | ca | 20 |
| Scandium | scandium | sc | 21 |
| Titanium | titanium | ti | 22 |
| Vanadium | vanadium | v | 23 |
| Chromium | chromium | cr | 24 |
| Manganese | manganese | mn | 25 |
| Iron | iron | fe | 26 |
| Cobalt | cobalt | co | 27 |
| Nickel | nickel | ni | 28 |
| Copper | copper | cu | 29 |
| Zinc | zinc | zn | 30 |
| Gallium | gallium | ga | 31 |
| Germanium | germanium | ge | 32 |
| Arsenic | arsenic | as | 33 |
| Selenium | selenium | se | 34 |
| Bromine | bromine | br | 35 |
| Krypton | krypton | kr | 36 |
| Rubidium | rubidium | rb | 37 |
| Strontium | strontium | sr | 38 |
| Yttrium | yttrium | y | 39 |
| Zirconium | zirconium | zr | 40 |
| Niobium | niobium | nb | 41 |
| Molybdenum | molybdenum | mo | 42 |
| Technetium | technetium | tc | 43 |
| Ruthenium | ruthenium | ru | 44 |
| Rhodium | rhodium | rh | 45 |
| Palladium | palladium | pd | 46 |
| Silver | silver | ag | 47 |
| Cadmium | cadmium | cd | 48 |
| Indium | indium | in | 49 |
| Tin | tin | sn | 50 |
| Antimony | antimony | sb | 51 |
| Tellurium | tellurium | te | 52 |
| Iodine | iodine | i | 53 |
| Xenon | xenon | xe | 54 |
| Caesium | caesium | cs, cesium | 55 |
| Barium | barium | ba | 56 |
| Lanthanum | lanthanum | la | 57 |
| Cerium | cerium | ce | 58 |
| Praseodymium | praseodymium | pr | 59 |
| Neodymium | neodymium | nd | 60 |
| Promethium | promethium | pm | 61 |
| Samarium | samarium | sm | 62 |
| Europium | europium | eu | 63 |
| Gadolinium | gadolinium | gd | 64 |
| Terbium | terbium | tb | 65 |
| Dysprosium | dysprosium | dy | 66 |
| Holmium | holmium | ho | 67 |
| Erbium | erbium | er | 68 |
| Thulium | thulium | tm | 69 |
| Ytterbium | ytterbium | yb | 70 |
| Lutetium | lutetium | lu | 71 |
| Hafnium | hafnium | hf | 72 |
| Tantalum | tantalum | ta | 73 |
| Tungsten | tungsten | w, wolfram | 74 |
| Rhenium | rhenium | re | 75 |
| Osmium | osmium | os | 76 |
| Iridium | iridium | ir | 77 |
| Platinum | platinum | pt | 78 |
| Gold | gold | au | 79 |
| Mercury | mercury | hg | 80 |
| Thallium | thallium | tl | 81 |
| Lead | lead | pb | 82 |
| Bismuth | bismuth | bi | 83 |
| Polonium | polonium | po | 84 |
| Astatine | astatine | at | 85 |
| Radon | radon | rn | 86 |
| Francium | francium | fr | 87 |
| Radium | radium | ra | 88 |
| Actinium | actinium | ac | 89 |
| Thorium | thorium | th | 90 |
| Protactinium | protactinium | pa | 91 |
| Uranium | uranium | u | 92 |
| Neptunium | neptunium | np | 93 |
| Plutonium | plutonium | pu | 94 |
| Americium | americium | am | 95 |
| Curium | curium | cm | 96 |
| Berkelium | berkelium | bk | 97 |
| Californium | californium | cf | 98 |
| Einsteinium | einsteinium | es | 99 |
| Fermium | fermium | fm | 100 |
| Mendelevium | mendelevium | md | 101 |
| Nobelium | nobelium | no | 102 |
| Lawrencium | lawrencium | lr | 103 |
| Rutherfordium | rutherfordium | rf | 104 |
| Dubnium | dubnium | db | 105 |
| Seaborgium | seaborgium | sg | 106 |
| Bohrium | bohrium | bh | 107 |
| Hassium | hassium | hs | 108 |
| Meitnerium | meitnerium | mt | 109 |
| Darmstadtium | darmstadtium | ds | 110 |
| Roentgenium | roentgenium | rg | 111 |
| Copernicium | copernicium | cn | 112 |
| Nihonium | nihonium | nh | 113 |
| Flerovium | flerovium | fl | 114 |
| Moscovium | moscovium | mc | 115 |
| Livermorium | livermorium | lv | 116 |
| Tennessine | tennessine | ts | 117 |
| Oganesson | oganesson | og | 118 |

### C.4 VOYAGER JavaScript banks — 812 entities

Entity tuples are expanded as `[label, sitelinks, aliases]`; the default sitelinks value is 1 when omitted. Duplicate rows are preserved here exactly as they appear in the source (notably `Niels Bohr` twice in `nobel-physics`).

#### sciencePrompts

**`elements` · Name any chemical element.**

Genre `Science & Nature` · 118 entities · 46 aliases

| Label | Sitelinks | Aliases |
|---|---|---|
| Hydrogen | 208 | h |
| Helium | 195 | he |
| Lithium | 145 | — |
| Beryllium | 138 | — |
| Boron | 135 | — |
| Carbon | 205 | c |
| Nitrogen | 192 | n |
| Oxygen | 215 | o |
| Fluorine | 140 | — |
| Neon | 175 | ne |
| Sodium | 158 | na |
| Magnesium | 152 | mg |
| Aluminium | 160 | aluminum, al |
| Silicon | 170 | si |
| Phosphorus | 142 | p |
| Sulfur | 165 | sulphur, s |
| Chlorine | 160 | cl |
| Argon | 158 | ar |
| Potassium | 155 | k |
| Calcium | 156 | ca |
| Scandium | 98 | — |
| Titanium | 168 | ti |
| Vanadium | 100 | — |
| Chromium | 145 | cr |
| Manganese | 140 | mn |
| Iron | 204 | fe |
| Cobalt | 148 | — |
| Nickel | 150 | ni |
| Copper | 190 | cu |
| Zinc | 148 | zn |
| Gallium | 102 | — |
| Germanium | 100 | — |
| Arsenic | 110 | — |
| Selenium | 105 | — |
| Bromine | 138 | — |
| Krypton | 152 | kr |
| Rubidium | 100 | — |
| Strontium | 100 | — |
| Yttrium | 96 | — |
| Zirconium | 100 | — |
| Niobium | 98 | — |
| Molybdenum | 102 | mo |
| Technetium | 100 | — |
| Ruthenium | 100 | — |
| Rhodium | 105 | — |
| Palladium | 110 | — |
| Silver | 198 | ag |
| Cadmium | 105 | — |
| Indium | 100 | — |
| Tin | 148 | sn |
| Antimony | 100 | — |
| Tellurium | 98 | — |
| Iodine | 145 | i |
| Xenon | 150 | xe |
| Caesium | 105 | cesium |
| Barium | 105 | — |
| Lanthanum | 105 | — |
| Cerium | 105 | — |
| Praseodymium | 98 | — |
| Neodymium | 100 | — |
| Promethium | 95 | — |
| Samarium | 96 | — |
| Europium | 95 | — |
| Gadolinium | 98 | gd |
| Terbium | 92 | — |
| Dysprosium | 92 | — |
| Holmium | 88 | — |
| Erbium | 88 | — |
| Thulium | 86 | — |
| Ytterbium | 90 | yb |
| Lutetium | 88 | — |
| Hafnium | 92 | — |
| Tantalum | 90 | — |
| Tungsten | 146 | wolfram, w |
| Rhenium | 88 | — |
| Osmium | 90 | os |
| Iridium | 92 | ir |
| Platinum | 172 | pt |
| Gold | 210 | au |
| Mercury | 185 | hg |
| Thallium | 94 | — |
| Lead | 150 | pb |
| Bismuth | 138 | — |
| Polonium | 128 | — |
| Astatine | 98 | — |
| Radon | 130 | rn |
| Francium | 105 | — |
| Radium | 132 | — |
| Actinium | 100 | — |
| Thorium | 130 | — |
| Protactinium | 95 | — |
| Uranium | 182 | u |
| Neptunium | 120 | — |
| Plutonium | 162 | pu |
| Americium | 122 | — |
| Curium | 115 | — |
| Berkelium | 100 | — |
| Californium | 118 | — |
| Einsteinium | 112 | — |
| Fermium | 108 | — |
| Mendelevium | 105 | — |
| Nobelium | 102 | — |
| Lawrencium | 100 | — |
| Rutherfordium | 96 | — |
| Dubnium | 94 | — |
| Seaborgium | 95 | — |
| Bohrium | 92 | — |
| Hassium | 90 | — |
| Meitnerium | 88 | — |
| Darmstadtium | 86 | — |
| Roentgenium | 84 | — |
| Copernicium | 86 | — |
| Nihonium | 82 | — |
| Flerovium | 84 | — |
| Moscovium | 80 | — |
| Livermorium | 80 | — |
| Tennessine | 78 | — |
| Oganesson | 88 | og |

**`solar-moons` · Name any moon in the Solar System (excluding Earth’s Moon).**

Genre `Science & Nature` · 32 entities · 0 aliases

| Label | Sitelinks | Aliases |
|---|---|---|
| Titan | 145 | — |
| Europa | 138 | — |
| Io | 132 | — |
| Ganymede | 130 | — |
| Callisto | 122 | — |
| Phobos | 118 | — |
| Deimos | 112 | — |
| Enceladus | 108 | — |
| Triton | 105 | — |
| Charon | 98 | — |
| Mimas | 86 | — |
| Iapetus | 82 | — |
| Rhea | 78 | — |
| Titania | 74 | — |
| Oberon | 72 | — |
| Miranda | 70 | — |
| Ariel | 68 | — |
| Umbriel | 66 | — |
| Dione | 65 | — |
| Tethys | 64 | — |
| Hyperion | 60 | — |
| Phoebe | 58 | — |
| Amalthea | 52 | — |
| Nereid | 48 | — |
| Proteus | 44 | — |
| Nix | 42 | — |
| Hydra | 41 | — |
| Pan | 38 | — |
| Daphnis | 32 | — |
| Methone | 25 | — |
| Despina | 22 | — |
| Puck | 20 | — |

**`nobel-physics` · Name any Nobel laureate in Physics.**

Genre `Science & Nature` · 53 entities · 36 aliases

| Label | Sitelinks | Aliases |
|---|---|---|
| Albert Einstein | 220 | einstein |
| Marie Curie | 210 | curie |
| Niels Bohr | 180 | bohr |
| Werner Heisenberg | 170 | heisenberg |
| Erwin Schrödinger | 165 | schrodinger, schrödinger |
| Max Planck | 160 | planck |
| Richard Feynman | 158 | feynman |
| Enrico Fermi | 165 | fermi |
| Wilhelm Röntgen | 150 | roentgen, röntgen |
| Paul Dirac | 150 | dirac |
| J. J. Thomson | 140 | thomson |
| Pierre Curie | 140 | — |
| Louis de Broglie | 140 | de broglie, broglie |
| Wolfgang Pauli | 140 | pauli |
| Chandrasekhar | 130 | subrahmanyan chandrasekhar |
| Hans Bethe | 130 | bethe |
| Steven Weinberg | 130 | weinberg |
| Abdus Salam | 110 | — |
| Sheldon Glashow | 110 | — |
| Julian Schwinger | 110 | — |
| Sin-Itiro Tomonaga | 100 | — |
| Hideki Yukawa | 110 | yukawa |
| Max Born | 120 | born |
| Niels Bohr | 180 | — |
| Hendrik Lorentz | 120 | lorentz |
| Pieter Zeeman | 100 | — |
| Henri Becquerel | 120 | becquerel |
| Albert Michelson | 120 | — |
| Charles Glover Barkla | 90 | — |
| James Franck | 100 | — |
| Gustav Hertz | 120 | hertz |
| C. V. Raman | 100 | raman |
| Arthur Compton | 120 | compton |
| C. T. R. Wilson | 110 | — |
| Ernest Lawrence | 120 | lawrence |
| Lev Landau | 120 | landau |
| John Bardeen | 120 | bardeen |
| Murray Gell-Mann | 120 | gell-mann |
| Chen-Ning Yang | 110 | yang |
| Tsung-Dao Lee | 105 | lee |
| Arno Penzias | 100 | — |
| Robert Woodrow Wilson | 100 | — |
| Peter Higgs | 120 | higgs |
| François Englert | 100 | englert |
| Roger Penrose | 110 | penrose |
| Kip Thorne | 100 | thorne |
| Barry Barish | 90 | — |
| Rainer Weiss | 90 | — |
| Anton Zeilinger | 90 | — |
| Alain Aspect | 80 | — |
| John Clauser | 80 | — |
| Andre Geim | 90 | — |
| Konstantin Novoselov | 80 | — |

**`exoplanets` · Name any confirmed exoplanet.**

Genre `Science & Nature` · 18 entities · 6 aliases

| Label | Sitelinks | Aliases |
|---|---|---|
| Proxima Centauri b | 90 | proxima b |
| TRAPPIST-1e | 85 | trappist-1 e |
| TRAPPIST-1d | 80 | — |
| TRAPPIST-1f | 78 | — |
| TRAPPIST-1g | 78 | — |
| Kepler-186f | 95 | — |
| Kepler-452b | 100 | earth 2.0 |
| 51 Pegasi b | 85 | dimidium |
| HD 209458 b | 80 | osiris |
| Gliese 581g | 75 | — |
| WASP-12b | 70 | — |
| 55 Cancri e | 80 | — |
| Kepler-22b | 85 | — |
| TOI-700 d | 60 | — |
| K2-18b | 75 | — |
| GJ 1214 b | 70 | — |
| PSR B1257+12 b | 60 | poltergeist |
| Kepler-16b | 65 | — |

#### geographyPrompts

**`countries` · Name any country in the world.**

Genre `Geography` · 197 entities · 32 aliases

| Label | Sitelinks | Aliases |
|---|---|---|
| Afghanistan | 190 | — |
| Albania | 150 | — |
| Algeria | 180 | — |
| Andorra | 110 | — |
| Angola | 160 | — |
| Antigua and Barbuda | 90 | — |
| Argentina | 230 | — |
| Armenia | 155 | — |
| Australia | 265 | — |
| Austria | 200 | — |
| Azerbaijan | 175 | — |
| Bahamas | 130 | the bahamas |
| Bahrain | 130 | — |
| Bangladesh | 200 | — |
| Barbados | 120 | — |
| Belarus | 170 | — |
| Belgium | 220 | — |
| Belize | 120 | — |
| Benin | 130 | — |
| Bhutan | 140 | — |
| Bolivia | 165 | — |
| Bosnia and Herzegovina | 160 | bosnia |
| Botswana | 140 | — |
| Brazil | 280 | — |
| Brunei | 130 | — |
| Bulgaria | 175 | — |
| Burkina Faso | 130 | — |
| Burundi | 120 | — |
| Cabo Verde | 110 | cape verde |
| Cambodia | 165 | — |
| Cameroon | 150 | — |
| Canada | 275 | — |
| Central African Republic | 125 | — |
| Chad | 125 | — |
| Chile | 200 | — |
| China | 290 | — |
| Colombia | 210 | — |
| Comoros | 95 | — |
| Congo | 140 | republic of the congo, congo brazzaville |
| Costa Rica | 150 | — |
| Croatia | 170 | — |
| Cuba | 190 | — |
| Cyprus | 150 | — |
| Czech Republic | 190 | czechia |
| Denmark | 210 | — |
| Djibouti | 105 | — |
| Dominica | 95 | — |
| Dominican Republic | 140 | — |
| DR Congo | 175 | drc, dr congo, democratic republic of the congo, zaire |
| Ecuador | 160 | — |
| Egypt | 220 | — |
| El Salvador | 135 | — |
| Equatorial Guinea | 110 | — |
| Eritrea | 120 | — |
| Estonia | 155 | — |
| Eswatini | 110 | swaziland |
| Ethiopia | 185 | — |
| Fiji | 130 | — |
| Finland | 200 | — |
| France | 285 | — |
| Gabon | 120 | — |
| Gambia | 110 | — |
| Georgia | 165 | — |
| Germany | 285 | — |
| Ghana | 175 | — |
| Greece | 220 | — |
| Grenada | 95 | — |
| Guatemala | 145 | — |
| Guinea | 120 | — |
| Guinea-Bissau | 95 | — |
| Guyana | 120 | — |
| Haiti | 140 | — |
| Honduras | 130 | — |
| Hungary | 190 | — |
| Iceland | 175 | — |
| India | 290 | — |
| Indonesia | 240 | — |
| Iran | 220 | — |
| Iraq | 190 | — |
| Ireland | 205 | — |
| Israel | 215 | — |
| Italy | 275 | — |
| Ivory Coast | 150 | cote divoire, côte divoire |
| Jamaica | 140 | — |
| Japan | 280 | — |
| Jordan | 160 | — |
| Kazakhstan | 175 | — |
| Kenya | 175 | — |
| Kiribati | 85 | — |
| Kosovo | 140 | — |
| Kuwait | 140 | — |
| Kyrgyzstan | 135 | — |
| Laos | 140 | — |
| Latvia | 150 | — |
| Lebanon | 155 | — |
| Lesotho | 100 | — |
| Liberia | 115 | — |
| Libya | 145 | — |
| Liechtenstein | 105 | — |
| Lithuania | 155 | — |
| Luxembourg | 155 | — |
| Madagascar | 150 | — |
| Malawi | 120 | — |
| Malaysia | 195 | — |
| Maldives | 130 | — |
| Mali | 125 | — |
| Malta | 135 | — |
| Marshall Islands | 95 | — |
| Mauritania | 105 | — |
| Mauritius | 130 | — |
| Mexico | 265 | — |
| Micronesia | 90 | — |
| Moldova | 130 | — |
| Monaco | 120 | — |
| Mongolia | 150 | — |
| Montenegro | 130 | — |
| Morocco | 200 | — |
| Mozambique | 150 | — |
| Myanmar | 175 | burma |
| Namibia | 140 | — |
| Nauru | 70 | — |
| Nepal | 160 | — |
| Netherlands | 235 | holland |
| New Zealand | 220 | — |
| Nicaragua | 125 | — |
| Niger | 120 | — |
| Nigeria | 200 | — |
| North Korea | 190 | — |
| North Macedonia | 130 | macedonia |
| Norway | 210 | — |
| Oman | 145 | — |
| Pakistan | 210 | — |
| Palau | 85 | — |
| Palestine | 165 | — |
| Panama | 140 | — |
| Papua New Guinea | 130 | — |
| Paraguay | 140 | — |
| Peru | 185 | — |
| Philippines | 205 | — |
| Poland | 215 | — |
| Portugal | 210 | — |
| Qatar | 145 | — |
| Romania | 180 | — |
| Russia | 285 | — |
| Rwanda | 135 | — |
| Saint Kitts and Nevis | 90 | — |
| Saint Lucia | 90 | — |
| Saint Vincent and the Grenadines | 90 | — |
| Samoa | 95 | — |
| San Marino | 100 | — |
| Sao Tome and Principe | 85 | são tomé and príncipe, sao tome |
| Saudi Arabia | 205 | — |
| Senegal | 140 | — |
| Serbia | 170 | — |
| Seychelles | 105 | — |
| Sierra Leone | 110 | — |
| Singapore | 195 | — |
| Slovakia | 150 | — |
| Slovenia | 150 | — |
| Solomon Islands | 100 | — |
| Somalia | 150 | — |
| South Africa | 230 | — |
| South Korea | 230 | — |
| South Sudan | 130 | — |
| Spain | 265 | — |
| Sri Lanka | 175 | — |
| Sudan | 165 | — |
| Suriname | 110 | — |
| Sweden | 225 | — |
| Switzerland | 230 | — |
| Syria | 170 | — |
| Taiwan | 210 | — |
| Tajikistan | 130 | — |
| Tanzania | 165 | — |
| Thailand | 205 | — |
| Timor-Leste | 110 | east timor |
| Togo | 105 | — |
| Tonga | 95 | — |
| Trinidad and Tobago | 130 | trinidad |
| Tunisia | 150 | — |
| Turkey | 230 | turkiye |
| Turkmenistan | 130 | — |
| Tuvalu | 70 | — |
| Uganda | 140 | — |
| Ukraine | 215 | — |
| United Arab Emirates | 190 | uae, emirates |
| United Kingdom | 290 | uk, britain, great britain |
| United States | 300 | usa, us, america, united states of america |
| Uruguay | 160 | — |
| Uzbekistan | 140 | — |
| Vanuatu | 95 | — |
| Vatican City | 140 | vatican, holy see |
| Venezuela | 180 | — |
| Vietnam | 200 | — |
| Yemen | 140 | — |
| Zambia | 120 | — |
| Zimbabwe | 120 | — |

**`us-states` · Name any US state.**

Genre `Geography` · 50 entities · 0 aliases

| Label | Sitelinks | Aliases |
|---|---|---|
| California | 190 | — |
| Texas | 190 | — |
| New York | 185 | — |
| Florida | 185 | — |
| Alaska | 175 | — |
| Hawaii | 170 | — |
| Illinois | 170 | — |
| Pennsylvania | 170 | — |
| Ohio | 165 | — |
| Georgia | 165 | — |
| Michigan | 160 | — |
| Washington | 160 | — |
| Massachusetts | 165 | — |
| New Jersey | 160 | — |
| Virginia | 160 | — |
| Arizona | 155 | — |
| Colorado | 155 | — |
| Maryland | 150 | — |
| Tennessee | 150 | — |
| Indiana | 150 | — |
| Minnesota | 150 | — |
| Missouri | 145 | — |
| Wisconsin | 145 | — |
| Louisiana | 145 | — |
| Oregon | 145 | — |
| Connecticut | 145 | — |
| Nevada | 145 | — |
| Kentucky | 140 | — |
| Oklahoma | 140 | — |
| Utah | 140 | — |
| South Carolina | 140 | — |
| North Carolina | 145 | — |
| Alabama | 140 | — |
| Iowa | 135 | — |
| Arkansas | 135 | — |
| Mississippi | 135 | — |
| Kansas | 135 | — |
| New Mexico | 135 | — |
| Nebraska | 130 | — |
| Idaho | 130 | — |
| West Virginia | 130 | — |
| Maine | 130 | — |
| New Hampshire | 130 | — |
| Montana | 130 | — |
| Rhode Island | 125 | — |
| Delaware | 125 | — |
| South Dakota | 125 | — |
| North Dakota | 120 | — |
| Wyoming | 120 | — |
| Vermont | 120 | — |

**`eu-members` · Name any current member state of the European Union.**

Genre `Geography` · 27 entities · 1 aliases

| Label | Sitelinks | Aliases |
|---|---|---|
| France | 285 | — |
| Germany | 285 | — |
| Italy | 275 | — |
| Spain | 265 | — |
| Poland | 215 | — |
| Romania | 180 | — |
| Netherlands | 235 | — |
| Belgium | 220 | — |
| Greece | 220 | — |
| Czech Republic | 190 | czechia |
| Sweden | 225 | — |
| Portugal | 210 | — |
| Hungary | 190 | — |
| Austria | 200 | — |
| Bulgaria | 175 | — |
| Denmark | 210 | — |
| Finland | 200 | — |
| Slovakia | 150 | — |
| Ireland | 205 | — |
| Croatia | 170 | — |
| Lithuania | 155 | — |
| Slovenia | 150 | — |
| Latvia | 150 | — |
| Estonia | 155 | — |
| Cyprus | 150 | — |
| Luxembourg | 155 | — |
| Malta | 135 | — |

#### cinemaPrompts

**`best-picture` · Name any film that won the Academy Award for Best Picture.**

Genre `Pop Culture & Cinema` · 97 entities · 3 aliases

| Label | Sitelinks | Aliases |
|---|---|---|
| Wings | 100 | — |
| The Broadway Melody | 60 | — |
| All Quiet on the Western Front | 130 | — |
| Cimarron | 50 | — |
| Grand Hotel | 80 | — |
| Cavalcade | 55 | — |
| It Happened One Night | 110 | — |
| Mutiny on the Bounty | 95 | — |
| The Great Ziegfeld | 55 | — |
| The Life of Emile Zola | 60 | — |
| You Can’t Take It with You | 70 | — |
| Gone with the Wind | 200 | — |
| Rebecca | 110 | — |
| How Green Was My Valley | 70 | — |
| Mrs. Miniver | 75 | — |
| Casablanca | 210 | — |
| Going My Way | 60 | — |
| The Lost Weekend | 70 | — |
| The Best Years of Our Lives | 85 | — |
| Gentleman’s Agreement | 65 | — |
| Hamlet | 120 | — |
| All the King’s Men | 70 | — |
| All About Eve | 100 | — |
| An American in Paris | 90 | — |
| The Greatest Show on Earth | 55 | — |
| From Here to Eternity | 95 | — |
| On the Waterfront | 115 | — |
| Marty | 60 | — |
| Around the World in 80 Days | 80 | — |
| The Bridge on the River Kwai | 120 | — |
| Gigi | 60 | — |
| Ben-Hur | 135 | — |
| The Apartment | 105 | — |
| West Side Story | 130 | — |
| Lawrence of Arabia | 150 | — |
| Tom Jones | 60 | — |
| My Fair Lady | 115 | — |
| The Sound of Music | 150 | — |
| A Man for All Seasons | 75 | — |
| In the Heat of the Night | 90 | — |
| Oliver! | 75 | — |
| Midnight Cowboy | 100 | — |
| Patton | 95 | — |
| The French Connection | 105 | — |
| The Godfather | 200 | — |
| The Sting | 110 | — |
| The Godfather Part II | 175 | — |
| One Flew Over the Cuckoo’s Nest | 140 | — |
| Rocky | 150 | — |
| Annie Hall | 120 | — |
| The Deer Hunter | 100 | — |
| Kramer vs. Kramer | 95 | — |
| Ordinary People | 70 | — |
| Chariots of Fire | 90 | — |
| Gandhi | 115 | — |
| Terms of Endearment | 70 | — |
| Amadeus | 120 | — |
| Out of Africa | 80 | — |
| Platoon | 105 | — |
| The Last Emperor | 80 | — |
| Rain Man | 120 | — |
| Driving Miss Daisy | 70 | — |
| Dances with Wolves | 100 | — |
| The Silence of the Lambs | 150 | — |
| Unforgiven | 120 | — |
| Schindler’s List | 170 | — |
| Forrest Gump | 170 | — |
| Braveheart | 140 | — |
| The English Patient | 85 | — |
| Titanic | 195 | — |
| Shakespeare in Love | 90 | — |
| American Beauty | 120 | — |
| Gladiator | 160 | — |
| A Beautiful Mind | 115 | — |
| Chicago | 90 | — |
| The Lord of the Rings: The Return of the King | 180 | return of the king, lotr return of the king |
| Million Dollar Baby | 95 | — |
| Crash | 75 | — |
| The Departed | 130 | — |
| No Country for Old Men | 120 | — |
| Slumdog Millionaire | 120 | — |
| The Hurt Locker | 90 | — |
| The King’s Speech | 105 | — |
| The Artist | 85 | — |
| Argo | 105 | — |
| 12 Years a Slave | 110 | — |
| Birdman | 95 | — |
| Spotlight | 100 | — |
| Moonlight | 105 | — |
| The Shape of Water | 95 | — |
| Green Book | 90 | — |
| Parasite | 140 | — |
| Nomadland | 95 | — |
| CODA | 85 | — |
| Everything Everywhere All at Once | 130 | eeaao |
| Oppenheimer | 165 | — |
| Anora | 90 | — |

**`pixar-films` · Name any feature film produced by Pixar Animation Studios.**

Genre `Pop Culture & Cinema` · 28 entities · 1 aliases

| Label | Sitelinks | Aliases |
|---|---|---|
| Toy Story | 190 | — |
| Finding Nemo | 180 | — |
| The Incredibles | 175 | — |
| WALL-E | 175 | — |
| Ratatouille | 175 | — |
| Monsters, Inc. | 170 | monsters inc |
| Up | 170 | — |
| Toy Story 2 | 165 | — |
| Inside Out | 165 | — |
| Toy Story 3 | 160 | — |
| Cars | 160 | — |
| Coco | 160 | — |
| A Bug’s Life | 150 | — |
| Brave | 140 | — |
| Finding Dory | 130 | — |
| Incredibles 2 | 130 | — |
| Toy Story 4 | 130 | — |
| Monsters University | 120 | — |
| Inside Out 2 | 120 | — |
| Soul | 120 | — |
| Luca | 110 | — |
| Cars 2 | 110 | — |
| Cars 3 | 105 | — |
| Onward | 100 | — |
| Elemental | 100 | — |
| The Good Dinosaur | 95 | — |
| Lightyear | 95 | — |
| Turning Red | 115 | — |

**`ghibli-films` · Name any feature film produced by Studio Ghibli.**

Genre `Pop Culture & Cinema` · 23 entities · 1 aliases

| Label | Sitelinks | Aliases |
|---|---|---|
| Spirited Away | 190 | — |
| My Neighbor Totoro | 180 | — |
| Princess Mononoke | 170 | — |
| Howl’s Moving Castle | 165 | — |
| Castle in the Sky | 150 | — |
| Nausicaä of the Valley of the Wind | 150 | nausicaa |
| Kiki’s Delivery Service | 150 | — |
| Grave of the Fireflies | 145 | — |
| Ponyo | 140 | — |
| The Wind Rises | 120 | — |
| Porco Rosso | 120 | — |
| The Boy and the Heron | 120 | — |
| Whisper of the Heart | 110 | — |
| The Tale of the Princess Kaguya | 110 | — |
| The Cat Returns | 100 | — |
| Arrietty | 100 | — |
| Pom Poko | 95 | — |
| Tales from Earthsea | 95 | — |
| From Up on Poppy Hill | 95 | — |
| When Marnie Was There | 95 | — |
| Only Yesterday | 90 | — |
| The Red Turtle | 85 | — |
| Earwig and the Witch | 70 | — |

#### musicPrompts

**`beatles-albums` · Name any studio album by The Beatles.**

Genre `Music` · 13 entities · 4 aliases

| Label | Sitelinks | Aliases |
|---|---|---|
| Sgt. Pepper’s Lonely Hearts Club Band | 185 | sgt pepper, sergeant pepper |
| Abbey Road | 185 | — |
| Revolver | 160 | — |
| The Beatles | 160 | the white album, white album |
| Rubber Soul | 150 | — |
| Let It Be | 150 | — |
| A Hard Day’s Night | 140 | — |
| Please Please Me | 130 | — |
| With the Beatles | 125 | — |
| Help! | 130 | — |
| Magical Mystery Tour | 130 | — |
| Beatles for Sale | 120 | — |
| Yellow Submarine | 120 | — |

#### historyPrompts

**`moonwalkers` · Name any NASA astronaut who walked on the Moon.**

Genre `History & Myth` · 12 entities · 12 aliases

| Label | Sitelinks | Aliases |
|---|---|---|
| Neil Armstrong | 185 | armstrong |
| Buzz Aldrin | 148 | aldrin, edwin aldrin |
| Alan Shepard | 104 | shepard |
| John Young | 82 | — |
| Eugene Cernan | 78 | gene cernan, cernan |
| Pete Conrad | 72 | charles conrad, conrad |
| Harrison Schmitt | 68 | jack schmitt, schmitt |
| David Scott | 65 | — |
| Charles Duke | 62 | charlie duke |
| Alan Bean | 60 | — |
| James Irwin | 58 | jim irwin |
| Edgar Mitchell | 56 | — |

**`roman-emperors` · Name any emperor of the Roman Empire (27 BC – AD 476).**

Genre `History & Myth` · 57 entities · 9 aliases

| Label | Sitelinks | Aliases |
|---|---|---|
| Augustus | 190 | octavian, gaius octavius |
| Tiberius | 120 | — |
| Caligula | 140 | — |
| Claudius | 120 | — |
| Nero | 160 | — |
| Galba | 70 | — |
| Otho | 55 | — |
| Vitellius | 55 | — |
| Vespasian | 100 | — |
| Titus | 95 | — |
| Domitian | 85 | — |
| Nerva | 70 | — |
| Trajan | 140 | — |
| Hadrian | 140 | — |
| Antoninus Pius | 80 | — |
| Marcus Aurelius | 150 | aurelius |
| Commodus | 90 | — |
| Pertinax | 50 | — |
| Didius Julianus | 45 | — |
| Septimius Severus | 85 | septimius severus |
| Caracalla | 85 | — |
| Geta | 50 | — |
| Macrinus | 45 | — |
| Elagabalus | 70 | — |
| Severus Alexander | 75 | — |
| Maximinus Thrax | 55 | — |
| Gordian III | 55 | — |
| Philip the Arab | 55 | — |
| Decius | 55 | — |
| Trebonianus Gallus | 40 | — |
| Valerian | 65 | — |
| Gallienus | 60 | — |
| Claudius Gothicus | 50 | — |
| Aurelian | 75 | — |
| Tacitus | 50 | — |
| Probus | 50 | — |
| Carus | 40 | — |
| Diocletian | 120 | — |
| Maximian | 55 | — |
| Constantius Chlorus | 55 | — |
| Galerius | 55 | — |
| Constantine the Great | 160 | constantine, constantine i |
| Constantine II | 45 | — |
| Constans | 40 | — |
| Magnentius | 35 | — |
| Julian | 90 | julian the apostate |
| Jovian | 40 | — |
| Valentinian I | 55 | — |
| Valens | 50 | — |
| Gratian | 50 | — |
| Theodosius I | 90 | theodosius |
| Arcadius | 45 | — |
| Honorius | 50 | — |
| Valentinian III | 45 | — |
| Marcian | 35 | — |
| Leo I | 45 | — |
| Romulus Augustulus | 60 | romulus augustus |

#### geekPrompts

**`programming-languages` · Name any programming language.**

Genre `Gaming & Geek` · 45 entities · 10 aliases

| Label | Sitelinks | Aliases |
|---|---|---|
| Python | 190 | — |
| JavaScript | 185 | js |
| Java | 180 | — |
| C | 170 | — |
| C++ | 165 | cpp |
| C# | 160 | csharp, c sharp |
| PHP | 150 | — |
| Go | 145 | golang |
| Rust | 150 | — |
| Swift | 140 | — |
| TypeScript | 140 | ts |
| Ruby | 140 | — |
| Kotlin | 135 | — |
| Perl | 130 | — |
| Assembly | 130 | asm, assembler |
| Haskell | 130 | — |
| Scala | 125 | — |
| Lua | 125 | — |
| Lisp | 125 | — |
| Fortran | 125 | — |
| R | 120 | — |
| MATLAB | 120 | — |
| COBOL | 120 | — |
| Pascal | 120 | — |
| Objective-C | 115 | objc |
| Visual Basic | 115 | vb |
| Scheme | 110 | — |
| Erlang | 110 | — |
| Elixir | 110 | — |
| Dart | 110 | — |
| Prolog | 105 | — |
| Julia | 105 | — |
| Clojure | 100 | — |
| F# | 100 | — |
| OCaml | 95 | — |
| Ada | 95 | — |
| Groovy | 90 | — |
| Delphi | 90 | — |
| Scratch | 90 | — |
| Zig | 90 | — |
| Solidity | 85 | — |
| D | 80 | — |
| Nim | 80 | — |
| Elm | 80 | — |
| Crystal | 75 | — |

**`star-trek-series` · Name any Star Trek television series.**

Genre `Gaming & Geek` · 11 entities · 24 aliases

| Label | Sitelinks | Aliases |
|---|---|---|
| Star Trek: The Original Series | 185 | the original series, tos, star trek tos |
| Star Trek: The Next Generation | 175 | the next generation, tng, next generation |
| Star Trek: Deep Space Nine | 165 | deep space nine, ds9 |
| Star Trek: Voyager | 160 | voyager, sto voyager |
| Star Trek: Discovery | 140 | discovery, dis |
| Star Trek: Enterprise | 140 | enterprise, ent |
| Star Trek: Picard | 130 | picard, pic |
| Star Trek: The Animated Series | 115 | the animated series, tas |
| Star Trek: Lower Decks | 105 | lower decks, ld |
| Star Trek: Strange New Worlds | 100 | strange new worlds, snw |
| Star Trek: Prodigy | 90 | prodigy, pro |

#### sportsPrompts

**`world-cup-winners` · Name any country that has won the FIFA Men’s World Cup.**

Genre `Food & Sports` · 8 entities · 1 aliases

| Label | Sitelinks | Aliases |
|---|---|---|
| Brazil | 290 | — |
| Germany | 285 | west germany |
| Italy | 280 | — |
| France | 278 | — |
| Argentina | 265 | — |
| Spain | 260 | — |
| England | 245 | — |
| Uruguay | 225 | — |

**`olympic-host-cities` · Name any city that has hosted the Summer Olympic Games.**

Genre `Food & Sports` · 23 entities · 1 aliases

| Label | Sitelinks | Aliases |
|---|---|---|
| Paris | 185 | — |
| London | 190 | — |
| Los Angeles | 180 | — |
| Athens | 180 | — |
| Tokyo | 180 | — |
| Berlin | 170 | — |
| Rome | 165 | — |
| Moscow | 165 | — |
| Beijing | 165 | — |
| Sydney | 160 | — |
| Rio de Janeiro | 160 | rio |
| Barcelona | 160 | — |
| Seoul | 155 | — |
| Munich | 155 | — |
| Atlanta | 150 | — |
| Montreal | 150 | — |
| Mexico City | 150 | — |
| Melbourne | 140 | — |
| Amsterdam | 140 | — |
| Stockholm | 135 | — |
| Helsinki | 130 | — |
| Antwerp | 120 | — |
| St. Louis | 120 | — |

## D. Duplicate Analysis

### D.1 Duplicate summary (reproducible)

Headline counts use N1. Exact (N0) and N1 coincide for these data: the DB and JS banks contain no case-only duplicates.

| Dataset | Unit | Rows | Distinct keys | Duplicate groups | Surplus rows |
|---|---|---|---|---|---|
| DB answers | canonical answer (N1) | 811 | 776 | 31 | 35 |
| DB answers | within one pool (N1) | 811 | 811 | 0 | 0 |
| JS bank entities | label (N1) | 812 | 776 | 32 | 36 |
| `prototype_questions.json` | label (N1) | 201 | 201 | 0 | 0 |
| `prompts.json` | label (N1) | 118 | 118 | 0 | 0 |
| DB aliases | alias text (N1) | 187 | 186 | 1 | 1 |
| JS aliases | alias text (N1) | 187 | 186 | 1 | 1 |
| `prototype_questions.json` aliases | alias text (N1) | 74 | 74 | 0 | 0 |
| `prompts.json` aliases | alias text (N1) | 122 | 122 | 0 | 0 |

### D.2 Active database — 31 duplicate groups, 35 surplus rows

Every group below is a **cross-pool** duplicate. There are zero duplicate normalized answers inside any single version, which is enforced by `UNIQUE (version_id, normalized_text)`.

| N1 label | Occurrences | Pools | Answer IDs | Type |
|---|---|---|---|---|
| france | 3 | Q05, Q07, Q16 | 225, 468, 784 | cross-pool |
| germany | 3 | Q05, Q07, Q16 | 226, 469, 782 | cross-pool |
| italy | 3 | Q05, Q07, Q16 | 231, 470, 783 | cross-pool |
| spain | 3 | Q05, Q07, Q16 | 234, 471, 786 | cross-pool |
| argentina | 2 | Q05, Q16 | 237, 785 | cross-pool |
| austria | 2 | Q05, Q07 | 261, 480 | cross-pool |
| belgium | 2 | Q05, Q07 | 243, 474 | cross-pool |
| brazil | 2 | Q05, Q16 | 228, 781 | cross-pool |
| bulgaria | 2 | Q05, Q07 | 283, 485 | cross-pool |
| croatia | 2 | Q05, Q07 | 292, 486 | cross-pool |
| cyprus | 2 | Q05, Q07 | 315, 493 | cross-pool |
| czech republic | 2 | Q05, Q07 | 272, 482 | cross-pool |
| denmark | 2 | Q05, Q07 | 252, 478 | cross-pool |
| estonia | 2 | Q05, Q07 | 308, 488 | cross-pool |
| finland | 2 | Q05, Q07 | 264, 481 | cross-pool |
| georgia | 2 | Q05, Q06 | 297, 427 | cross-pool |
| greece | 2 | Q05, Q07 | 245, 475 | cross-pool |
| hungary | 2 | Q05, Q07 | 273, 483 | cross-pool |
| ireland | 2 | Q05, Q07 | 257, 479 | cross-pool |
| latvia | 2 | Q05, Q07 | 317, 492 | cross-pool |
| lithuania | 2 | Q05, Q07 | 310, 487 | cross-pool |
| luxembourg | 2 | Q05, Q07 | 311, 489 | cross-pool |
| malta | 2 | Q05, Q07 | 348, 494 | cross-pool |
| netherlands | 2 | Q05, Q07 | 236, 472 | cross-pool |
| poland | 2 | Q05, Q07 | 249, 476 | cross-pool |
| portugal | 2 | Q05, Q07 | 255, 477 | cross-pool |
| romania | 2 | Q05, Q07 | 280, 484 | cross-pool |
| slovakia | 2 | Q05, Q07 | 321, 490 | cross-pool |
| slovenia | 2 | Q05, Q07 | 322, 491 | cross-pool |
| sweden | 2 | Q05, Q07 | 242, 473 | cross-pool |
| uruguay | 2 | Q05, Q16 | 306, 788 | cross-pool |

Four labels occur three times (`France`, `Germany`, `Italy`, `Spain`, each in Q05 countries, Q07 EU members, and Q16 World Cup winners). The other 27 groups occur twice. `Georgia` is a **label collision with different referents**: the country in Q05 and the US state in Q06. It is not one duplicated answer.

### D.3 VOYAGER JavaScript banks — 32 duplicate groups, 36 surplus rows

| N1 label | Occurrences | Prompt ids | Type |
|---|---|---|---|
| france | 3 | countries, eu-members, world-cup-winners | cross-prompt |
| germany | 3 | countries, eu-members, world-cup-winners | cross-prompt |
| italy | 3 | countries, eu-members, world-cup-winners | cross-prompt |
| spain | 3 | countries, eu-members, world-cup-winners | cross-prompt |
| argentina | 2 | countries, world-cup-winners | cross-prompt |
| austria | 2 | countries, eu-members | cross-prompt |
| belgium | 2 | countries, eu-members | cross-prompt |
| brazil | 2 | countries, world-cup-winners | cross-prompt |
| bulgaria | 2 | countries, eu-members | cross-prompt |
| croatia | 2 | countries, eu-members | cross-prompt |
| cyprus | 2 | countries, eu-members | cross-prompt |
| czech republic | 2 | countries, eu-members | cross-prompt |
| denmark | 2 | countries, eu-members | cross-prompt |
| estonia | 2 | countries, eu-members | cross-prompt |
| finland | 2 | countries, eu-members | cross-prompt |
| georgia | 2 | countries, us-states | cross-prompt |
| greece | 2 | countries, eu-members | cross-prompt |
| hungary | 2 | countries, eu-members | cross-prompt |
| ireland | 2 | countries, eu-members | cross-prompt |
| latvia | 2 | countries, eu-members | cross-prompt |
| lithuania | 2 | countries, eu-members | cross-prompt |
| luxembourg | 2 | countries, eu-members | cross-prompt |
| malta | 2 | countries, eu-members | cross-prompt |
| netherlands | 2 | countries, eu-members | cross-prompt |
| niels bohr | 2 | nobel-physics | within one prompt |
| poland | 2 | countries, eu-members | cross-prompt |
| portugal | 2 | countries, eu-members | cross-prompt |
| romania | 2 | countries, eu-members | cross-prompt |
| slovakia | 2 | countries, eu-members | cross-prompt |
| slovenia | 2 | countries, eu-members | cross-prompt |
| sweden | 2 | countries, eu-members | cross-prompt |
| uruguay | 2 | countries, world-cup-winners | cross-prompt |

`Niels Bohr` is a genuine accidental duplicate inside `nobel-physics` (two identical tuples, both sitelinks 180). `prompts/index.js` silently removes it via `label.toLowerCase()`, which is why the DB has 811 answers while the source banks contain 812 entities. All other JS duplicates are expected cross-pool country overlaps, plus the `Georgia` country/US-state collision.

### D.4 Alias duplicates and collisions

| Finding | Evidence | Assessment |
|---|---|---|
| Duplicate alias across pools | `czechia` on answer 272 (Q05 Czech Republic) and answer 482 (Q07 Czech Republic) | Same alias text, same country, two pools. 1 duplicate group / 1 surplus row. |
| Alias collides with another answer | Alias `c` on answer 4 (Carbon, Q01) equals canonical/normalized answer `C` (answer 728, Q14) | Real ambiguity: the element-carbon alias also spells the programming language. 1 cross-answer collision. |
| Diacritic variants (N2 only) | `schrodinger` + `schrödinger` on answer 155; `cote divoire` + `côte divoire` on answer 316 | Not N1 duplicates. N2 collapses each pair; they are intentional spelling variants on one answer. |
| Alias type metadata | `alias_type` is `NULL` for all 187 DB alias rows | No type classification is stored. |

Alias totals and overlap:

| Alias set | Rows | Distinct N1 | Overlap with DB aliases | Only in this source |
|---|---|---|---|---|
| DB | 187 | 186 | 186 | 0 |
| JS | 187 | 186 | 186 | 0 |
| `prototype_questions.json` | 74 | 74 | 18 | 56 |
| `prompts.json` | 122 | 122 | 47 | 75 |
| Union | 570 | 314 | — | — |

DB and JS alias sets are identical (186 N1 keys each; the 187th row is the repeated `czechia`). `prompts.json` has 76 aliases absent from DB Q01; 75 of them are absent from the whole DB (the exception is `ts`, which already exists as the TypeScript alias in Q14). `prototype_questions.json` has 56 aliases with no DB counterpart.

### D.5 Cross-source answer overlap

| Pair | N1 overlap | N2 overlap | Explanation |
|---|---|---|---|
| DB ↔ JS | 776 | 774 | Identical answer corpus; DB is the deduped materialization of JS. N2 is lower only because it merges `C`/`C++`/`C#`. |
| DB ↔ prototype | 95 | 96 | N2 adds the `Howl's` / `Howl’s` apostrophe variant. |
| DB ↔ prompts.json | 118 | 118 | All 118 `prompts.json` answers are present in DB Q01. |
| prototype ↔ prompts.json | 15 | 15 | The 14 shared element answers plus `Mercury`, which is a planet in the prototype and an element in `prompts.json`. |

| Present in | Distinct answer labels (N1) |
|---|---|
| DB, JS | 578 |
| prototype | 106 |
| DB, JS, prompts.json | 103 |
| DB, JS, prototype | 80 |
| DB, JS, prompts.json, prototype | 15 |

Net new knowledge beyond the DB/JS corpus: **106 prototype-only labels** and **0 `prompts.json`-only labels**. `prompts.json` is a strict subset of the DB answer set.

N2 caveat: the N2 union is 879 rather than 882 because it merges `C`/`C++`/`C#` (three distinct answers) and the two apostrophe spellings of `Howl's Moving Castle`. The human-reviewed distinct count is 881.

### D.6 Question duplicates

| Relationship | Records | Distinct | Surplus | Detail |
|---|---|---|---|---|
| Exact prompt string | 51 | 33 | 18 | 17 DB↔JS pairs + 1 prototype↔`prompts.json` element pair. |
| Semantic question group | 51 | 28 | 23 | 17 DB/JS groups, of which 5 have a prototype counterpart, plus 11 prototype-only groups. |

The five semantic overlaps are:

| DB | DB prompt | JS id | Prototype id | Prototype prompt | Wording |
|---|---|---|---|---|---|
| Q01 | Name any chemical element. | elements | sci_elements_01 | Name a chemical element. | different wording, same domain |
| Q08 | Name any film that won the Academy Award for Best Picture. | best-picture | ent_best_picture_01 | Name a Best Picture Oscar winner. | different wording, same domain |
| Q10 | Name any feature film produced by Studio Ghibli. | ghibli-films | ent_ghibli_01 | Name a Studio Ghibli film. | different wording, same domain |
| Q13 | Name any emperor of the Roman Empire (27 BC – AD 476). | roman-emperors | hist_roman_emperors_01 | Name a Roman emperor. | different wording, same domain |
| Q17 | Name any city that has hosted the Summer Olympic Games. | olympic-host-cities | sports_olympic_cities_01 | Name a Summer Olympics host city. | different wording, same domain |

`prompts.json`'s only prompt, `Name a chemical element.`, is byte-identical to prototype `sci_elements_01` and differs from DB Q01 only by `a` vs `any`. It creates no new question group.

### D.7 Duplicate accounting across the whole repository

| Layer | Rows | Distinct (N1) | Redundant row instances |
|---|---|---|---|
| Answer rows, all four sources | 1,942 | 882 | 1,060 |
| — DB + JS only | 1,623 | 776 | 847 |
| — prototype adds | 201 | 106 new (95 overlap) | — |
| — `prompts.json` adds | 118 | 0 new (118 overlap) | — |
| Alias rows, all four sources | 570 | 314 | 256 |
| Question records, exact strings | 51 | 33 | 18 |
| Question records, semantic groups | 51 | 28 | 23 |

Interpretation: most apparent duplication is the same corpus stored twice (DB and JS). Excluding that identity, the only genuine new answer material outside the DB is the 106-label prototype remainder; `prompts.json` adds answers but not aliases in full. None of these overlaps should be deleted without an explicit product decision, because the pools are deliberately scoped (for example, countries vs EU members vs World Cup winners).

## E. Existing Knowledge Structure

### E.1 Tables in the active database (32)

| Table | Rows | Role |
|---|---|---|
| `answer_aliases` | 187 | Alternative accepted spellings for an answer. |
| `answer_candidates` | 0 | Staging table for proposed answers before review. |
| `answer_rarity` | 811 | One rarity score per answer. |
| `answer_set_releases` | 0 | Release/withdrawal ledger for answer-set versions. |
| `answer_set_scope` | 0 | Per-version inclusion/exclusion scope notes. |
| `answer_set_versions` | 17 | Versioned answer set belonging to a question. |
| `answer_sources` | 0 | Answer-to-source provenance links. |
| `answers` | 811 | Canonical answers within a version. |
| `candidate_aliases` | 0 | Aliases proposed for candidates. |
| `candidate_evidence` | 0 | Evidence attached to candidates. |
| `candidate_review_history` | 0 | Candidate review transitions. |
| `candidate_sources` | 0 | Candidate-to-source links. |
| `categories` | 7 | Named categories (7 genres present, not linked to questions). |
| `collection_checkpoints` | 0 | Resume state for collection runs. |
| `collection_items` | 0 | Per-item collection work queue. |
| `collection_runs` | 0 | Collector run headers. |
| `collections` | 0 | Collection identity root. |
| `editions` | 0 | Edition identity within a collection. |
| `entities` | 0 | Canonical real-world entities. |
| `entity_aliases` | 0 | Entity aliases. |
| `entity_categories` | 0 | Entity-to-category links. |
| `entity_identifiers` | 0 | External identifiers for entities. |
| `entity_relationships` | 0 | Entity-to-entity graph. |
| `entity_sources` | 0 | Entity provenance. |
| `gem_selections` | 0 | Chosen 'gem' answer per version. |
| `question_opportunities` | 0 | Discovered question ideas. |
| `questions` | 17 | Question prompts. |
| `review_decisions` | 0 | Generic review decisions. |
| `schema_migrations` | 14 | Applied migration ledger. |
| `source_candidates` | 0 | Acquired source candidates. |
| `sources` | 0 | Source registry. |
| `verification_results` | 0 | Candidate verification outcomes. |

Only 7 of 32 tables are populated: `answer_aliases` (187), `answer_rarity` (811), `answer_set_versions` (17), `answers` (811), `categories` (7), `questions` (17), and `schema_migrations` (14). The other 25 tables are empty.

### E.2 Core relationships

```text
questions (17)
  └─1:N─ answer_set_versions (17) ─1:N─ answers (811)
                                        ├─1:N─ answer_aliases (187)
                                        ├─1:1─ answer_rarity (811)
                                        ├─N:1─ entities (0, all NULL today)
                                        └─N:N─ sources (0) via answer_sources

collections (0) ─1:N─ editions (0) ─1:N─ answer_set_versions
collections (0) ─1:N─ questions

answer_candidates (0) ─1:N─ candidate_aliases / evidence / sources / review_history
entities (0) ─1:N─ entity_aliases / identifiers / relationships / categories / sources
```

In the current data every `questions.collection_id`, `answer_set_versions.collection_id`, and `answer_set_versions.edition_id` is `NULL`; the collection/edition subsystem exists in schema but is unused.

### E.3 Migration ledger (14 applied)

| Version | Name | Applied at |
|---|---|---|
| 1 | initial_schema | 2026-11-29T07:26:23+00:00 |
| 2 | collection_infrastructure | 2026-11-29T07:26:23+00:00 |
| 3 | question_answer_sets | 2026-11-29T07:26:23+00:00 |
| 4 | candidate_review | 2026-11-29T07:26:23+00:00 |
| 5 | rarity_scoring | 2026-11-29T07:26:23+00:00 |
| 6 | gem_selection | 2026-11-29T07:26:23+00:00 |
| 7 | question_opportunities | 2026-11-30T14:55:25+00:00 |
| 8 | verification | 2026-11-30T14:55:25+00:00 |
| 9 | review_management | 2026-11-30T14:55:25+00:00 |
| 10 | quality_release | 2026-11-30T14:55:25+00:00 |
| 11 | source_pipeline | 2026-11-30T14:55:25+00:00 |
| 12 | collection_edition_identity | 2026-11-30T14:55:25+00:00 |
| 13 | collection_identity_integrity_correction | 2026-11-30T14:55:26+00:00 |
| 14 | version_collection_integrity_repair | 2026-11-30T14:55:26+00:00 |

`PRAGMA user_version` is 0, so application code must read `schema_migrations`, not the SQLite user-version pragma, to determine the schema level.

### E.4 Version and status state

- 17 questions, all `status = 'draft'`; `next_version_number = 2` on every row.
- 17 answer-set versions, one per question, all `version_number = 1`, all `status = 'draft'`, all `change_note = 'Imported from prototype'`.
- 0 rows in `answer_set_releases` and `answer_set_scope`; no published/released answer set exists.
- 0 rows in `gem_selections`; no selected gem.

Note: the stored change note says 'Imported from prototype', but the actual 17 prompt texts and 811 labels match the VOYAGER JavaScript banks, not `prototype_questions.json`. The note is historical metadata, not a description of the current provenance.

### E.5 Category storage

`questions.description` stores a free-text genre string such as `Genre: Science & Nature`. The `categories` table holds 7 names (`Food & Sports`, `Gaming & Geek`, `Geography`, `History & Myth`, `Music`, `Pop Culture & Cinema`, `Science & Nature`), but there is no foreign key or join table connecting `questions` to `categories`; `entity_categories` is empty. Genre is therefore denormalized text today.

### E.6 Rarity storage

- `answer_rarity.answer_id` is both primary key and foreign key to `answers.id`: exactly one score per answer.
- All 811 rows: `scoring_method = 'pool_relative_sitelinks'`, `scoring_version = '1'`.
- Tier names and thresholds match `voyager/src/data/tiers.js`: `COMMON` >= 45, `UNCOMMON` >= 20, `RARE` >= 8, `DEEP CUT` >= 2, `ONE-IN-A-MILLION` < 2.
- `pct` is stored per row (range 0.3–90.0). This inventory does not re-derive the scoring formula; it reports stored values.
- `answers.sitelinks` is NULL for all rows; the sitelink count survives only inside `answers.description` (`sitelinks: N`). Future re-scoring must parse that text or recover the value from the JS source, because the dedicated column is empty.

### E.7 Alias storage

- 187 rows in `answer_aliases`, 186 distinct N1 alias texts, 184 distinct N2.
- `alias_type` is NULL on all rows.
- Per-pool alias counts: Q01 46, Q02 0, Q03 36, Q04 6, Q05 32, Q06 0, Q07 1, Q08 3, Q09 1, Q10 1, Q11 4, Q12 12, Q13 9, Q14 10, Q15 24, Q16 1, Q17 1.
- The largest alias set is the element pool (46), the smallest non-zero is 1 across five pools.

### E.8 Unused schema surface

The following populated-looking subsystems have zero rows and therefore carry no current knowledge: `collections`, `editions`, `collection_runs`, `collection_items`, `collection_checkpoints`, `answer_set_releases`, `answer_set_scope`, `answer_candidates`, `candidate_aliases`, `candidate_evidence`, `candidate_review_history`, `candidate_sources`, `review_decisions`, `sources`, `source_candidates`, `answer_sources`, `entities`, `entity_aliases`, `entity_categories`, `entity_identifiers`, `entity_relationships`, `entity_sources`, `question_opportunities`, `verification_results`, and `gem_selections`.

Triggers currently present: 12. They enforce collection/edition integrity (question/version/edition pairing, predecessor rules, release self-reference) and assigned-question version rules. They do not add or change knowledge rows.

Indexes currently present: 48. They cover both the populated question/answer/alias/rarity tables and the empty subsystem tables; no full-text index exists.

## F. Source Reconciliation

### F.1 Active DB vs VOYAGER JavaScript banks

All 17 prompt strings are byte-identical between the DB and the JS modules. The answer corpus is also identical after N1: every DB label exists in JS and vice versa. The only row-count difference is the accidental duplicate `Niels Bohr` in `nobel-physics`.

| JS prompt | DB question | JS entities | DB answers | JS aliases | DB aliases | DB − JS |
|---|---|---|---|---|---|---|
| `elements` | Q01 | 118 | 118 | 46 | 46 | 0 |
| `solar-moons` | Q02 | 32 | 32 | 0 | 0 | 0 |
| `nobel-physics` | Q03 | 53 | 52 | 36 | 36 | -1 |
| `exoplanets` | Q04 | 18 | 18 | 6 | 6 | 0 |
| `countries` | Q05 | 197 | 197 | 32 | 32 | 0 |
| `us-states` | Q06 | 50 | 50 | 0 | 0 | 0 |
| `eu-members` | Q07 | 27 | 27 | 1 | 1 | 0 |
| `best-picture` | Q08 | 97 | 97 | 3 | 3 | 0 |
| `pixar-films` | Q09 | 28 | 28 | 1 | 1 | 0 |
| `ghibli-films` | Q10 | 23 | 23 | 1 | 1 | 0 |
| `beatles-albums` | Q11 | 13 | 13 | 4 | 4 | 0 |
| `moonwalkers` | Q12 | 12 | 12 | 12 | 12 | 0 |
| `roman-emperors` | Q13 | 57 | 57 | 9 | 9 | 0 |
| `programming-languages` | Q14 | 45 | 45 | 10 | 10 | 0 |
| `star-trek-series` | Q15 | 11 | 11 | 24 | 24 | 0 |
| `world-cup-winners` | Q16 | 8 | 8 | 1 | 1 | 0 |
| `olympic-host-cities` | Q17 | 23 | 23 | 1 | 1 | 0 |

The single nonzero delta is `nobel-physics`: 53 JS tuples → 52 DB answers because `Niels Bohr` appears twice in the source array. Aliases still match because that duplicate carried no alias.

### F.2 Active DB vs `prompts.json`

- Question: `prompts.json` has one prompt, `elements` / `Name a chemical element.` It is the same domain as DB Q01 (`Name any chemical element.`), differs by one word, and is byte-identical to prototype `sci_elements_01`.
- Answers: all **118 / 118** `prompts.json` labels are present in DB Q01 (and in the JS `elements` bank). There are no `prompts.json`-only answers.
- Aliases: `prompts.json` carries **122** aliases; DB Q01 (and JS `elements`) carries **46**. **76 aliases are absent from Q01, and 75 are absent from the entire DB alias table.** The one overlap outside Q01 is `ts`, which already exists as the TypeScript alias in Q14.

The 76 aliases absent from DB Q01 are: `ac`, `am`, `as`, `at`, `b`, `ba`, `be`, `bh`, `bi`, `bk`, `br`, `cd`, `ce`, `cf`, `cm`, `cn`, `co`, `cs`, `db`, `ds`, `dy`, `er`, `es`, `eu`, `f`, `fl`, `fm`, `fr`, `ga`, `ge`, `hf`, `ho`, `hs`, `in`, `la`, `li`, `lr`, `lu`, `lv`, `mc`, `md`, `mt`, `nb`, `nd`, `nh`, `no`, `np`, `pa`, `pd`, `pm`, `po`, `pr`, `ra`, `rb`, `re`, `rf`, `rg`, `rh`, `ru`, `sb`, `sc`, `se`, `sg`, `sm`, `sr`, `ta`, `tb`, `tc`, `te`, `th`, `tl`, `tm`, `ts`, `v`, `y`, `zr`.

These are mostly element-symbol aliases. They were not imported because the DB/JS corpus defines only 46 element aliases; the JSON file is a broader alias superset for the same 118 labels. `ts` is the lone exception: it is not an element alias but already exists on TypeScript in Q14, so only 75 prompts.json aliases are genuinely absent from the DB alias table.

### F.3 Active DB vs `prototype_questions.json`

| Metric | Prototype | Overlap with DB | Prototype-only |
|---|---|---|---|
| Questions | 16 | 5 semantic counterparts | 11 |
| Answer/entity labels (N1) | 201 | 95 | 106 |
| Answer/entity labels (N2) | 201 | 96 | 105 |
| Aliases | 74 | 18 | 56 |

`prototype_questions.json` is **not** a subset of the active DB. It contributes 11 whole question domains that have no DB counterpart (South America, Asia, European rivers, Jupiter moons, Solar System planets, pasta, cheese, US presidents, ball sports, big cats, sharks) and 106 answer labels outside the DB. Some of its answers belong to DB pools through different questions (for example, South American and Asian countries also appear in the DB `countries` pool).

| Prototype question | DB question | Prototype entities | DB answers | N1 overlap | Prototype labels absent from DB |
|---|---|---|---|---|---|
| `sci_elements_01` | Q01 | 14 | 118 | 14 | — |
| `ent_best_picture_01` | Q08 | 14 | 97 | 14 | — |
| `ent_ghibli_01` | Q10 | 10 | 23 | 8 | Howl's Moving Castle, Ocean Waves |
| `hist_roman_emperors_01` | Q13 | 12 | 57 | 10 | Julius Caesar, Constantine |
| `sports_olympic_cities_01` | Q17 | 17 | 23 | 17 | — |

Two of those absences are not missing knowledge: `Howl's Moving Castle` (straight apostrophe) matches the DB's `Howl’s Moving Castle` (curly apostrophe) under N2, and `Constantine` corresponds to the DB label `Constantine the Great`. `Ocean Waves` and `Julius Caesar` have no DB counterpart. No correction is made here.

### F.4 Excluded or non-knowledge files

- `voyager/src/data/tiers.js` — inspected for the five tier names and thresholds; it contains no answers.
- `project.godot/research/config/categories.json` — six collector categories with Wikidata class mappings; not a question/answer store.
- `project.godot/research/snapshots/run_1_Src.json`, `run_2_pipeline.json` — small pipeline/source fixtures (`[{"id": "1", "name": "A"}, ...]`), not production knowledge.
- `voyager/voyager-asset-pipeline/output/candidates-pool.json`, `assets-manifest.json` — imagery asset candidate pools keyed by NASA/Wikimedia IDs, not textual answers.
- GDScript test fixtures — inline entity dictionaries used by unit tests; excluded from production totals.

### F.5 Count verification

Independently recomputed from the live files (not copied from earlier reports):

- DB answers by question: 118 + 32 + 52 + 18 + 197 + 50 + 27 + 97 + 28 + 23 + 13 + 12 + 57 + 45 + 11 + 8 + 23 = 811.
- DB aliases by question: 46 + 0 + 36 + 6 + 32 + 0 + 1 + 3 + 1 + 1 + 4 + 12 + 9 + 10 + 24 + 1 + 1 = 187.
- Rarity rows: 811 (one per answer; no missing or orphaned scores).
- JS entities: 118 + 32 + 53 + 18 + 197 + 50 + 27 + 97 + 28 + 23 + 13 + 12 + 57 + 45 + 11 + 8 + 23 = 812.
- `prototype_questions.json`: 13 + 14 + 14 + 10 + 14 + 14 + 7 + 8 + 13 + 16 + 12 + 16 + 17 + 16 + 9 + 8 = 201 entities; 74 aliases.
- `prompts.json`: 118 entities; 122 aliases.

## G. Review Recommendations

No source data was changed. The following are review items only, ordered by impact on future knowledge work.

1. **Treat the VOYAGER JS prompt modules as the canonical source for the 17 active pools.** The DB is a faithful materialization: 17/17 prompts byte-identical, 776/776 distinct labels in common, and alias sets identical. Re-imports should be diffed against this baseline.
2. **Decide the status of `prompts.json`.** Its 118 answers are fully contained in DB Q01, but 76 of its 122 aliases are missing from Q01 (75 from the DB alias table overall). Either retire it as a stale superset or deliberately merge the extra aliases in a reviewed migration; do not leave two silent alias truths.
3. **Fix the `Niels Bohr` duplicate at the source.** It is the only true accidental duplicate in the JS banks and is currently hidden by `label.toLowerCase()` during import. Removing it in the source keeps source and DB counts explainable (812 → 811).
4. **Do not adopt punctuation-insensitive dedupe globally.** N2 merges `C`, `C++`, and `C#` into one key. Any future automated merge must special-case punctuation-bearing labels before comparing.
5. **Normalize apostrophe style if cross-source comparison matters.** `Howl's` (straight) vs `Howl’s` (curly) is the only such answer pair today and causes a false N1 mismatch between prototype and DB.
6. **Review the alias `c` on Carbon.** It collides with the programming-language answer `C`. If alias matching is used in gameplay, this is a real ambiguity; either scope aliases per pool or add a disambiguation rule.
7. **Stop storing sitelinks only in `answers.description`.** The dedicated `answers.sitelinks` column is NULL for all 811 rows while `description` carries `sitelinks: N`. Rarity already depends on this text, so a schema-level cleanup should backfill the column first and then retire the text encoding.
8. **Relationalize or retire the genre field.** `questions.description` stores `Genre: ...` as free text, while the 7-row `categories` table has no link to questions. Choose one representation.
9. **Keep cross-pool duplicates.** `France`, `Germany`, `Italy`, and `Spain` appear in three pools; many countries appear in two. This is correct scoping, not duplication. Global dedupe would corrupt the country, EU, and World Cup pools.
10. **Account for labels with multiple referents.** `Georgia` is both a country (Q05) and a US state (Q06). Any entity-linking work must not fuse them by text alone.
11. **Populate or explicitly deprecate the empty subsystems.** Collections, editions, releases, candidates, sources, entities, verification, and gem selection all have schema but zero rows. Leaving 25 empty tables without a documented status makes the schema look more complete than the knowledge actually is.
12. **Record release state before shipping.** All 17 questions and versions are `draft`; there are no releases, scopes, or gem selections. A future content release needs at least one `answer_set_releases` row and a scope row per version.
13. **Re-run this inventory after any migration or import.** The snapshot is reproducible from the SHA-256, the migration ledger, and the N1/N2 definitions above. Verify the hash and counts before comparing future numbers.

## Appendix: Reproduction Notes

- Read-only connection: `sqlite3.connect("file:E:/Krillion/project.godot/research/database/research.sqlite?mode=ro", uri=True)`.
- Schema: `SELECT type, name, tbl_name, sql FROM sqlite_master WHERE type IN ('table','index','view','trigger') ORDER BY type, name`.
- Column metadata: `PRAGMA table_info('<table>')` for each of the 32 tables.
- Row counts: `SELECT COUNT(*) FROM '<table>'` for each table.
- N1: Python `" ".join(text.strip().split()).casefold()`.
- N2: N1, then `unicodedata.normalize("NFKD", text)`, drop combining marks, casefold, replace `[^a-z0-9]` with a space, collapse whitespace.
- DB hash: SHA-256 of the file bytes at inspection time, `86a20013351ceaac18e7a2a85e16fe944ef55e28afed5c1eb2471f7b2a163ed7`.

_End of inventory._