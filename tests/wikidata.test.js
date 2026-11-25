import { describe, expect, it } from 'vitest';
import { SPARQL_TEMPLATES } from '../src/data/sparql.js';
import { LOCAL_PROMPTS } from '../src/data/prompts/index.js';
import { WikidataPools } from '../src/game/wikidata.js';

const pools = new WikidataPools();

function template(id) {
  return SPARQL_TEMPLATES.find((entry) => entry.id === id);
}

describe('live Wikidata pools', () => {
  it('start offline so the first prompt is instant', () => {
    expect(pools.enabled).toBe(false);
    expect(pools.statusLabel()).toBe('Offline archive');
  });

  it('every live template is backed by a curated bank', () => {
    for (const entry of SPARQL_TEMPLATES) {
      expect(
        LOCAL_PROMPTS.some((prompt) => prompt.id === entry.localId),
        `${entry.id} has no local bank`,
      ).toBe(true);
    }
  });

  it('merges the curated bank into an incomplete live view', () => {
    // A stale SPARQL result that only knows the very first Best Picture winner.
    const prompt = pools.buildPrompt(template('wd-oscar-best-picture'), [['Wings', 100]]);
    const labels = prompt.entities.map((entity) => entity.label);
    expect(labels).toContain('Wings');
    expect(labels).toContain('Anora');
    expect(labels.length).toBeGreaterThanOrEqual(97);
  });

  it('ranks the merged pool by sitelinks', () => {
    const prompt = pools.buildPrompt(template('wd-chemical-elements'), []);
    const counts = prompt.entities.map((entity) => entity.sitelinks);
    expect(counts).toEqual([...counts].sort((a, b) => b - a));
    expect(prompt.source).toBe('WIKIDATA');
  });
});
