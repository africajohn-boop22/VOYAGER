import { SPARQL_TEMPLATES } from '../data/sparql.js';
import { LOCAL_PROMPTS } from '../data/prompts/index.js';
import { normalizeText } from './fuzzy.js';

const ENDPOINT = 'https://query.wikidata.org/sparql';
const CACHE_KEY = 'voyager_sparql_v1';
const CACHE_TTL = 24 * 60 * 60 * 1000;
const FETCH_TIMEOUT = 4500;
const BUFFER_TARGET = 2;
const FAILURE_COOLDOWN = 60 * 1000;

function readCache() {
  try {
    const parsed = JSON.parse(localStorage.getItem(CACHE_KEY) || '{}');
    return parsed && typeof parsed === 'object' ? parsed : {};
  } catch {
    return {};
  }
}

function writeCache(cache) {
  try {
    const entries = Object.entries(cache)
      .sort((a, b) => b[1].ts - a[1].ts)
      .slice(0, 24);
    localStorage.setItem(CACHE_KEY, JSON.stringify(Object.fromEntries(entries)));
  } catch {
    /* storage unavailable — cache stays in memory only */
  }
}

/**
 * Union a live pool with the curated bank for the same question. SPARQL views
 * are often incomplete (missing recent winners, renames, or weakly-linked
 * items); merging the curated entities guarantees a correct answer is never
 * rejected just because the live view lacks it.
 */
function mergeLocalEntities(template, entities) {
  const local =
    LOCAL_PROMPTS.find((prompt) => prompt.id === template.localId) ??
    LOCAL_PROMPTS.find((prompt) => prompt.q === template.q);
  if (!local) return entities;

  const seen = new Set(entities.map((entity) => normalizeText(entity.label)));
  for (const entity of local.entities) {
    const key = normalizeText(entity.label);
    if (!key || seen.has(key)) continue;
    seen.add(key);
    entities.push({
      label: entity.label,
      sitelinks: entity.sitelinks,
      aliases: entity.aliases ?? [],
    });
  }

  return entities;
}

/**
 * Live Wikidata pool manager.
 *
 * Never blocks gameplay: `takePrompt()` is synchronous and only ever returns a
 * buffered or cached prompt. Everything else happens in the background.
 */
export class WikidataPools {
  constructor() {
    // M1 ships offline-first. The curated banks are complete and instant; the
    // source button opts into live Wikidata pools once the player asks for them.
    this.enabled = false;
    this.genre = 'ALL';
    this.buffer = [];
    this.pending = false;
    this.generation = 0;
    this.usedIds = new Set();
    this.failedUntil = 0;
    this.cache = readCache();
    this.onChange = null;
  }

  setEnabled(enabled) {
    if (this.enabled === enabled) return;
    this.enabled = enabled;
    this.buffer = [];
    this.generation += 1;
    this.usedIds.clear();
    if (enabled) this.warmUp();
    this.onChange?.();
  }

  setGenre(genre) {
    if (this.genre === genre) return;
    this.genre = genre;
    this.buffer = [];
    this.generation += 1;
    this.usedIds.clear();
    if (this.enabled) this.warmUp();
    this.onChange?.();
  }

  statusLabel() {
    if (!this.enabled) return 'Offline archive';
    if (this.buffer.length > 0) {
      return `${this.buffer.length} live sector${this.buffer.length === 1 ? '' : 's'} ready`;
    }
    if (typeof navigator !== 'undefined' && navigator.onLine === false) {
      return 'No connection · using offline bank';
    }
    if (Date.now() < this.failedUntil) {
      return 'Live archive unavailable · using offline bank';
    }
    return 'Indexing live pools…';
  }

  pickTemplate() {
    const pool =
      this.genre === 'ALL'
        ? SPARQL_TEMPLATES
        : SPARQL_TEMPLATES.filter((t) => t.genre === this.genre);
    const usable = pool.length ? pool : SPARQL_TEMPLATES;

    let unused = usable.filter((t) => !this.usedIds.has(t.id));
    if (unused.length === 0) {
      this.usedIds.clear();
      unused = usable;
    }
    const chosen = unused[Math.floor(Math.random() * unused.length)];
    this.usedIds.add(chosen.id);
    return chosen;
  }

  cachedPrompt(template) {
    const entry = this.cache[template.id];
    if (!entry || Date.now() - entry.ts > CACHE_TTL) return null;
    return this.buildPrompt(template, entry.entities);
  }

  buildPrompt(template, rows) {
    const seen = new Set();
    const entities = [];

    for (const [label, sitelinks] of rows) {
      const clean = String(label || '').trim();
      if (!clean || /^Q\d+$/.test(clean) || clean.length > 44) continue;
      const key = normalizeText(clean);
      if (!key || seen.has(key)) continue;
      seen.add(key);
      entities.push({ label: clean, sitelinks: Number(sitelinks) || 0, aliases: [] });
    }

    // A live SPARQL view is often incomplete (missing recent award winners,
    // renames, or items without a sitelink), so union it with the curated bank.
    mergeLocalEntities(template, entities);

    if (entities.length < 6) return null;
    entities.sort((a, b) => b.sitelinks - a.sitelinks);

    return {
      id: template.id,
      genre: template.genre,
      icon: template.icon,
      q: template.q,
      hint: template.hint,
      entities,
      source: 'WIKIDATA',
    };
  }

  async fetchTemplate(template, generation) {
    const controller = new AbortController();
    const timer = setTimeout(() => controller.abort(), FETCH_TIMEOUT);

    try {
      const url = `${ENDPOINT}?format=json&query=${encodeURIComponent(template.sparql)}`;
      const res = await fetch(url, {
        headers: { Accept: 'application/sparql-results+json' },
        signal: controller.signal,
      });
      if (!res.ok) throw new Error(`SPARQL ${res.status}`);
      const json = await res.json();
      if (generation !== this.generation) return null;

      const bindings = json?.results?.bindings ?? [];
      const rows = bindings.map((row) => [
        row.itemLabel?.value ?? '',
        row.sitelinks?.value ?? '0',
      ]);

      const prompt = this.buildPrompt(template, rows);
      if (prompt) {
        this.cache[template.id] = {
          ts: Date.now(),
          entities: prompt.entities.map((e) => [e.label, e.sitelinks]),
        };
        writeCache(this.cache);
      }
      return prompt;
    } catch {
      this.failedUntil = Date.now() + FAILURE_COOLDOWN;
      return null;
    } finally {
      clearTimeout(timer);
    }
  }

  async warmUp() {
    if (!this.enabled || this.pending) return;
    if (navigator.onLine === false) return;
    if (Date.now() < this.failedUntil) return;

    this.pending = true;
    const generation = this.generation;
    this.onChange?.();

    while (
      this.enabled &&
      generation === this.generation &&
      this.buffer.length < BUFFER_TARGET
    ) {
      const template = this.pickTemplate();
      const prompt = this.cachedPrompt(template) || (await this.fetchTemplate(template, generation));
      if (generation !== this.generation) break;
      if (!prompt) break;
      const duplicate = this.buffer.some((p) => p.id === prompt.id);
      if (!duplicate) this.buffer.push(prompt);
    }

    this.pending = false;
    this.onChange?.();
  }

  /**
   * Synchronous take. Returns a buffered prompt, else a cached prompt, else
   * null (gameplay falls straight through to the offline bank).
   */
  takePrompt() {
    if (!this.enabled) return null;

    if (this.buffer.length > 0) {
      const next = this.buffer.shift();
      this.warmUp();
      return next;
    }

    const template = this.pickTemplate();
    const cached = this.cachedPrompt(template);
    if (cached) {
      this.warmUp();
      return cached;
    }

    this.warmUp();
    return null;
  }
}
