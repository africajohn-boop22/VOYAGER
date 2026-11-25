/**
 * Bridge audio — synthesised with the Web Audio API, no assets required.
 * Every method fails silently when audio is unavailable or muted.
 */
export class BridgeAudio {
  constructor(enabled = true) {
    this.enabled = enabled;
    this.ctx = null;
    this.master = null;
  }

  unlock() {
    if (!this.enabled) return null;
    try {
      if (!this.ctx) {
        const AudioCtor = window.AudioContext || window.webkitAudioContext;
        if (!AudioCtor) return null;
        this.ctx = new AudioCtor();
        this.master = this.ctx.createGain();
        this.master.gain.value = 0.16;
        this.master.connect(this.ctx.destination);
      }
      if (this.ctx.state === 'suspended') this.ctx.resume().catch(() => {});
      return this.ctx;
    } catch {
      return null;
    }
  }

  setEnabled(enabled) {
    this.enabled = enabled;
    if (enabled) this.unlock();
  }

  tone({ freq = 440, endFreq = null, duration = 0.18, type = 'sine', gain = 0.5, delay = 0 }) {
    const ctx = this.unlock();
    if (!ctx) return;
    try {
      const now = ctx.currentTime + delay;
      const osc = ctx.createOscillator();
      const env = ctx.createGain();
      osc.type = type;
      osc.frequency.setValueAtTime(Math.max(20, freq), now);
      if (endFreq) {
        osc.frequency.exponentialRampToValueAtTime(Math.max(20, endFreq), now + duration);
      }
      env.gain.setValueAtTime(0.0001, now);
      env.gain.exponentialRampToValueAtTime(gain, now + Math.min(0.04, duration * 0.2));
      env.gain.exponentialRampToValueAtTime(0.0001, now + duration);
      osc.connect(env).connect(this.master);
      osc.start(now);
      osc.stop(now + duration + 0.05);
    } catch {
      /* ignore */
    }
  }

  noise({ duration = 0.4, gain = 0.35, frequency = 1200, q = 1, delay = 0 }) {
    const ctx = this.unlock();
    if (!ctx) return;
    try {
      const now = ctx.currentTime + delay;
      const frames = Math.max(1, Math.floor(ctx.sampleRate * duration));
      const buffer = ctx.createBuffer(1, frames, ctx.sampleRate);
      const data = buffer.getChannelData(0);
      for (let i = 0; i < frames; i += 1) data[i] = Math.random() * 2 - 1;

      const src = ctx.createBufferSource();
      src.buffer = buffer;

      const filter = ctx.createBiquadFilter();
      filter.type = 'bandpass';
      filter.frequency.setValueAtTime(frequency, now);
      filter.frequency.exponentialRampToValueAtTime(Math.max(80, frequency * 0.25), now + duration);
      filter.Q.value = q;

      const env = ctx.createGain();
      env.gain.setValueAtTime(gain, now);
      env.gain.exponentialRampToValueAtTime(0.0001, now + duration);

      src.connect(filter).connect(env).connect(this.master);
      src.start(now);
      src.stop(now + duration + 0.05);
    } catch {
      /* ignore */
    }
  }

  computerChirp() {
    this.tone({ freq: 880, endFreq: 1320, duration: 0.11, type: 'sine', gain: 0.25 });
    this.tone({ freq: 1320, endFreq: 990, duration: 0.09, type: 'sine', gain: 0.16, delay: 0.08 });
  }

  alertTick() {
    this.tone({ freq: 660, endFreq: 520, duration: 0.09, type: 'square', gain: 0.16 });
  }

  shieldHit() {
    this.tone({ freq: 220, endFreq: 70, duration: 0.5, type: 'sawtooth', gain: 0.3 });
    this.noise({ duration: 0.45, gain: 0.3, frequency: 900, q: 0.8 });
  }

  warp(tierLevel) {
    const level = Math.max(1, Math.min(5, tierLevel ?? 1));
    const cfg = {
      1: { from: 220, to: 430, dur: 0.42, gain: 0.22 },
      2: { from: 180, to: 520, dur: 0.55, gain: 0.26 },
      3: { from: 150, to: 700, dur: 0.7, gain: 0.3 },
      4: { from: 110, to: 900, dur: 0.9, gain: 0.34 },
      5: { from: 70, to: 1200, dur: 1.15, gain: 0.4 },
    }[level];

    this.tone({
      freq: cfg.from,
      endFreq: cfg.to,
      duration: cfg.dur,
      type: 'sawtooth',
      gain: cfg.gain,
    });
    this.noise({ duration: cfg.dur * 0.8, gain: cfg.gain * 0.5, frequency: 2400, q: 0.7 });

    if (level >= 4) {
      this.tone({ freq: 110, endFreq: 55, duration: 1.0, type: 'sine', gain: 0.35, delay: 0.12 });
    }
    if (level === 5) {
      this.tone({ freq: 55, endFreq: 32, duration: 1.4, type: 'sine', gain: 0.45 });
      [0, 0.16, 0.32, 0.48].forEach((delay, i) => {
        this.tone({
          freq: 523.25 * Math.pow(2, i / 4),
          duration: 0.32,
          type: 'triangle',
          gain: 0.18,
          delay: 0.35 + delay,
        });
      });
    }
  }

  victory() {
    [392, 523.25, 659.25, 783.99, 1046.5].forEach((freq, i) => {
      this.tone({ freq, duration: 0.5, type: 'triangle', gain: 0.24, delay: i * 0.13 });
    });
  }

  defeat() {
    this.tone({ freq: 330, endFreq: 110, duration: 0.9, type: 'sawtooth', gain: 0.28 });
  }
}
