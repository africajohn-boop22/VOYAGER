/**
 * Celestial waypoint art: cached NASA imagery with a curated local fallback,
 * then a procedural gradient. Never renders a placeholder caption.
 */
export class CelestialArt {
  constructor() {
    this.records = new Map();
  }

  /**
   * @param {string} id
   * @param {string[]} urls priority ordered — first that loads wins
   */
  ensure(id, urls = []) {
    const existing = this.records.get(id);
    if (existing && (existing.status === 'ready' || existing.status === 'loading')) return existing;

    const record = { status: 'loading', img: null, url: urls[0] ?? null };
    this.records.set(id, record);
    if (!urls.length) {
      record.status = 'error';
      return record;
    }

    const attempt = (index) => {
      if (index >= urls.length) {
        record.status = 'error';
        return;
      }
      const img = new Image();
      // Only cross-origin requests need CORS; local assets are same-origin.
      if (/^https?:/i.test(urls[index])) img.crossOrigin = 'anonymous';
      img.decoding = 'async';
      img.onload = () => {
        record.img = img;
        record.url = urls[index];
        record.status = 'ready';
      };
      img.onerror = () => attempt(index + 1);
      img.src = urls[index];
    };

    attempt(0);
    return record;
  }

  get(id) {
    return this.records.get(id);
  }

  /** Point an existing request at a better image once the live API responds. */
  upgrade(id, url) {
    if (!url) return;
    const existing = this.records.get(id);
    if (existing && existing.url === url && existing.status !== 'error') return;

    const img = new Image();
    if (/^https?:/i.test(url)) img.crossOrigin = 'anonymous';
    img.decoding = 'async';
    img.onload = () => {
      this.records.set(id, { status: 'ready', img, url, upgraded: true });
    };
    img.onerror = () => {};
    img.src = url;
  }

  draw(ctx, wp, x, y, radius, alpha = 1) {
    if (!wp || alpha <= 0.01) return;

    const record = this.records.get(wp.id);
    const [c0, c1] = wp.orbColors ?? ['#38bdf8', '#1d4ed8'];

    ctx.save();
    ctx.globalAlpha = alpha;

    // Cosmic halo
    const halo = ctx.createRadialGradient(x, y, radius * 0.6, x, y, radius * 1.7);
    halo.addColorStop(0, `${c0}55`);
    halo.addColorStop(1, 'rgba(2, 6, 23, 0)');
    ctx.fillStyle = halo;
    ctx.beginPath();
    ctx.arc(x, y, radius * 1.7, 0, Math.PI * 2);
    ctx.fill();

    // Photograph (or procedural planet)
    ctx.save();
    ctx.beginPath();
    ctx.arc(x, y, radius, 0, Math.PI * 2);
    ctx.clip();

    if (record?.status === 'ready' && record.img?.complete && record.img.naturalWidth > 0) {
      const iw = record.img.naturalWidth;
      const ih = record.img.naturalHeight;
      const scale = Math.max((radius * 2) / iw, (radius * 2) / ih);
      ctx.drawImage(record.img, x - (iw * scale) / 2, y - (ih * scale) / 2, iw * scale, ih * scale);
    } else {
      const orb = ctx.createRadialGradient(
        x - radius * 0.32,
        y - radius * 0.32,
        radius * 0.08,
        x,
        y,
        radius,
      );
      orb.addColorStop(0, c0);
      orb.addColorStop(1, c1);
      ctx.fillStyle = orb;
      ctx.fillRect(x - radius, y - radius, radius * 2, radius * 2);
    }

    // Edge vignette so photos settle into the viewport
    const vignette = ctx.createRadialGradient(x, y, radius * 0.55, x, y, radius);
    vignette.addColorStop(0, 'rgba(2,6,23,0)');
    vignette.addColorStop(1, 'rgba(2,6,23,0.65)');
    ctx.fillStyle = vignette;
    ctx.fillRect(x - radius, y - radius, radius * 2, radius * 2);
    ctx.restore();

    // Ringed bodies get a faint orbital ellipse
    if (wp.hasRing) {
      ctx.save();
      ctx.translate(x, y);
      ctx.rotate(-0.36);
      ctx.strokeStyle = 'rgba(148, 197, 255, 0.42)';
      ctx.lineWidth = 1.4;
      ctx.beginPath();
      ctx.ellipse(0, 0, radius * 1.28, radius * 0.4, 0, 0, Math.PI * 2);
      ctx.stroke();
      ctx.restore();
    }

    // Sensor reticle
    ctx.strokeStyle = 'rgba(56, 189, 248, 0.6)';
    ctx.lineWidth = 1.6;
    ctx.beginPath();
    ctx.arc(x, y, radius + 3, 0, Math.PI * 2);
    ctx.stroke();

    // Crosshair ticks
    ctx.strokeStyle = 'rgba(56, 189, 248, 0.75)';
    ctx.lineWidth = 1.6;
    for (let i = 0; i < 4; i += 1) {
      const a = (Math.PI / 2) * i;
      const inner = radius + 7;
      const outer = radius + 16;
      ctx.beginPath();
      ctx.moveTo(x + Math.cos(a) * inner, y + Math.sin(a) * inner);
      ctx.lineTo(x + Math.cos(a) * outer, y + Math.sin(a) * outer);
      ctx.stroke();
    }

    // Catalog designation
    ctx.textAlign = 'center';
    ctx.fillStyle = 'rgba(186, 230, 253, 0.85)';
    ctx.font = '700 10px "JetBrains Mono", monospace';
    ctx.fillText(wp.catalog.toUpperCase(), x, y + radius + 30);

    ctx.restore();
  }
}
