# Project Blueprint: Cosmic Rarity Typing Trivia Game

## 1. Core Concept & Visual Direction
* **Theme & Starship Identity:** A sleek, scientifically grounded **Interstellar Exploration Odyssey** inspired by classic *Star Trek* starships—featuring a saucer-and-nacelle federation-style explorer vessel with glowing blue Bussard collectors/warp nacelles, deflector dish telemetry pulses, and dramatic warp-stretch jump animations.
* **Core Gameplay Loop (True `krillion.io` Free-Text Typing Style):**
  * **Free-Text Typing Input:** Players type answers directly into a Starfleet-style LCARS/tactical command console (with smart Levenshtein typo tolerance, alias recognition, and zero multiple-choice buttons).
  * **5-Tier Rarity = Warp Propulsion Factor:** Every valid answer is ranked against real-world Wikidata sitelink / survey rarity across **5 distinct tiers**:
    1. **Common (45% – 100%) — Impulse Drive:** Short sub-light hop (e.g., Moon, Venus, or Mars on Turn 1).
    2. **Uncommon (20% – 44%) — Warp Factor 2:** Outer Solar System jump (e.g., Jupiter, Saturn, or Titan).
    3. **Rare (8% – 19%) — Warp Factor 5:** Edge of the Solar System (e.g., Neptune, Pluto, or Voyager 1 / Heliopause).
    4. **Deep Cut (2% – 7%) — Warp Factor 8:** Immediate interstellar breach on Turn 1 into nearby star systems & nebulae (e.g., Alpha Centauri, Sirius, Pillars of Creation).
    5. **One-in-a-Million (< 2%) — Transwarp / Slipstream:** Massive galactic or extragalactic leap straight into deep space (e.g., Orion Nebula, Sagittarius A*, Andromeda Galaxy, or deep-field clusters).
  * **Goal:** Travel as far out from Earth toward the **Edge of the Observable Universe (`46.5 Billion Light-Years`)** as possible before your ship's **Deflector Shields** fail from invalid answers or timeouts.

---

## 2. The 5-Tier Rarity & Propulsion Table

| Tier | Survey / Sitelink Rarity | Starship Propulsion | Score Base | Turn-1 Destination Example |
| :--- | :--- | :--- | :--- | :--- |
| **1. Common** | `45% – 100%` | **Full Impulse** | `150 – 300 PTS` | Earth Orbit → **The Moon / Venus / Mars** |
| **2. Uncommon** | `20% – 44%` | **Warp Factor 2** | `350 – 550 PTS` | **Asteroid Belt / Jupiter / Saturn** |
| **3. Rare** | `8% – 19%` | **Warp Factor 5** | `600 – 780 PTS` | **Uranus / Neptune / Kuiper Belt (Pluto)** |
| **4. Deep Cut** | `2% – 7%` | **Warp Factor 8** | `820 – 940 PTS` | **Leaves Solar System!** → *Proxima Centauri / Vega* |
| **5. One-in-a-Million** | `< 2%` | **Transwarp Conduit** | `1,000 PTS` (+Shield) | **Deep Space Leap!** → *Pillars of Creation / Crab Nebula* |

---

## 3. Scientifically Accurate Cosmic Waypoints & NASA Data Integration
Every celestial body you stop at is mapped on an **accurate logarithmic astronomical scale** (`km → AU → Light-Years → Kiloparsecs → Megaparsecs → Billion Light-Years`). When your starship drops out of warp at a waypoint, the **Astrophysics Sensor Log** displays:
* **Official Name & Catalog ID** (e.g., *Messier 16 / NGC 6611*, *HD 128620*, *UGC 12158*).
* **True Distance from Earth** (with real light-travel time—e.g., *"4.24 Light-Years • 4 years, 88 days at light speed"*).
* **Real NASA Imagery & Live API Enrichment:**
  * Fetches authentic telescope/spacecraft imagery via the **NASA Image and Video Library API (`images-api.nasa.gov`, free, no API key required)** and **Wikimedia Commons** (Hubble, James Webb Space Telescope, Cassini, New Horizons, Voyager), with curated high-res fallback imagery so every waypoint always displays a real photograph.
* **Scientific Sensor Briefing:** Concise, real astronomical facts (spectral class, composition, discovery history, or why interstellar space beyond the Heliopause remains largely uncharted).

### Authentic Waypoint Progression Ladder:
1. **Cislunar & Inner Solar System (`0 – 2.7 AU`):**
   * *Low Earth Orbit / ISS (`408 km`)* → *The Moon (`384,400 km`)* → *Venus (`0.28 AU`)* → *Mars (`0.52 AU`)* → *Ceres / Main Belt (`2.77 AU`)*.
2. **Outer Solar System & Heliopause (`5.2 – 122 AU`):**
   * *Jupiter (`5.2 AU`)* → *Saturn & Enceladus (`9.5 AU`)* → *Uranus (`19.2 AU`)* → *Neptune & Triton (`30.1 AU`)* → *Pluto & Charon (`39.5 AU`)* → *Heliopause / Voyager 1 (`122 AU` — Official Interstellar Boundary)*.
3. **Local Interstellar Neighborhood (`1.3 – 1,500 Light-Years`):**
   * *Oort Cloud (`~1.5 LY`)* → *Proxima Centauri (`4.24 LY`)* → *Sirius A (`8.6 LY`)* → *TRAPPIST-1 (`40.7 LY`)* → *Pleiades Cluster M45 (`444 LY`)* → *Orion Nebula M42 (`1,344 LY`)*.
4. **Milky Way Arms & Galactic Core (`2,500 – 26,000 Light-Years`):**
   * *Crab Nebula M1 (`6,500 LY`)* → *Pillars of Creation / Eagle Nebula (`6,500 LY`)* → *Sagittarius A* Supermassive Black Hole (`26,670 LY`)*.
5. **Local Group & Extragalactic Deep Field (`163,000 LY – 46.5 Billion LY`):**
   * *Large Magellanic Cloud (`163,000 LY`)* → *Andromeda Galaxy M31 (`2.537 Million LY`)* → *Sombrero Galaxy M104 (`29.3 Million LY`)* → *Virgo Cluster / M87* (`53.5 Million LY`)* → *TON 618 Quasar (`10.8 Billion LY`)* → *GN-z11 / Cosmic Microwave Background Horizon (`46.5 Billion LY`)*.

---

## 4. Recommended Tech Stack & Asset Architecture
To deliver heavy visual assets (Star Trek-inspired starship sprites/shaders, warp-nacelle trails, real NASA photography, volumetric nebulae, and bridge audio) right in the browser:

| Layer | Technology | Role in Project |
| :--- | :--- | :--- |
| **Rendering & Warp Engine** | **HTML5 Canvas 2D / PixiJS WebGL** | Renders the multi-layer parallax starfield, streaking warp stars during jumps, dynamic saucer-and-nacelle starship with glowing warp coils, and smooth fly-in animations for celestial waypoints. |
| **Starfleet Bridge UI** | **HTML5 / Tailwind CSS** | Sharp, high-contrast tactical HUD featuring the free-text typing console, 5-tier rarity scanner bar, distance odometer (`km → AU → LY → GLY`), and the NASA Waypoint Sensor Card. |
| **Trivia & Rarity Backend** | **Wikidata SPARQL + Fuzzy Matcher** | Loads full sets of valid answers (e.g., all 195 countries, all chemical elements, all Best Picture films) so any valid typed answer is matched with typo tolerance and scored into the 5 rarity tiers. |
| **Space Imagery & Facts** | **NASA Image API + Curated Catalog** | Queries `https://images-api.nasa.gov/search` for real JWST/Hubble/Cassini photos of your current stop, backed by verified astronomical telemetry data. |
| **Bridge Audio Engine** | **Web Audio API** | Synthesized Starfleet-style computer chirps, warp-core hum, nacelle power-up sweep, shield impact alarm, and transwarp sonic boom. |

---

## 5. Phased Production Roadmap

### **Phase 1: Core Starship Engine, 5-Tier Rarity & Free-Text Typing**
* Build the full-screen space canvas featuring your **Federation-style Explorer Starship** (saucer section, engineering hull, twin glowing blue warp nacelles) with idle thruster drift and multi-speed warp animations scaled to the 5 rarity tiers.
* Implement the **Free-Text Typing Console** with Levenshtein typo forgiveness, alias matching, and real-time validation against Wikidata entity pools.
* Implement the **5-Tier Rarity Classifier** (*Common, Uncommon, Rare, Deep Cut, One-in-a-Million*) driving logarithmic distance jumps from Earth (`0 km`) past the Heliopause (`122 AU`) out toward `46.5 Billion LY`.

### **Phase 2: Authentic Astronomical Waypoints & NASA Sensor Feed**
* Build the **30+ Scientifically Calibrated Waypoint Database** with exact distances from Earth, light-travel time, celestial classification, and live **NASA Image API** photo fetching.
* Display a sleek **"Waypoint Sensor Scan"** panel every time you arrive at a new planet, star, nebula, or galaxy, plus a **"Starship Captain's Flight Log"** at the end of a run showing every stop along your trajectory.

### **Phase 3: Polish, Ship Classes & Bridge Telemetry**
* Add difficulty/clock options (*Red Alert 20s Timer* vs. *Deep Space Exploration Untimed*) and category filters.
* Add ship hull damage/shield recharge mechanics (hitting a *One-in-a-Million* answer restores +1 Shield via an auxiliary power surge).

---

## 6. Ready to Build?
Would you like me to proceed directly into building **Phase 1 + Phase 2** as an interactive, playable prototype featuring:
1. Your **Star Trek-inspired starship** flying from Earth out into the Observable Universe,
2. **Free-text typing trivia** powered by live **Wikidata** + offline fallback banks,
3. All **5 rarity tiers** (*Common → One-in-a-Million*) controlling your warp distance, and
4. **Real astronomical waypoints** with exact distances from Earth and **live NASA imagery**?