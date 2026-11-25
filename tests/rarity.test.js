import { describe, expect, it } from 'vitest';
import { classifyEntity, surveyPctForRank, formatPct } from '../src/game/rarity.js';
import { tierForPct } from '../src/data/tiers.js';

const makePool = (n) =>
  Array.from({ length: n }, (_, i) => ({
    label: `Entity ${i}`,
    sitelinks: 300 - i,
    aliases: [],
  }));

describe('surveyPctForRank', () => {
  it('gives the most famous answer 90% and the rarest 0.3%', () => {
    expect(surveyPctForRank(0, 195)).toBe(90);
    expect(surveyPctForRank(194, 195)).toBe(0.3);
  });

  it('decreases monotonically', () => {
    const pool = makePool(195);
    const values = pool.map((_, i) => surveyPctForRank(i, 195));
    for (let i = 1; i < values.length; i += 1) {
      expect(values[i]).toBeLessThanOrEqual(values[i - 1]);
    }
  });

  it('stays within 0.1–90 for tiny pools', () => {
    for (const total of [1, 2, 5, 8, 27]) {
      for (let i = 0; i < total; i += 1) {
        const pct = surveyPctForRank(i, total);
        expect(pct).toBeGreaterThanOrEqual(0.3);
        expect(pct).toBeLessThanOrEqual(90);
      }
    }
  });

  it('formats to a percentage string', () => {
    expect(formatPct(4.2)).toBe('4.2%');
  });
});

describe('tierForPct', () => {
  it('uses the 45 / 20 / 8 / 2 band edges', () => {
    expect(tierForPct(45)).toBe(1);
    expect(tierForPct(44.9)).toBe(2);
    expect(tierForPct(20)).toBe(2);
    expect(tierForPct(19.9)).toBe(3);
    expect(tierForPct(8)).toBe(3);
    expect(tierForPct(7.9)).toBe(4);
    expect(tierForPct(2)).toBe(4);
    expect(tierForPct(1.9)).toBe(5);
  });
});

describe('classifyEntity', () => {
  it('classifies the head of a 195-item pool as Common', () => {
    const pool = makePool(195);
    const result = classifyEntity(pool[0], pool);
    expect(result.tierLevel).toBe(1);
    expect(result.rank).toBe(1);
    expect(result.total).toBe(195);
  });

  it('classifies the tail as One-in-a-Million', () => {
    const pool = makePool(195);
    const result = classifyEntity(pool[194], pool);
    expect(result.tierLevel).toBe(5);
    expect(result.rank).toBe(195);
  });

  it('falls back to mid-pool when an entity is missing', () => {
    const pool = makePool(50);
    const result = classifyEntity({ label: 'Unknown', sitelinks: 0 }, pool);
    expect(result.rank).toBeGreaterThan(1);
    expect(result.tierLevel).toBeGreaterThanOrEqual(1);
  });
});
