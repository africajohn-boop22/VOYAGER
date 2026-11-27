# VOYAGER Node.js Space Asset Pipeline

Automates querying the free **NASA Image and Video Library API**, filtering out diagrams/small thumbnails via keyword scoring and JPEG/PNG header dimension checks, downloading verified assets locally, and generating `output/assets-manifest.json` with 3D parallax hints (`renderMode` and `parallaxDepth`) for **VOYAGER**.

## Usage

```bash
cd voyager-asset-pipeline
npm run fetch:dry   # Preview matched NASA IDs & URLs without downloading
npm run fetch       # Download high-res images into output/space/ and write output/assets-manifest.json
```

Requires **Node.js 18+** (uses built-in `fetch` and `node:fs/promises` with zero external dependencies).
