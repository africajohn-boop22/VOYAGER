import { describe, expect, it } from 'vitest';
import {
  GENRES,
  LOCAL_PROMPTS,
  promptsForGenre,
  shuffled,
} from '../src/data/prompts/index.js';
import { matchAnswer } from '../src/game/fuzzy.js';
import { classifyEntity } from '../src/game/rarity.js';

describe('offline prompt bank', () => {
  it('ships every genre with at least one prompt', () => {
    for (const genre of GENRES) {
      expect(promptsForGenre(genre).length).toBeGreaterThan(0);
    }
  });

  it('has a healthy number of banks', () => {
    expect(LOCAL_PROMPTS.length).toBeGreaterThanOrEqual(14);
  });

  it('every prompt has a valid shape and a usable pool', () => {
    for (const prompt of LOCAL_PROMPTS) {
      expect(prompt.id).toBeTruthy();
      expect(prompt.q.length).toBeGreaterThan(8);
      expect(prompt.hint.length).toBeGreaterThan(10);
      expect(prompt.entities.length).toBeGreaterThanOrEqual(5);
      expect(prompt.source).toBe('LOCAL');

      const labels = new Set();
      for (const entity of prompt.entities) {
        expect(entity.label.trim()).toBe(entity.label);
        expect(entity.label.length).toBeGreaterThan(0);
        expect(Number.isFinite(entity.sitelinks)).toBe(true);
        expect(labels.has(entity.label)).toBe(false);
        labels.add(entity.label);
      }
    }
  });

  it('sorts every pool by popularity (rarity ranking)', () => {
    for (const prompt of LOCAL_PROMPTS) {
      for (let i = 1; i < prompt.entities.length; i += 1) {
        expect(prompt.entities[i - 1].sitelinks).toBeGreaterThanOrEqual(
          prompt.entities[i].sitelinks,
        );
      }
    }
  });

  it('accepts every canonical label in its own pool', () => {
    for (const prompt of LOCAL_PROMPTS) {
      for (const entity of prompt.entities) {
        const result = matchAnswer(entity.label, prompt.entities);
        expect(result?.entity.label, `${prompt.id} → ${entity.label}`).toBe(entity.label);
      }
    }
  });

  it('spans the full rarity band on large pools', () => {
    const countries = LOCAL_PROMPTS.find((p) => p.id === 'countries');
    expect(countries.entities.length).toBeGreaterThan(180);

    const tiers = new Set(
      countries.entities.map((entity) => classifyEntity(entity, countries.entities).tierLevel),
    );
    expect([...tiers].sort()).toEqual([1, 2, 3, 4, 5]);
  });
});

describe('shuffled', () => {
  it('returns a new array with the same members', () => {
    const input = [1, 2, 3, 4, 5];
    const output = shuffled(input, () => 0.42);
    expect(output).not.toBe(input);
    expect([...output].sort()).toEqual(input);
  });
});
