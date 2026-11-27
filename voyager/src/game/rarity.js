import { TIERS, tierForPct } from '../data/tiers.js';

/**
 * Pool-relative "sector survey" percentage.
 *
 * The band edges are chosen so the five tiers stay meaningfully populated even
 * for very small pools (8 World Cup winners) and very large ones (195 countries):
 *
 *   0    →  90%   45%  →  20%  →  8%  →  2%  →  0.3%
 *   |-----Common----|--Uncommon--|--Rare--|Deep Cut|OIM|
 */
export function surveyPctForRank(index, total) {
  const ratio = total > 1 ? Math.min(1, Math.max(0, index / (total - 1))) : 0;

  let pct;
  if (ratio < 0.22) {
    pct = 90 - (ratio / 0.22) * 45;
  } else if (ratio < 0.48) {
    pct = 44 - ((ratio - 0.22) / 0.26) * 24;
  } else if (ratio < 0.72) {
    pct = 19 - ((ratio - 0.48) / 0.24) * 11;
  } else if (ratio < 0.9) {
    pct = 7 - ((ratio - 0.72) / 0.18) * 5;
  } else {
    pct = 1.8 - ((ratio - 0.9) / 0.1) * 1.5;
  }

  return pct >= 10 ? Math.round(pct) : Number(pct.toFixed(1));
}

export function formatPct(pct) {
  return `${pct}%`;
}

/**
 * Classify a matched entity against the prompt's ranked pool.
 *
 * @param {object} entity       matched entity ({ label, sitelinks })
 * @param {object[]} entities   full ranked pool (most famous first)
 */
export function classifyEntity(entity, entities) {
  const total = Math.max(1, entities.length);
  const found = entities.findIndex((e) => e.label === entity.label);
  const index = found >= 0 ? found : Math.floor(total / 2);

  const pct = surveyPctForRank(index, total);
  const level = tierForPct(pct);
  const tier = TIERS[level];

  return {
    tierLevel: tier.level,
    tierName: tier.name,
    warpLabel: tier.warp,
    basePts: tier.basePts,
    pct,
    rank: index + 1,
    total,
    badgeClass: tier.badge,
    bannerClass: tier.banner,
    accent: tier.accent,
    blurb: tier.blurb,
  };
}
