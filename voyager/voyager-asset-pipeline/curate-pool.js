import fs from 'node:fs/promises';
import path from 'node:path';

const NASA_SEARCH_URL = 'https://images-api.nasa.gov/search';
const WIKIMEDIA_API_URL = 'https://commons.wikimedia.org/w/api.php';
const USER_AGENT = 'VoyagerSpaceAssetPipeline/1.4 (curation pool preview)';

const PATHS = {
  waypoints: path.resolve('waypoints.seed.json'),
  feedback: path.resolve('curation-feedback.json'),
  poolOut: path.resolve('output/candidates-pool.json'),
  previewsDir: path.resolve('output/pool-previews'),
  spaceDir: path.resolve('output/space'),
  manifest: path.resolve('output/assets-manifest.json')
};

async function loadJson(filePath, fallback) {
  try {
    const raw = await fs.readFile(filePath, 'utf8');
    return JSON.parse(raw.replace(/^\uFEFF/, ''));
  } catch {
    return fallback;
  }
}

async function fetchJson(url, timeoutMs = 15000) {
  const controller = new AbortController();
  const timer = setTimeout(() => controller.abort(), timeoutMs);
  try {
    const res = await fetch(url, {
      signal: controller.signal,
      headers: { 'User-Agent': USER_AGENT, Accept: 'application/json' }
    });
    if (!res.ok) throw new Error(`HTTP ${res.status}`);
    return await res.json();
  } finally {
    clearTimeout(timer);
  }
}

async function downloadBuffer(url, timeoutMs = 20000) {
  const controller = new AbortController();
  const timer = setTimeout(() => controller.abort(), timeoutMs);
  try {
    const res = await fetch(url, {
      signal: controller.signal,
      headers: { 'User-Agent': USER_AGENT, Accept: 'image/*,*/*;q=0.8' }
    });
    if (!res.ok) throw new Error(`HTTP ${res.status}`);
    return Buffer.from(await res.arrayBuffer());
  } finally {
    clearTimeout(timer);
  }
}

async function resolveCandidateUrl(candidate) {
  if (candidate.imageUrl) return candidate.imageUrl;
  if (!candidate.manifestHref) return null;

  const files = await fetchJson(candidate.manifestHref);
  if (!Array.isArray(files)) return null;

  const urls = files
    .map((entry) => (typeof entry === 'string' ? entry : entry?.href))
    .filter((u) => typeof u === 'string' && /^https?:\/\//i.test(u));

  const preferred = urls
    .filter((u) => !/\.tif(f)?($|\?)/i.test(u))
    .filter((u) => /\.(jpe?g|png)($|\?)/i.test(u))
    .sort((a, b) => {
      const rank = (u) =>
        /~(medium|large|orig)/i.test(u) && !/~(thumb|small)/i.test(u) ? 2 :
        !/~(thumb|small)/i.test(u) ? 1 : 0;
      return rank(b) - rank(a);
    });

  return preferred[0] || urls.find((u) => /\.(jpe?g|png|webp)($|\?)/i.test(u)) || null;
}

function sanitizeSlug(str) {
  return String(str || 'item')
    .replace(/[^a-zA-Z0-9_-]+/g, '_')
    .replace(/^_+|_+$/g, '')
    .slice(0, 48) || 'item';
}

async function downloadPreviewForWaypoint(wpId, candidates) {
  const dir = path.join(PATHS.previewsDir, wpId);
  await fs.mkdir(dir, { recursive: true });

  console.log(`\nDownloading previews for [${wpId}] -> ${dir}`);
  for (const c of candidates || []) {
    try {
      const url = await resolveCandidateUrl(c);
      if (!url) {
        console.log(`  #${c.index} ${c.id}: no image URL`);
        continue;
      }
      const buf = await downloadBuffer(url);
      const ext = url.toLowerCase().includes('.png') ? 'png' : 'jpg';
      const fileName = `#${c.index}-${sanitizeSlug(c.id)}.${ext}`;
      const outPath = path.join(dir, fileName);
      await fs.writeFile(outPath, buf);
      console.log(`  #${c.index} saved -> ${fileName} (${Math.round(buf.length / 1024)} KB)`);
    } catch (err) {
      console.log(`  #${c.index} ${c.id}: failed (${err.message})`);
    }
  }
}

function scoreCandidate(text, id, waypoint, feedback) {
  if (feedback.rejectedIds?.includes(id)) return -999;
  if (feedback.approvedIds?.includes(id)) return 999;

  const lower = (text || '').toLowerCase();
  let score = 50;

  for (const bad of waypoint.avoidKeywords || []) {
    if (lower.includes(bad.toLowerCase())) score -= 35;
  }
  for (const learnedBad of feedback.learnedAvoidKeywords || []) {
    if (lower.includes(learnedBad.toLowerCase())) score -= 25;
  }
  for (const good of waypoint.preferKeywords || []) {
    if (lower.includes(good.toLowerCase())) score += 12;
  }
  for (const learnedGood of feedback.learnedPreferKeywords || []) {
    if (lower.includes(learnedGood.toLowerCase())) score += 10;
  }

  return score;
}

async function gatherPoolForWaypoint(waypoint, feedback, poolSize = 10) {
  const pool = [];
  const seen = new Set();

  try {
    const u = new URL(NASA_SEARCH_URL);
    u.searchParams.set('q', waypoint.query);
    u.searchParams.set('media_type', 'image');
    const data = await fetchJson(u.toString());
    for (const item of data?.collection?.items || []) {
      const meta = item?.data?.[0] || {};
      const id = meta.nasa_id;
      if (!id || seen.has(id)) continue;
      seen.add(id);

      const kw = Array.isArray(meta.keywords) ? meta.keywords.join(' ') : '';
      const combined = `${meta.title || ''} ${meta.description || ''} ${kw}`;
      const score = scoreCandidate(combined, id, waypoint, feedback);
      if (score <= -500) continue;

      pool.push({
        index: 0,
        source: 'nasa',
        id,
        title: meta.title || '',
        manifestHref: item?.href || null,
        score,
        status: feedback.approvedIds?.includes(id) ? 'approved' : 'unreviewed'
      });
    }
  } catch {}

  try {
    const u = new URL(WIKIMEDIA_API_URL);
    u.searchParams.set('action', 'query');
    u.searchParams.set('format', 'json');
    u.searchParams.set('origin', '*');
    u.searchParams.set('generator', 'search');
    u.searchParams.set('gsrsearch', waypoint.query);
    u.searchParams.set('gsrnamespace', '6');
    u.searchParams.set('gsrlimit', '10');
    u.searchParams.set('prop', 'imageinfo');
    u.searchParams.set('iiprop', 'url|size|mime');

    const data = await fetchJson(u.toString());
    for (const page of Object.values(data?.query?.pages || {})) {
      const title = page?.title || '';
      const id = title.replace(/^File:/i, '');
      if (!id || seen.has(id)) continue;
      seen.add(id);

      const info = page?.imageinfo?.[0];
      if (!info?.url) continue;
      if (!['image/jpeg', 'image/png'].includes((info.mime || '').toLowerCase())) continue;
      if ((info.width || 0) < 750 || (info.height || 0) < 550) continue;

      const score = scoreCandidate(title, id, waypoint, feedback);
      if (score <= -500) continue;

      pool.push({
        index: 0,
        source: 'wikimedia',
        id,
        title,
        imageUrl: info.url,
        width: info.width,
        height: info.height,
        score,
        status: feedback.approvedIds?.includes(id) ? 'approved' : 'unreviewed'
      });
    }
  } catch {}

  return pool
    .sort((a, b) => b.score - a.score)
    .slice(0, poolSize)
    .map((entry, idx) => ({ ...entry, index: idx + 1 }));
}

function extractNoiseTokens(title) {
  const stopWords = new Set([
    'the', 'and', 'for', 'with', 'from', 'of', 'in', 'on', 'to', 'a', 'an',
    'file', 'jpg', 'jpeg', 'png', 'image', 'view', 'space', 'nasa'
  ]);
  return (title || '')
    .toLowerCase()
    .replace(/[^a-z0-9\s-]/g, ' ')
    .split(/\s+/)
    .filter((w) => w.length >= 4 && !stopWords.has(w));
}

async function run() {
  const args = process.argv.slice(2);
  const waypoints = await loadJson(PATHS.waypoints, []);
  const feedback = await loadJson(PATHS.feedback, {
    approvedIds: [],
    rejectedIds: [],
    learnedAvoidKeywords: ['stamp', 'postage', 'blur', 'diagram', 'chart', 'patch', 'logo'],
    learnedPreferKeywords: []
  });

  if (args[0] === 'build') {
    const pools = {};
    for (const wp of waypoints) {
      pools[wp.id] = await gatherPoolForWaypoint(wp, feedback, 10);
      console.log(`[${wp.id}] -> ${pools[wp.id].length} candidates in pool`);
    }
    await fs.mkdir(path.dirname(PATHS.poolOut), { recursive: true });
    await fs.writeFile(PATHS.poolOut, JSON.stringify({ generatedAt: new Date().toISOString(), pools }, null, 2), 'utf8');
    console.log(`\nSaved candidate pools to ${PATHS.poolOut}`);
    return;
  }

  if (args[0] === 'preview' && args[1]) {
    const poolData = await loadJson(PATHS.poolOut, { pools: {} });
    if (args[1] === 'all') {
      for (const [wpId, list] of Object.entries(poolData.pools || {})) {
        await downloadPreviewForWaypoint(wpId, list);
      }
    } else {
      const list = poolData.pools?.[args[1]] || [];
      await downloadPreviewForWaypoint(args[1], list);
    }
    return;
  }

  if (args[0] === 'list' && args[1]) {
    const poolData = await loadJson(PATHS.poolOut, { pools: {} });
    const list = poolData.pools?.[args[1]] || [];
    console.log(`\nCandidates for [${args[1]}]:`);
    for (const c of list) {
      console.log(`  #${c.index} | score=${c.score} | [${c.source}] ${c.id} — ${c.title}`);
    }
    return;
  }

  if ((args[0] === 'approve' || args[0] === 'reject') && args[1] && args[2]) {
    const action = args[0];
    const wpId = args[1];
    const target = args[2];
    const poolData = await loadJson(PATHS.poolOut, { pools: {} });
    const list = poolData.pools?.[wpId] || [];

    const num = Number(target);
    const chosen = Number.isInteger(num) && num >= 1
      ? list.find((c) => c.index === num)
      : list.find((c) => c.id === target);

    const candidateId = chosen?.id || target;
    feedback.approvedIds = feedback.approvedIds || [];
    feedback.rejectedIds = feedback.rejectedIds || [];
    feedback.learnedAvoidKeywords = feedback.learnedAvoidKeywords || [];
    feedback.learnedPreferKeywords = feedback.learnedPreferKeywords || [];

    if (action === 'approve') {
      if (!feedback.approvedIds.includes(candidateId)) feedback.approvedIds.push(candidateId);
      feedback.rejectedIds = feedback.rejectedIds.filter((x) => x !== candidateId);
      for (const tok of extractNoiseTokens(chosen?.title || '').slice(0, 2)) {
        if (!feedback.learnedPreferKeywords.includes(tok)) feedback.learnedPreferKeywords.push(tok);
      }
      console.log(`Approved [${wpId}]: ${candidateId}`);
    } else {
      if (!feedback.rejectedIds.includes(candidateId)) feedback.rejectedIds.push(candidateId);
      feedback.approvedIds = feedback.approvedIds.filter((x) => x !== candidateId);
      for (const tok of extractNoiseTokens(chosen?.title || '').slice(0, 2)) {
        if (!feedback.learnedAvoidKeywords.includes(tok)) feedback.learnedAvoidKeywords.push(tok);
      }
      console.log(`Rejected [${wpId}]: ${candidateId} (updated learnedAvoidKeywords)`);
    }

    await fs.writeFile(PATHS.feedback, JSON.stringify(feedback, null, 2), 'utf8');
    return;
  }

  console.log('Usage:');
  console.log('  node curate-pool.js build');
  console.log('  node curate-pool.js preview <waypoint-id | all>');
  console.log('  node curate-pool.js list <waypoint-id>');
  console.log('  node curate-pool.js approve <waypoint-id> <pool-# or id>');
  console.log('  node curate-pool.js reject  <waypoint-id> <pool-# or id>');
}

run().catch((err) => {
  console.error(err);
  process.exitCode = 1;
});