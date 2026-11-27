import fs from 'node:fs/promises';
import path from 'node:path';

const APOD_URL = 'https://api.nasa.gov/planetary/apod';

async function fetchRecentApod(count = 15, apiKey = 'DEMO_KEY') {
  const url = new URL(APOD_URL);
  url.searchParams.set('api_key', apiKey);
  url.searchParams.set('count', String(count));

  const res = await fetch(url.toString(), {
    headers: { 'User-Agent': 'VoyagerSpaceAssetPipeline/1.6' }
  });
  if (!res.ok) throw new Error(`APOD HTTP ${res.status}`);

  const items = await res.json();
  return (Array.isArray(items) ? items : [])
    .filter((item) => item.media_type === 'image')
    .map((item) => ({
      source: 'nasa-apod',
      date: item.date,
      title: item.title,
      description: item.explanation,
      imageUrl: item.hdurl || item.url
    }));
}

async function run() {
  const apiKey = process.env.NASA_API_KEY || 'DEMO_KEY';
  const items = await fetchRecentApod(15, apiKey);
  const outPath = path.resolve('output/telescope-apod-feed.json');
  await fs.mkdir(path.dirname(outPath), { recursive: true });
  await fs.writeFile(outPath, JSON.stringify({ fetchedAt: new Date().toISOString(), items }, null, 2), 'utf8');
  console.log(`Saved ${items.length} APOD telescope/space items to ${outPath}`);
}

run().catch((err) => {
  console.error(err);
  process.exitCode = 1;
});