import imageryDoc from '../data/imagery.json';
import { fallbackImage } from '../data/waypoints.js';

const SEARCH_ENDPOINT = 'https://images-api.nasa.gov/search';
const CACHE_KEY = 'voyager_nasa_v1';
const CACHE_TTL = 12 * 60 * 60 * 1000;
const TIMEOUT = 5000;

const memory = new Map();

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
      .slice(0, 40);
    localStorage.setItem(CACHE_KEY, JSON.stringify(Object.fromEntries(entries)));
  } catch {
    /* ignore */
  }
}

function harvested(wp) {
  return imageryDoc?.waypoints?.[wp.id] ?? null;
}

/** Candidate image URLs in priority order: local photo, live photo, procedural. */
export function imageCandidates(wp) {
  const local = harvested(wp);
  const urls = [];
  if (local?.path) urls.push(local.path);
  urls.push(fallbackImage(wp));
  return urls;
}

export function creditFor(wp) {
  const doc = harvested(wp);
  if (!doc) return wp.credit;
  const center = doc.center || 'NASA';
  return /^NASA/i.test(center) ? center : `NASA · ${center}`;
}

async function fetchJson(url, signal) {
  const res = await fetch(url, { signal });
  if (!res.ok) throw new Error(`NASA ${res.status}`);
  return res.json();
}

function pickAsset(assets) {
  const wanted = ['~large.jpg', '~medium.jpg', '~orig.jpg', '~small.jpg', '~thumb.jpg'];
  for (const suffix of wanted) {
    const hit = assets.find((href) => href.endsWith(suffix));
    if (hit) return hit;
  }
  return null;
}

function queryVariants(wp) {
  const words = String(wp.nasaQuery || wp.name).trim().split(/\s+/);
  return [...new Set([wp.nasaQuery, words.slice(0, 2).join(' '), words[0]].filter(Boolean))];
}

/**
 * Resolve a live NASA photo for a waypoint. Returns null on any failure —
 * callers fall back to the bundled local photograph.
 */
export async function fetchWaypointImage(wp) {
  if (memory.has(wp.id)) return memory.get(wp.id);

  const cache = readCache();
  const cached = cache[wp.id];
  if (cached && Date.now() - cached.ts < CACHE_TTL) {
    memory.set(wp.id, cached.value);
    return cached.value;
  }

  const controller = new AbortController();
  const timer = setTimeout(() => controller.abort(), TIMEOUT);

  try {
    for (const query of queryVariants(wp)) {
      const searchUrl = `${SEARCH_ENDPOINT}?q=${encodeURIComponent(query)}&media_type=image&page_size=6`;
      const search = await fetchJson(searchUrl, controller.signal);
      const items = search?.collection?.items ?? [];

      for (const item of items) {
        if (!item?.href) continue;
        const manifest = await fetchJson(item.href, controller.signal);
        const entries = Array.isArray(manifest)
          ? manifest
          : (manifest?.collection?.items ?? []);
        const assets = entries
          .map((entry) => (typeof entry === 'string' ? entry : entry?.href))
          .filter(Boolean)
          .map((href) => href.replace(/^http:\/\//i, 'https://'));
        const thumbnail = item.links?.[0]?.href?.replace(/^http:\/\//i, 'https://');
        if (thumbnail) assets.push(thumbnail);

        const asset = pickAsset(assets);
        if (!asset) continue;

        const meta = item.data?.[0] ?? {};
        const value = {
          url: asset,
          credit: [meta.center, meta.title].filter(Boolean).join(' · ') || wp.credit,
          nasaId: meta.nasa_id ?? null,
        };
        memory.set(wp.id, value);
        cache[wp.id] = { ts: Date.now(), value };
        writeCache(cache);
        return value;
      }
    }
  } catch {
    /* network failure — local photograph remains in charge */
  } finally {
    clearTimeout(timer);
  }

  memory.set(wp.id, null);
  return null;
}
