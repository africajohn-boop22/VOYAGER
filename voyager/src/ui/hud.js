import { $, formatInt } from './dom.js';
import { ROUND_SECONDS, records } from '../game/state.js';
import { streakMultiplier } from '../data/tiers.js';

const shieldArt = (lost) => '⬛';

export function initHud() {
  setRecords();
}

export function setRecords() {
  const record = $('#hud-record');
  if (record) record.textContent = records.bestDistLabel;

  const start = $('#start-records');
  if (start) {
    start.innerHTML =
      `Personal record — <strong class="text-amber-300">${records.bestDistLabel}</strong> · ` +
      `<strong class="text-white">${formatInt(records.bestScore)} pts</strong>` +
      (records.runs ? ` · <span class="text-slate-500">${records.runs} runs</span>` : '');
  }
}

export function showTelemetry(visible) {
  const bar = $('#telemetry');
  if (!bar) return;
  bar.classList.toggle('hidden', !visible);
  bar.classList.toggle('flex', visible);
}

export function setZone(wp) {
  if (!wp) return;
  const tag = $('#zone-tag');
  if (tag) tag.textContent = wp.region.toUpperCase();
}

export function setDistance(wp) {
  const el = $('#hud-distance');
  if (el && wp) el.textContent = wp.distLabel;
}

export function setScore(score) {
  const el = $('#hud-score');
  if (el) el.textContent = formatInt(score);
}

export function setShields(shields, maxShields) {
  const el = $('#hud-shields');
  if (!el) return;
  el.textContent = '🛡️'.repeat(Math.max(0, shields)) + shieldArt().repeat(Math.max(0, maxShields - shields));
  el.setAttribute(
    'aria-label',
    `${shields} of ${maxShields} deflector shields remaining`,
  );
}

export function setStreak(streak) {
  const el = $('#hud-streak');
  if (!el) return;
  const mult = streakMultiplier(streak);
  el.textContent = `${streak}× streak${mult > 1 ? ` (${mult}× pts)` : ''}`;
}

export function setTimer(timeLeft, timed) {
  const pill = $('#hud-timer');
  const bar = $('#timer-bar');
  const track = $('#timer-track');

  if (pill) {
    pill.textContent = timed ? `${Math.max(0, timeLeft).toFixed(1)}s` : '∞';
    pill.classList.toggle('timer-danger', timed && timeLeft <= 5);
    pill.classList.toggle('hidden', false);
  }
  if (bar) bar.style.width = `${Math.min(100, Math.max(0, (timeLeft / ROUND_SECONDS) * 100))}%`;
  if (track) track.classList.toggle('hidden', !timed);
  if (pill) pill.classList.toggle('hidden', !timed);
}

export function resetTimer() {
  setTimer(ROUND_SECONDS, true);
}
