import { describe, expect, it } from 'vitest';
import { matchAnswer, normalizeText, editDistance, typoBudget } from '../src/game/fuzzy.js';

const pool = [
  { label: 'Jupiter', sitelinks: 200, aliases: [] },
  { label: 'Albert Einstein', sitelinks: 220, aliases: ['einstein'] },
  { label: 'United States', sitelinks: 300, aliases: ['usa', 'us', 'america'] },
  { label: 'Côte d’Ivoire', sitelinks: 150, aliases: ['ivory coast', 'cote divoire'] },
  { label: 'Io', sitelinks: 132, aliases: [] },
  { label: 'The Bahamas', sitelinks: 130, aliases: [] },
  { label: 'Sgt. Pepper’s Lonely Hearts Club Band', sitelinks: 185, aliases: ['sgt pepper'] },
];

describe('normalizeText', () => {
  it('folds case, diacritics, punctuation and leading articles', () => {
    expect(normalizeText('  The UNITED States! ')).toBe('united states');
    expect(normalizeText('Côte d’Ivoire')).toBe('cote divoire');
    expect(normalizeText('Sgt. Pepper’s')).toBe('sgt peppers');
    expect(normalizeText('Bosnia & Herzegovina')).toBe('bosnia and herzegovina');
  });
});

describe('editDistance', () => {
  it('counts an adjacent transposition as one edit', () => {
    expect(editDistance('einstien', 'einstein')).toBe(1);
    expect(editDistance('jupiter', 'jupiter')).toBe(0);
    expect(editDistance('mars', 'venus')).toBeGreaterThan(2);
  });
});

describe('typoBudget', () => {
  it('allows no typos for short answers and two for long ones', () => {
    expect(typoBudget(2)).toBe(0);
    expect(typoBudget(5)).toBe(1);
    expect(typoBudget(9)).toBe(2);
  });
});

describe('matchAnswer', () => {
  it('matches exact answers case-insensitively', () => {
    const result = matchAnswer('jupiter', pool);
    expect(result?.entity.label).toBe('Jupiter');
    expect(result?.exact).toBe(true);
  });

  it('matches curated aliases', () => {
    expect(matchAnswer('USA', pool)?.entity.label).toBe('United States');
    expect(matchAnswer('einstein', pool)?.entity.label).toBe('Albert Einstein');
    expect(matchAnswer('ivory coast', pool)?.entity.label).toBe('Côte d’Ivoire');
    expect(matchAnswer('sgt pepper', pool)?.entity.label).toBe(
      'Sgt. Pepper’s Lonely Hearts Club Band',
    );
  });

  it('accepts a single typo on a long answer', () => {
    expect(matchAnswer('einstien', pool)?.entity.label).toBe('Albert Einstein');
  });

  it('rejects an anagram of a two-letter answer', () => {
    expect(matchAnswer('oi', pool)).toBeNull();
  });

  it('rejects outright nonsense', () => {
    expect(matchAnswer('zzzzzz', pool)).toBeNull();
    expect(matchAnswer('   ', pool)).toBeNull();
  });
});
