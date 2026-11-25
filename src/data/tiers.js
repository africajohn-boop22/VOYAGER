/**
 * The five rarity tiers.
 *
 * `fraction` is how much of the *remaining* logarithmic distance a jump of that
 * tier covers once the voyage is underway (turn 1 uses the blueprint's fixed
 * destination ladder instead — see game/navigation.js).
 */
export const TIERS = {
  1: {
    level: 1,
    name: 'COMMON',
    warp: 'FULL IMPULSE',
    basePts: 200,
    fraction: 0.1,
    accent: '#cbd5e1',
    badge: 'border border-slate-500 bg-slate-700 text-slate-100',
    banner: 'border-slate-500/60 bg-slate-800/50 text-slate-100',
    badgeTint: 'bg-slate-700/40 text-slate-300 border-slate-500/60',
    blurb: 'A familiar object. The drive barely clears the shroud.',
  },
  2: {
    level: 2,
    name: 'UNCOMMON',
    warp: 'WARP FACTOR 2',
    basePts: 420,
    fraction: 0.17,
    accent: '#6ee7b7',
    badge: 'border border-emerald-400/50 bg-emerald-500/20 text-emerald-300',
    banner: 'border-emerald-400/50 bg-emerald-500/15 text-emerald-100',
    badgeTint: 'bg-emerald-500/15 text-emerald-300 border-emerald-400/50',
    blurb: 'Off the main chart. The nacelles hum with real power.',
  },
  3: {
    level: 3,
    name: 'RARE',
    warp: 'WARP FACTOR 5',
    basePts: 680,
    fraction: 0.26,
    accent: '#67e8f9',
    badge: 'border border-cyan-400/50 bg-cyan-500/20 text-cyan-300',
    banner: 'border-cyan-400/50 bg-cyan-500/15 text-cyan-100',
    badgeTint: 'bg-cyan-500/15 text-cyan-300 border-cyan-400/50',
    blurb: 'Specialist knowledge. The hull sings at warp five.',
  },
  4: {
    level: 4,
    name: 'DEEP CUT',
    warp: 'WARP FACTOR 8 · INTERSTELLAR BREACH',
    basePts: 880,
    fraction: 0.4,
    accent: '#d8b4fe',
    badge: 'border border-purple-400/60 bg-purple-500/25 text-purple-200',
    banner: 'border-purple-400/60 bg-purple-500/15 text-purple-100',
    badgeTint: 'bg-purple-500/20 text-purple-200 border-purple-400/60',
    blurb: 'Deep archive material. The ship punches clean out of the system.',
  },
  5: {
    level: 5,
    name: 'ONE-IN-A-MILLION',
    warp: 'TRANSWARP CONDUIT · DEEP SPACE LEAP',
    basePts: 1000,
    fraction: 0.58,
    accent: '#fbbf24',
    badge: 'border border-amber-400 bg-amber-400/25 text-amber-200',
    banner: 'border-amber-400/80 bg-amber-400/15 text-amber-100 transwarp-glow',
    badgeTint: 'bg-amber-400/15 text-amber-200 border-amber-400/60',
    blurb: 'A genuine one-in-a-million hit. Transwarp opens.',
  },
};

export const TIER_LEVELS = [1, 2, 3, 4, 5];

/** Map a sector-survey percentage onto a tier. */
export function tierForPct(pct) {
  if (pct >= 45) return 1;
  if (pct >= 20) return 2;
  if (pct >= 8) return 3;
  if (pct >= 2) return 4;
  return 5;
}

export const STREAK_MULTIPLIERS = [
  { min: 6, mult: 2.0 },
  { min: 4, mult: 1.5 },
  { min: 2, mult: 1.25 },
  { min: 0, mult: 1.0 },
];

export function streakMultiplier(streak) {
  return STREAK_MULTIPLIERS.find((s) => streak >= s.min)?.mult ?? 1;
}
