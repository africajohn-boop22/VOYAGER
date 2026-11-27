import fs from 'node:fs/promises';
import path from 'node:path';

const NASA_SEARCH_URL = 'https://images-api.nasa.gov/search';
const NASA_APOD_URL = 'https://api.nasa.gov/planetary/apod';
const WIKIMEDIA_API_URL = 'https://commons.wikimedia.org/w/api.php';
const USER_AGENT = 'VoyagerSpaceAssetPipeline/1.8 (manifest metadata + curation feedback)';

const GLOBAL_AVOID_KEYWORDS = [
  'cleanroom', 'factory', 'engineer', 'technician', 'laboratory', 'lab',
  'assembly', 'testing', 'hardware', 'mockup', 'facility', 'launch pad',
  'projection', 'equirectangular', 'mercator', 'infographic', 'schematic',
  'diagram', 'chart', 'graph', 'stamp', 'postage', 'patch', 'logo'
];

const RENDER_AND_TELESCOPE_BOOST = [
  'render', 'rendered', '3d', 'digital', 'artwork', 'artist', 'concept', 'cg',
  'hubble', 'webb', 'jwst', 'chandra', 'spitzer', 'telescope', 'observatory'
];

const DEFAULT_CONFIG = {
  waypointsPath: path.resolve('waypoints.seed.json'),
  feedbackPath: path.resolve('curation-feedback.json'),
  outputDir: path.resolve('output/space'),
  manifestPath: path.resolve('output/assets-manifest.json'),
  nasaApiKey: process.env.NASA_API_KEY || 'DEMO_KEY',
  apodBatchCount: 35,
  minWidth: 750,
  minHeight: 550,
  candidatesPerWaypoint: 10,
  downloadAssets: true,
  requestTimeoutMs: 15000
};

function parseArgs(argv) {
  const dryRun = argv.includes('--dry-run');
  return {
    ...DEFAULT_CONFIG,
    downloadAssets: !dryRun
  };
}

async function loadJsonSafe(filePath, fallback) {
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
      headers: {
        'User-Agent': USER_AGENT,
        'Accept': 'application/json'
      }
    });
    if (!res.ok) {
      throw new Error(`HTTP ${res.status} for ${url}`);
    }
    return await res.json();
  } finally {
    clearTimeout(timer);
  }
}

function getQueriesForWaypoint(waypoint) {
  if (Array.isArray(waypoint.queries) && waypoint.queries.length > 0) {
    return waypoint.queries.filter(Boolean);
  }
  const base = waypoint.query || waypoint.name || '';
  if (!base) return [];
  return [
    base,
    `${base} 3d render`,
    `${base} Hubble Webb telescope`
  ];
}

function getWaypointTerms(waypoint) {
  const raw = [
    waypoint.id?.replace(/-/g, ' '),
    waypoint.name,
    waypoint.category?.replace(/-/g, ' '),
    waypoint.query,
    ...(Array.isArray(waypoint.queries) ? waypoint.queries : []),
    ...(Array.isArray(waypoint.preferKeywords) ? waypoint.preferKeywords : [])
  ]
    .join(' ')
    .toLowerCase();

  const stop = new Set([
    'the', 'and', 'for', 'with', 'from', 'of', 'in', 'on', 'to', 'a', 'an',
    'render', '3d', 'digital', 'space', 'hubble', 'webb', 'telescope', 'view'
  ]);

  return [...new Set(
    raw
      .replace(/[^a-z0-9\s-]/g, ' ')
      .split(/\s+/)
      .filter((w) => w.length >= 3 && !stop.has(w))
  )];
}

async function fetchApodBatch(count, apiKey, timeoutMs) {
  try {
    const u = new URL(NASA_APOD_URL);
    u.searchParams.set('api_key', apiKey);
    u.searchParams.set('count', String(count));
    const data = await fetchJson(u.toString(), timeoutMs);
    if (!Array.isArray(data)) return [];
    return data
      .filter((item) => item?.media_type === 'image' && (item?.hdurl || item?.url))
      .map((item) => ({
        id: `apod-${item.date}`,
        title: item.title || `APOD ${item.date}`,
        description: item.explanation || '',
        imageUrl: item.hdurl || item.url,
        date: item.date || null
      }));
  } catch {
    return [];
  }
}

function getJpegDimensions(buf) {
  if (buf.length < 4 || buf[0] !== 0xff || buf[1] !== 0xd8) return null;
  let offset = 2;
  while (offset + 9 < buf.length) {
    if (buf[offset] !== 0xff) {
      offset += 1;
      continue;
    }
    const marker = buf[offset + 1];
    if (marker === 0xd8 || marker === 0xd9 || (marker >= 0xd0 && marker <= 0xd7)) {
      offset += 2;
      continue;
    }
    const segLen = buf.readUInt16BE(offset + 2);
    if (segLen < 2 || offset + 2 + segLen > buf.length) break;
    const isSof =
      (marker >= 0xc0 && marker <= 0xc3) ||
      (marker >= 0xc5 && marker <= 0xc7) ||
      (marker >= 0xc9 && marker <= 0xcb) ||
      (marker >= 0xcd && marker <= 0xcf);
    if (isSof && offset + 8 < buf.length) {
      return {
        height: buf.readUInt16BE(offset + 5),
        width: buf.readUInt16BE(offset + 7)
      };
    }
    offset += 2 + segLen;
  }
  return null;
}

function getPngDimensions(buf) {
  if (buf.length < 24) return null;
  const isPng =
    buf[0] === 0x89 &&
    buf[1] === 0x50 &&
    buf[2] === 0x4e &&
    buf[3] === 0x47 &&
    buf[4] === 0x0d &&
    buf[5] === 0x0a &&
    buf[6] === 0x1a &&
    buf[7] === 0x0a;
  if (!isPng) return null;
  return {
    width: buf.readUInt32BE(16),
    height: buf.readUInt32BE(20)
  };
}

function inspectImageDimensions(buf) {
  return getJpegDimensions(buf) || getPngDimensions(buf);
}

function isRejected(id, text, waypoint, feedback) {
  const rejectedIds = new Set((feedback.rejectedIds || []).map((x) => String(x)));
  if (rejectedIds.has(String(id))) return true;

  const lower = (text || '').toLowerCase();
  const learnedAvoid = feedback.learnedAvoidKeywords || [];
  for (const word of learnedAvoid) {
    if (word && lower.includes(String(word).toLowerCase())) {
      return true;
    }
  }

  return false;
}

function scoreCandidate(id, text, waypoint, feedback, baseScore = 50) {
  const approvedIds = new Set((feedback.approvedIds || []).map((x) => String(x)));
  const isApproved = approvedIds.has(String(id));

  const lower = (text || '').toLowerCase();
  let score = isApproved ? baseScore + 500 : baseScore;

  for (const bad of GLOBAL_AVOID_KEYWORDS) {
    if (lower.includes(bad.toLowerCase())) {
      score -= 40;
    }
  }

  for (const bad of waypoint.avoidKeywords || []) {
    if (lower.includes(bad.toLowerCase())) {
      score -= 35;
    }
  }

  for (const good of waypoint.preferKeywords || []) {
    if (lower.includes(good.toLowerCase())) {
      score += 12;
    }
  }

  for (const boostWord of RENDER_AND_TELESCOPE_BOOST) {
    if (lower.includes(boostWord)) {
      score += 8;
    }
  }

  for (const learnedGood of feedback.learnedPreferKeywords || []) {
    if (learnedGood && lower.includes(String(learnedGood).toLowerCase())) {
      score += 10;
    }
  }

  return { score, isApproved };
}

async function pickBestNasaAssetUrl(assetManifestHref, timeoutMs) {
  const files = await fetchJson(assetManifestHref, timeoutMs);
  if (!Array.isArray(files)) return null;

  const imageUrls = files
    .map((entry) => (typeof entry === 'string' ? entry : entry?.href))
    .filter((u) => typeof u === 'string' && /^https?:\/\//i.test(u));

  const ranked = imageUrls
    .filter((u) => !/\.tif(f)?($|\?)/i.test(u))
    .filter((u) => !/~(thumb|small|medium)([^a-z0-9]|$)/i.test(u))
    .filter((u) => /\.(jpe?g|png)($|\?)/i.test(u))
    .sort((a, b) => {
      const aScore = /~orig/i.test(a) ? 2 : /~large/i.test(a) ? 1 : 0;
      const bScore = /~orig/i.test(b) ? 2 : /~large/i.test(b) ? 1 : 0;
      return bScore - aScore;
    });

  if (ranked.length > 0) return ranked[0];

  return (
    imageUrls.find((u) => !/\.tif(f)?($|\?)/i.test(u) && /\.(jpe?g|png|webp)($|\?)/i.test(u)) ||
    null
  );
}

function collectApodCandidates(waypoint, feedback, apodItems) {
  const wpTerms = getWaypointTerms(waypoint);
  const candidates = [];

  for (const apod of apodItems) {
    if (isRejected(apod.id, `${apod.title} ${apod.description}`, waypoint, feedback)) continue;

    const combined = `${apod.title} ${apod.description}`;
    const lower = combined.toLowerCase();
    const matchedTerms = wpTerms.filter((t) => lower.includes(t));
    if (matchedTerms.length === 0) continue;

    const { score, isApproved } = scoreCandidate(apod.id, combined, waypoint, feedback, 54 + matchedTerms.length * 10);
    if (!isApproved && score < 35) continue;

    candidates.push({
      sourceIndex: 'nasa-apod',
      id: apod.id,
      title: apod.title,
      description: apod.description,
      date: apod.date,
      queryUsed: 'apod-batch',
      score,
      isApproved,
      resolveUrl: async () => apod.imageUrl
    });
  }

  return candidates;
}

async function collectNasaCandidates(waypoint, feedback, config) {
  const queries = getQueriesForWaypoint(waypoint);
  const seenIds = new Set();
  const candidates = [];

  for (const q of queries) {
    if (!q) continue;
    try {
      const searchUrl = new URL(NASA_SEARCH_URL);
      searchUrl.searchParams.set('q', q);
      searchUrl.searchParams.set('media_type', 'image');

      const searchJson = await fetchJson(searchUrl.toString(), config.requestTimeoutMs);
      const items = Array.isArray(searchJson?.collection?.items) ? searchJson.collection.items : [];

      for (const item of items) {
        const meta = item?.data?.[0] || {};
        const nasaId = meta.nasa_id;
        const assetHref = item?.href;
        if (!nasaId || !assetHref || seenIds.has(nasaId)) continue;
        seenIds.add(nasaId);

        const keywords = Array.isArray(meta.keywords) ? meta.keywords.join(' ') : '';
        const description = meta.description || '';
        const combined = `${meta.title || ''} ${description} ${keywords}`;

        if (isRejected(nasaId, combined, waypoint, feedback)) continue;

        const { score, isApproved } = scoreCandidate(nasaId, combined, waypoint, feedback, 52);
        if (!isApproved && score < 20) continue;

        candidates.push({
          sourceIndex: 'nasa',
          id: nasaId,
          title: meta.title || waypoint.name,
          description,
          date: meta.date_created || null,
          center: meta.center || null,
          keywords: Array.isArray(meta.keywords) ? meta.keywords.slice(0, 10) : [],
          manifestHref: assetHref,
          queryUsed: q,
          score,
          isApproved,
          resolveUrl: () => pickBestNasaAssetUrl(assetHref, config.requestTimeoutMs)
        });
      }
    } catch {
      // Ignore individual query failures and continue
    }
  }

  return candidates;
}

async function collectWikimediaCandidates(waypoint, feedback, config) {
  const queries = getQueriesForWaypoint(waypoint);
  const seenIds = new Set();
  const candidates = [];

  for (const q of queries) {
    if (!q) continue;
    try {
      const url = new URL(WIKIMEDIA_API_URL);
      url.searchParams.set('action', 'query');
      url.searchParams.set('format', 'json');
      url.searchParams.set('origin', '*');
      url.searchParams.set('generator', 'search');
      url.searchParams.set('gsrsearch', q);
      url.searchParams.set('gsrnamespace', '6');
      url.searchParams.set('gsrlimit', '12');
      url.searchParams.set('prop', 'imageinfo');
      url.searchParams.set('iiprop', 'url|size|mime');

      const data = await fetchJson(url.toString(), config.requestTimeoutMs);
      const pages = data?.query?.pages ? Object.values(data.query.pages) : [];

      for (const page of pages) {
        const title = page?.title || '';
        const id = title.replace(/^File:/i, '');
        if (!id || seenIds.has(id)) continue;
        seenIds.add(id);

        const info = page?.imageinfo?.[0];
        if (!info?.url) continue;

        const mime = (info.mime || '').toLowerCase();
        if (!['image/jpeg', 'image/png'].includes(mime)) continue;

        const w = Number(info.width || 0);
        const h = Number(info.height || 0);
        if (w < config.minWidth || h < config.minHeight) continue;

        if (isRejected(id, title, waypoint, feedback)) continue;

        const { score, isApproved } = scoreCandidate(id, title, waypoint, feedback, 48);
        if (!isApproved && score < 20) continue;

        candidates.push({
          sourceIndex: 'wikimedia-commons',
          id,
          title,
          description: `Wikimedia Commons asset: ${title}`,
          date: null,
          queryUsed: q,
          knownWidth: w,
          knownHeight: h,
          score,
          isApproved,
          resolveUrl: async () => info.url
        });
      }
    } catch {
      // Ignore individual query failures and continue
    }
  }

  return candidates;
}

async function downloadBuffer(url, timeoutMs) {
  const controller = new AbortController();
  const timer = setTimeout(() => controller.abort(), timeoutMs);
  try {
    const res = await fetch(url, {
      signal: controller.signal,
      headers: {
        'User-Agent': USER_AGENT,
        'Accept': 'image/*,*/*;q=0.8'
      }
    });
    if (!res.ok) {
      throw new Error(`Failed image download HTTP ${res.status}`);
    }
    const arrBuf = await res.arrayBuffer();
    return Buffer.from(arrBuf);
  } finally {
    clearTimeout(timer);
  }
}

function buildSourceMetadata(cand, chosenUrl, dims = null) {
  return {
    source: cand.sourceIndex,
    catalogId: cand.id,
    title: cand.title,
    sourceUrl: chosenUrl,
    queryUsed: cand.queryUsed || null,
    date: cand.date || null,
    center: cand.center || null,
    keywords: cand.keywords || [],
    score: cand.score,
    curatedApproved: Boolean(cand.isApproved),
    dimensions: dims ? { width: dims.width, height: dims.height } : null
  };
}

async function processWaypoint(waypoint, feedback, apodItems, config) {
  const apodCandidates = collectApodCandidates(waypoint, feedback, apodItems);
  const nasaCandidates = await collectNasaCandidates(waypoint, feedback, config);
  const wikiCandidates = await collectWikimediaCandidates(waypoint, feedback, config);

  const allCandidates = [...apodCandidates, ...nasaCandidates, ...wikiCandidates]
    .sort((a, b) => {
      if (a.isApproved !== b.isApproved) return a.isApproved ? -1 : 1;
      return b.score - a.score;
    })
    .slice(0, config.candidatesPerWaypoint);

  for (const cand of allCandidates) {
    let chosenUrl = null;
    try {
      chosenUrl = await cand.resolveUrl();
    } catch {
      continue;
    }
    if (!chosenUrl) continue;

    if (!config.downloadAssets) {
      return {
        id: waypoint.id,
        name: waypoint.name,
        category: waypoint.category,
        renderMode: waypoint.renderMode || 'blend',
        viewMode: waypoint.viewMode || 'optical',
        parallaxDepth: waypoint.parallaxDepth ?? 0.5,
        description: cand.description || '',
        sourceMetadata: buildSourceMetadata(cand, chosenUrl, null),
        status: 'dry-run-verified'
      };
    }

    let buf;
    try {
      buf = await downloadBuffer(chosenUrl, config.requestTimeoutMs);
    } catch {
      continue;
    }

    const dims = inspectImageDimensions(buf);
    if (!dims || dims.width < config.minWidth || dims.height < config.minHeight) {
      continue;
    }

    const ext = chosenUrl.toLowerCase().includes('.png') ? 'png' : 'jpg';
    const filename = `${waypoint.id}.${ext}`;
    const outFile = path.join(config.outputDir, filename);
    await fs.writeFile(outFile, buf);

    return {
      id: waypoint.id,
      name: waypoint.name,
      category: waypoint.category,
      renderMode: waypoint.renderMode || 'blend',
      viewMode: waypoint.viewMode || 'optical',
      parallaxDepth: waypoint.parallaxDepth ?? 0.5,
      localPath: `./space/${filename}`,
      description: cand.description || '',
      sourceMetadata: buildSourceMetadata(cand, chosenUrl, dims),
      status: 'downloaded'
    };
  }

  return {
    id: waypoint.id,
    name: waypoint.name,
    category: waypoint.category,
    renderMode: waypoint.renderMode || 'blend',
    viewMode: waypoint.viewMode || 'optical',
    parallaxDepth: waypoint.parallaxDepth ?? 0.5,
    description: '',
    sourceMetadata: null,
    status: 'needs-manual-fallback',
    reason: `No non-rejected image met min ${config.minWidth}x${config.minHeight} across APOD, NASA, or Wikimedia Commons`
  };
}

async function main() {
  const config = parseArgs(process.argv.slice(2));
  const waypoints = await loadJsonSafe(config.waypointsPath, []);
  const feedback = await loadJsonSafe(config.feedbackPath, {
    approvedIds: [],
    rejectedIds: [],
    learnedAvoidKeywords: [],
    learnedPreferKeywords: []
  });

  if (config.downloadAssets) {
    await fs.mkdir(config.outputDir, { recursive: true });
  }

  const apodItems = await fetchApodBatch(config.apodBatchCount, config.nasaApiKey, config.requestTimeoutMs);
  console.log(`Loaded ${apodItems.length} APOD image items using key mode: ${config.nasaApiKey === 'DEMO_KEY' ? 'DEMO_KEY' : 'CUSTOM_KEY'}`);

  const results = [];
  for (const wp of waypoints) {
    process.stdout.write(`Fetching [${wp.id}] ... `);
    const entry = await processWaypoint(wp, feedback, apodItems, config);
    results.push(entry);
    if (entry.status === 'downloaded') {
      const tag = entry.sourceMetadata?.curatedApproved ? ' [APPROVED]' : '';
      const dims = entry.sourceMetadata?.dimensions;
      console.log(`OK (${dims?.width}x${dims?.height}) [${entry.sourceMetadata?.source}]${tag} -> ${entry.localPath}`);
    } else if (entry.status === 'dry-run-verified') {
      console.log(`CANDIDATE [${entry.sourceMetadata?.source}] (${entry.sourceMetadata?.catalogId})`);
    } else {
      console.log(`SKIPPED (${entry.reason})`);
    }
  }

  const manifest = {
    generatedAt: new Date().toISOString(),
    sources: [
      'NASA Astronomy Picture of the Day API (api.nasa.gov/planetary/apod)',
      'NASA Image and Video Library API (images-api.nasa.gov)',
      'Wikimedia Commons API (commons.wikimedia.org)'
    ],
    feedbackApplied: {
      approvedCount: (feedback.approvedIds || []).length,
      rejectedCount: (feedback.rejectedIds || []).length,
      learnedAvoidCount: (feedback.learnedAvoidKeywords || []).length,
      learnedPreferCount: (feedback.learnedPreferKeywords || []).length
    },
    totalWaypoints: results.length,
    readyCount: results.filter((r) => r.status === 'downloaded' || r.status === 'dry-run-verified').length,
    waypoints: results
  };

  await fs.mkdir(path.dirname(config.manifestPath), { recursive: true });
  await fs.writeFile(config.manifestPath, JSON.stringify(manifest, null, 2), 'utf8');
  console.log(`\nManifest written to ${config.manifestPath} (${manifest.readyCount}/${manifest.totalWaypoints} ready).`);
}

main().catch((err) => {
  console.error('Pipeline failed:', err);
  process.exitCode = 1;
});