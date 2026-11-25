import { sciencePrompts } from './science.js';
import { geographyPrompts } from './geography.js';
import { cinemaPrompts } from './cinema.js';
import { musicPrompts } from './music.js';
import { historyPrompts } from './history.js';
import { sportsPrompts } from './sports.js';
import { geekPrompts } from './geek.js';

const RAW_PROMPTS = [
  ...sciencePrompts,
  ...geographyPrompts,
  ...cinemaPrompts,
  ...musicPrompts,
  ...historyPrompts,
  ...geekPrompts,
  ...sportsPrompts,
];

/**
 * Expand compact [label, sitelinks, aliases?] tuples into full entities,
 * de-duplicate, and rank by popularity. Ranking drives the five rarity tiers.
 */
function normalizePrompt(prompt) {
  const seen = new Set();
  const entities = [];

  for (const tuple of prompt.entities) {
    const [label, sitelinks = 1, aliases = []] = tuple;
    const key = label.toLowerCase();
    if (seen.has(key)) continue;
    seen.add(key);
    entities.push({ label, sitelinks, aliases });
  }

  entities.sort((a, b) => b.sitelinks - a.sitelinks);

  return {
    ...prompt,
    entities,
    source: 'LOCAL',
    poolSize: entities.length,
  };
}

export const LOCAL_PROMPTS = RAW_PROMPTS.map(normalizePrompt);

export const GENRES = [
  'Geography',
  'Science & Nature',
  'Pop Culture & Cinema',
  'Music',
  'History & Myth',
  'Gaming & Geek',
  'Food & Sports',
];

export function promptsForGenre(genre) {
  if (!genre || genre === 'ALL') return LOCAL_PROMPTS;
  const filtered = LOCAL_PROMPTS.filter((p) => p.genre === genre);
  return filtered.length ? filtered : LOCAL_PROMPTS;
}

/** Fisher–Yates shuffle on a copy. */
export function shuffled(list, rng = Math.random) {
  const out = [...list];
  for (let i = out.length - 1; i > 0; i -= 1) {
    const j = Math.floor(rng() * (i + 1));
    [out[i], out[j]] = [out[j], out[i]];
  }
  return out;
}
