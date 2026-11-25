import { describe, expect, it } from 'vitest';
import { existsSync, readFileSync, statSync } from 'node:fs';
import { dirname, resolve } from 'node:path';
import { fileURLToPath } from 'node:url';
import { COSMIC_WAYPOINTS } from '../src/data/waypoints.js';

const ROOT = resolve(dirname(fileURLToPath(import.meta.url)), '..');
const doc = JSON.parse(readFileSync(resolve(ROOT, 'src/data/imagery.json'), 'utf8'));

describe('bundled NASA imagery', () => {
  it('has an entry for every waypoint', () => {
    for (const wp of COSMIC_WAYPOINTS) {
      const entry = doc.waypoints[wp.id];
      expect(entry, `missing imagery for ${wp.id}`).toBeTruthy();
      expect(entry.path).toBe(`/img/waypoints/${wp.id}.jpg`);
      expect(entry.credit.length).toBeGreaterThan(0);
    }
  });

  it('ships a real, non-trivial photograph for every waypoint', () => {
    for (const wp of COSMIC_WAYPOINTS) {
      const file = resolve(ROOT, 'public', doc.waypoints[wp.id].path.replace(/^\//, ''));
      expect(existsSync(file), `missing file ${file}`).toBe(true);
      expect(statSync(file).size).toBeGreaterThan(4096);
    }
  });

  it('records provenance for each image', () => {
    for (const wp of COSMIC_WAYPOINTS) {
      const entry = doc.waypoints[wp.id];
      expect(entry.source).toMatch(/^https:\/\/images-assets\.nasa\.gov\//);
      expect(entry.nasaId).toBeTruthy();
      expect(['JPL', 'JSC', 'GSFC', 'NASA']).toContain(entry.center);
    }
  });
});
