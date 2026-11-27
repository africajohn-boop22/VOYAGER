import { CelestialArt } from './celestial.js';
import { progressFraction, milestoneFractions } from '../game/navigation.js';

const reducedMotion = () =>
  typeof matchMedia === 'function' && matchMedia('(prefers-reduced-motion: reduce)').matches;

/**
 * Full-screen vertical ascent canvas: parallax starfield, Federation-style
 * explorer, arrived waypoint orb, and the logarithmic altitude track.
 */
export class SpaceEngine {
  constructor(canvas) {
    this.canvas = canvas;
    this.ctx = canvas.getContext('2d');
    this.art = new CelestialArt();

    this.w = 0;
    this.h = 0;
    this.dpr = 1;

    this.stars = [];
    this.warpSpeed = 0.7;
    this.targetWarpSpeed = 0.7;
    this.burstTimer = null;
    this.swayPhase = 0;

    this.climb = 0;
    this.targetClimb = 0;

    this.activeNode = null;
    this.previousNode = null;
    this.transition = 1;

    this.resize();
    window.addEventListener('resize', () => this.resize());
  }

  resize() {
    this.dpr = Math.min(2, window.devicePixelRatio || 1);
    this.w = window.innerWidth;
    this.h = window.innerHeight;
    this.canvas.width = Math.floor(this.w * this.dpr);
    this.canvas.height = Math.floor(this.h * this.dpr);
    this.canvas.style.width = `${this.w}px`;
    this.canvas.style.height = `${this.h}px`;
    this.ctx.setTransform(this.dpr, 0, 0, this.dpr, 0, 0);
    this.initStars();
  }

  initStars() {
    const count = Math.round(Math.min(420, Math.max(120, (this.w * this.h) / 9000)));
    this.stars = Array.from({ length: count }, () => ({
      x: Math.random() * this.w,
      y: Math.random() * this.h,
      z: 0.35 + Math.random() * 1.75,
      size: 0.7 + Math.random() * 1.7,
      hue: Math.random() > 0.82 ? 198 : Math.random() > 0.9 ? 42 : 215,
    }));
  }

  warpBurst(tierLevel) {
    const burstMap = [0, 10, 19, 30, 44, 62];
    this.targetWarpSpeed = burstMap[tierLevel] ?? 14;
    if (this.burstTimer) clearTimeout(this.burstTimer);
    this.burstTimer = setTimeout(
      () => {
        this.targetWarpSpeed = 0.85;
      },
      750 + tierLevel * 160,
    );
  }

  /** @param {object} wp @param {string[]} urls priority-ordered image candidates */
  setDestination(wp, urls = []) {
    if (!wp) {
      this.clearDestination();
      return;
    }

    this.targetClimb = progressFraction(wp.logKm);

    if (this.activeNode && this.activeNode.wp.id !== wp.id) {
      this.previousNode = this.activeNode;
    }
    this.activeNode = { wp };
    this.transition = 0;
    this.art.ensure(wp.id, urls);
  }

  clearDestination() {
    this.activeNode = null;
    this.previousNode = null;
    this.targetClimb = 0;
    this.transition = 1;
  }

  upgradeImage(id, url) {
    this.art.upgrade(id, url);
  }

  layout() {
    const mobile = this.w < 640;
    return {
      mobile,
      orbX: this.w * (mobile ? 0.5 : 0.36),
      orbY: this.h * (mobile ? 0.2 : 0.27),
      radius: mobile
        ? Math.min(this.w * 0.27, 86)
        : Math.max(60, Math.min(this.w * 0.075, this.h * 0.1, 116)),
      shipX: this.w * (mobile ? 0.5 : 0.36),
      shipY: this.h * (mobile ? 0.42 : 0.56),
      shipScale: mobile ? 0.8 : 1.05,
      trackX: this.w - (mobile ? 18 : 32),
      trackTop: 78,
      trackBottom: this.h - (mobile ? this.h * 0.45 : this.h * 0.38),
    };
  }

  drawStars(dt) {
    const ctx = this.ctx;
    const calm = reducedMotion();

    for (const star of this.stars) {
      const speed = (18 + this.warpSpeed * 30) * star.z;
      star.y += speed * dt;
      if (star.y > this.h + 60) {
        star.y = -20;
        star.x = Math.random() * this.w;
      }

      const streak = calm ? star.size : Math.max(star.size, this.warpSpeed * 2.2 * star.z);
      ctx.strokeStyle = `hsla(${star.hue}, 90%, 88%, ${Math.min(0.9, 0.3 + star.z * 0.34)})`;
      ctx.lineWidth = star.size;
      ctx.lineCap = 'round';
      ctx.beginPath();
      ctx.moveTo(star.x, star.y);
      ctx.lineTo(star.x, star.y - streak);
      ctx.stroke();
    }
  }

  drawShip(cx, cy, scale, warpFactor) {
    const ctx = this.ctx;
    ctx.save();
    ctx.translate(cx, cy);
    ctx.scale(scale, scale);

    const glow = Math.min(2.5, 0.95 + warpFactor * 0.055);

    // Twin nacelle plumes streaming aft (downwards) as the ship climbs
    const plumeLen = 62 + warpFactor * 7.6;
    [-27, 27].forEach((nx) => {
      const grad = ctx.createLinearGradient(nx, 44, nx, 54 + plumeLen);
      grad.addColorStop(0, `rgba(186, 230, 253, ${0.75 * glow})`);
      grad.addColorStop(0.45, `rgba(56, 189, 248, ${0.26 * glow})`);
      grad.addColorStop(1, 'rgba(56, 189, 248, 0)');
      ctx.fillStyle = grad;
      ctx.beginPath();
      ctx.ellipse(nx, 50 + plumeLen * 0.48, 4.4 + warpFactor * 0.1, plumeLen * 0.54, 0, 0, Math.PI * 2);
      ctx.fill();
    });

    // Pylons
    ctx.strokeStyle = '#94a3b8';
    ctx.lineWidth = 4;
    ctx.beginPath();
    ctx.moveTo(-8, 22);
    ctx.lineTo(-27, 40);
    ctx.moveTo(8, 22);
    ctx.lineTo(27, 40);
    ctx.stroke();

    // Nacelles
    [-27, 27].forEach((nx) => {
      ctx.fillStyle = '#cbd5e1';
      ctx.strokeStyle = '#475569';
      ctx.lineWidth = 1.2;
      ctx.beginPath();
      ctx.roundRect(nx - 4.5, 16, 9, 48, 4.5);
      ctx.fill();
      ctx.stroke();

      ctx.fillStyle = '#38bdf8';
      ctx.shadowColor = '#38bdf8';
      ctx.shadowBlur = 12 * glow;
      ctx.fillRect(nx - 2, 24, 4, 34);
      ctx.shadowBlur = 0;

      ctx.fillStyle = '#f97316';
      ctx.shadowColor = '#ef4444';
      ctx.shadowBlur = 10;
      ctx.beginPath();
      ctx.arc(nx, 16, 4.2, Math.PI, 0);
      ctx.fill();
      ctx.shadowBlur = 0;
    });

    // Engineering hull
    ctx.fillStyle = '#e2e8f0';
    ctx.beginPath();
    ctx.ellipse(0, 18, 9.5, 25, 0, 0, Math.PI * 2);
    ctx.fill();

    // Deflector dish
    ctx.fillStyle = '#fbbf24';
    ctx.shadowColor = '#f59e0b';
    ctx.shadowBlur = 12;
    ctx.beginPath();
    ctx.ellipse(0, -6, 6.2, 3.2, 0, 0, Math.PI * 2);
    ctx.fill();
    ctx.shadowBlur = 0;

    // Saucer
    const saucer = ctx.createRadialGradient(-4, -24, 4, 0, -22, 34);
    saucer.addColorStop(0, '#f8fafc');
    saucer.addColorStop(0.7, '#cbd5e1');
    saucer.addColorStop(1, '#64748b');
    ctx.fillStyle = saucer;
    ctx.strokeStyle = '#94a3b8';
    ctx.lineWidth = 1.4;
    ctx.beginPath();
    ctx.ellipse(0, -22, 28, 34, 0, 0, Math.PI * 2);
    ctx.fill();
    ctx.stroke();

    ctx.strokeStyle = 'rgba(56, 189, 248, 0.45)';
    ctx.lineWidth = 1;
    ctx.beginPath();
    ctx.ellipse(0, -22, 20, 24, 0, 0, Math.PI * 2);
    ctx.stroke();

    ctx.fillStyle = '#f8fafc';
    ctx.beginPath();
    ctx.arc(0, -22, 6.2, 0, Math.PI * 2);
    ctx.fill();
    ctx.fillStyle = '#38bdf8';
    ctx.beginPath();
    ctx.arc(0, -23, 2.4, 0, Math.PI * 2);
    ctx.fill();

    // Navigation lights
    ctx.fillStyle = '#ef4444';
    ctx.beginPath();
    ctx.arc(-26.5, -22, 1.9, 0, Math.PI * 2);
    ctx.fill();
    ctx.fillStyle = '#22c55e';
    ctx.beginPath();
    ctx.arc(26.5, -22, 1.9, 0, Math.PI * 2);
    ctx.fill();

    ctx.restore();
  }

  drawAltitudeTrack(layout) {
    const ctx = this.ctx;
    const { trackX, trackTop, trackBottom } = layout;
    if (trackBottom <= trackTop + 60) return;

    ctx.save();

    ctx.strokeStyle = 'rgba(148, 163, 184, 0.22)';
    ctx.lineWidth = 2;
    ctx.beginPath();
    ctx.moveTo(trackX, trackBottom);
    ctx.lineTo(trackX, trackTop);
    ctx.stroke();

    const currentY = trackBottom - this.climb * (trackBottom - trackTop);
    const progress = ctx.createLinearGradient(0, trackBottom, 0, currentY);
    progress.addColorStop(0, '#38bdf8');
    progress.addColorStop(1, '#fbbf24');
    ctx.strokeStyle = progress;
    ctx.lineWidth = 3;
    ctx.beginPath();
    ctx.moveTo(trackX, trackBottom);
    ctx.lineTo(trackX, currentY);
    ctx.stroke();

    ctx.font = '700 9px "JetBrains Mono", monospace';
    ctx.textAlign = 'right';
    for (const milestone of milestoneFractions()) {
      const y = trackBottom - milestone.fraction * (trackBottom - trackTop);
      const reached = this.climb >= milestone.fraction - 0.01;
      ctx.fillStyle = reached ? '#38bdf8' : 'rgba(148, 163, 184, 0.5)';
      ctx.beginPath();
      ctx.arc(trackX, y, 3, 0, Math.PI * 2);
      ctx.fill();
      if (this.w >= 640) ctx.fillText(milestone.label, trackX - 9, y + 3);
    }

    ctx.fillStyle = '#fbbf24';
    ctx.shadowColor = '#fbbf24';
    ctx.shadowBlur = 10;
    ctx.beginPath();
    ctx.arc(trackX, currentY, 5, 0, Math.PI * 2);
    ctx.fill();

    ctx.restore();
  }

  render(dt) {
    const ctx = this.ctx;
    const layout = this.layout();

    this.warpSpeed += (this.targetWarpSpeed - this.warpSpeed) * Math.min(1, dt * 5.5);
    this.climb += (this.targetClimb - this.climb) * Math.min(1, dt * 2.6);
    this.swayPhase += dt * 1.6;
    if (this.transition < 1) this.transition = Math.min(1, this.transition + dt * 1.9);

    const bg = ctx.createRadialGradient(
      this.w * 0.5,
      this.h * 0.32,
      30,
      this.w * 0.5,
      this.h * 0.5,
      Math.max(this.w, this.h),
    );
    bg.addColorStop(0, '#0b1938');
    bg.addColorStop(0.55, '#040917');
    bg.addColorStop(1, '#010308');
    ctx.fillStyle = bg;
    ctx.fillRect(0, 0, this.w, this.h);

    this.drawStars(dt);

    const ease = 1 - Math.pow(1 - this.transition, 3);

    if (this.previousNode && this.transition < 1) {
      this.art.draw(
        ctx,
        this.previousNode.wp,
        layout.orbX,
        layout.orbY + ease * this.h * 0.34,
        layout.radius,
        1 - ease,
      );
    }

    if (this.activeNode) {
      const entryY = -layout.radius + ease * (layout.orbY + layout.radius);
      this.art.draw(ctx, this.activeNode.wp, layout.orbX, entryY, layout.radius, ease);
    }

    const sway = reducedMotion() ? 0 : Math.sin(this.swayPhase) * 6;
    const shipX = layout.shipX + sway;
    const shipY =
      layout.shipY - Math.min(28, this.warpSpeed * 0.55) - this.climb * this.h * 0.04;

    this.drawShip(shipX, shipY, layout.shipScale, this.warpSpeed);

    if (this.activeNode) this.drawAltitudeTrack(layout);
  }
}
