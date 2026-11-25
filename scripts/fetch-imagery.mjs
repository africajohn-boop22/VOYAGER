#!/usr/bin/env node
/**
 * Populate public/img/waypoints/*.jpg from the NASA Image and Video Library,
 * then write the credit metadata consumed by src/data/imagery.json.
 *
 *   npm run fetch:imagery            # fill in missing photos
 *   npm run fetch:imagery -- --force # re-download everything
 *
 * The app always has a procedural fallback, so a failed download is cosmetic,
 * never fatal. Images are public-domain NASA / ESA press assets; see CREDITS.md.
 */
import { mkdir, readFile, stat, writeFile } from 'node:fs/promises';
import { dirname, resolve } from 'node:path';
import { fileURLToPath } from 'node:url';
import { COSMIC_WAYPOINTS } from '../src/data/waypoints.js';

const ROOT = resolve(dirname(fileURLToPath(import.meta.url)), '..');
const IMAGE_DIR = resolve(ROOT, 'public/img/waypoints');
const IMAGERY_JSON = resolve(ROOT, 'src/data/imagery.json');
const ENDPOINT = 'https://images-api.nasa.gov/search';
const FORCE = process.argv.includes('--force');

const ASSET_PREFERENCE = ['~medium.jpg', '~small.jpg', '~large.jpg', '~orig.jpg', '~thumb.jpg'];

const sleep = (ms) => new Promise((done) => setTimeout(done, ms));

async function fetchJson(url) {
  const res = await fetch(url, { headers: { Accept: 'application/json' } });
  if (!res.ok) throw new Error(`HTTP ${res.status} for ${url}`);
  return res.json();
}

function chooseAsset(hrefs) {
  for (const suffix of ASSET_PREFERENCE) {
    const hit = hrefs.find((href) => href.endsWith(suffix));
    if (hit) return hit;
  }
  return null;
}

function queryVariants(wp) {
  const words = String(wp.nasaQuery || wp.name).trim().split(/\s+/);
  const variants = [wp.nasaQuery, words.slice(0, 2).join(' '), words[0]];
  return [...new Set(variants.filter(Boolean))];
}

async function findPhoto(wp) {
  for (const query of queryVariants(wp)) {
    const url = `${ENDPOINT}?q=${encodeURIComponent(query)}&media_type=image&page_size=10`;
    const search = await fetchJson(url);
    const items = search?.collection?.items ?? [];
    if (!items.length) continue;

    for (const item of items.slice(0, 8)) {
      try {
        if (!item?.href) continue;
        const manifest = await fetchJson(item.href);
        const entries = Array.isArray(manifest)
          ? manifest
          : (manifest?.collection?.items ?? []);
        const hrefs = entries
          .map((entry) => (typeof entry === 'string' ? entry : entry?.href))
          .filter((href) => typeof href === 'string')
          .map((href) => href.replace(/^http:\/\//i, 'https://'));

        const thumbnail = item.links?.[0]?.href?.replace(/^http:\/\//i, 'https://');
        if (thumbnail?.toLowerCase().endsWith('.jpg')) hrefs.push(thumbnail);

        const asset = chooseAsset(hrefs);
        if (!asset) continue;

        const meta = item.data?.[0] ?? {};
        return {
          asset,
          title: meta.title ?? wp.name,
          center: meta.center ?? 'NASA',
          nasaId: meta.nasa_id ?? null,
          credit: [meta.center, meta.title].filter(Boolean).join(' · ') || 'NASA',
        };
      } catch {
        /* try the next search result */
      }
    }
  }

  return null;
}

async function download(url, destination) {
  const res = await fetch(url);
  if (!res.ok) throw new Error(`HTTP ${res.status}`);
  const type = res.headers.get('content-type') ?? '';
  if (!type.startsWith('image/')) throw new Error(`not an image (${type})`);

  const bytes = Buffer.from(await res.arrayBuffer());
  if (bytes.byteLength < 4096) throw new Error('image too small');

  await writeFile(destination, bytes);
  return bytes.byteLength;
}

async function existingSize(path) {
  try {
    const info = await stat(path);
    return info.size;
  } catch {
    return 0;
  }
}

async function readExistingMetadata() {
  try {
    return JSON.parse(await readFile(IMAGERY_JSON, 'utf8'));
  } catch {
    return { waypoints: {} };
  }
}

async function main() {
  await mkdir(IMAGE_DIR, { recursive: true });

  const existing = await readExistingMetadata();
  const waypoints = { ...(existing.waypoints ?? {}) };
  const failures = [];

  console.log(`\nVOYAGER · harvesting ${COSMIC_WAYPOINTS.length} NASA waypoint images\n`);

  for (const [index, wp] of COSMIC_WAYPOINTS.entries()) {
    const label = `${String(index + 1).padStart(2, '0')}/${COSMIC_WAYPOINTS.length} ${wp.name}`;
    const destination = resolve(IMAGE_DIR, `${wp.id}.jpg`);

    if (!FORCE) {
      const size = await existingSize(destination);
      if (size > 4096) {
        const previous = waypoints[wp.id];
        if (previous?.path) {
          console.log(`  ✓ ${label} — already bundled (${Math.round(size / 1024)} KB)`);
          continue;
        }
        waypoints[wp.id] = {
          path: `/img/waypoints/${wp.id}.jpg`,
          credit: wp.credit,
          title: wp.name,
          nasaId: null,
        };
        console.log(`  ✓ ${label} — file present, metadata repaired`);
        continue;
      }
    }

    try {
      const found = await findPhoto(wp);
      if (!found) throw new Error('no suitable image result');

      const bytes = await download(found.asset, destination);
      waypoints[wp.id] = {
        path: `/img/waypoints/${wp.id}.jpg`,
        source: found.asset,
        credit: found.credit,
        title: found.title,
        center: found.center,
        nasaId: found.nasaId,
        harvestedAt: new Date().toISOString().slice(0, 10),
      };
      console.log(
        `  ✓ ${label} — ${Math.round(bytes / 1024)} KB · ${found.title.slice(0, 58)}`,
      );
    } catch (error) {
      failures.push({ id: wp.id, name: wp.name, error: error.message });
      console.warn(`  ✗ ${label} — ${error.message}`);
    }

    await sleep(350);
  }

  const payload = {
    _comment:
      'Generated by `npm run fetch:imagery` from the NASA Image and Video Library. Safe to commit.',
    generatedAt: new Date().toISOString(),
    waypoints,
  };
  await writeFile(IMAGERY_JSON, `${JSON.stringify(payload, null, 2)}\n`, 'utf8');

  const bundled = Object.keys(waypoints).length;
  console.log(`\nBundled ${bundled}/${COSMIC_WAYPOINTS.length} waypoint photographs.`);

  if (failures.length) {
    console.log('Missing (procedural fallback will be used):');
    for (const failure of failures) console.log(`  · ${failure.name} — ${failure.error}`);
    process.exitCode = 1;
  }
}

main().catch((error) => {
  console.error(error);
  process.exitCode = 1;
});
