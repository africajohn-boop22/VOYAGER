import './styles/tailwind.css';

import { SpaceEngine } from './engine/space.js';
import {
  initFlow,
  startVoyage,
  submitAnswer,
  advance,
  endVoyage,
  useHint,
  setGenre,
  toggleSource,
  toggleTimed,
  openAtlas,
  closeAtlas,
  tick,
  setRuntimeEnabled,
  forceTier,
  debugJump,
  debugShield,
  debugTimeout,
  getRun,
} from './game/flow.js';
import { loadRecords, loadSettings, saveSettings, settings, records } from './game/state.js';
import { COSMIC_WAYPOINTS } from './data/waypoints.js';
import { imageCandidates } from './game/nasa.js';
import { $ } from './ui/dom.js';
import { initHud, setRecords, showTelemetry, setTimer } from './ui/hud.js';
import { initConsole, readInput, clearInput } from './ui/console.js';
import { initAtlas } from './ui/atlas.js';
import { showScreen } from './ui/screens.js';

loadSettings();
loadRecords();

const canvas = $('#space-canvas');
const engine = canvas ? new SpaceEngine(canvas) : null;

initHud();
initConsole();
initAtlas();
initFlow(engine);

/* --------------------------- launch / control --------------------------- */

function bind(id, event, handler) {
  const el = typeof id === 'string' ? $(id) : id;
  if (!el) return;
  el.addEventListener(event, handler);
}

function beginVoyage() {
  startVoyage();
}

bind('#btn-start', 'click', beginVoyage);
bind('#btn-again', 'click', beginVoyage);

bind('#btn-home', 'click', () => {
  showScreen('start');
  showTelemetry(false);
  setRecords();
  if (engine) {
    const wp = COSMIC_WAYPOINTS[0];
    engine.setDestination(wp, imageCandidates(wp));
  }
});

bind('#btn-end', 'click', () => {
  const run = getRun();
  if (run.active && run.phase === 'REVEAL') endVoyage('command');
  else if (run.active) endVoyage('command');
});

bind('#answer-form', 'submit', (event) => {
  event.preventDefault();
  submitAnswer(readInput());
  clearInput();
});

bind('#btn-next', 'click', () => advance());
bind('#btn-hint', 'click', () => useHint());

bind('#genre-select', 'change', (event) => setGenre(event.target.value));
bind('#btn-source', 'click', () => toggleSource());

bind('#btn-clock', 'click', () => {
  const timed = toggleTimed();
  saveSettings();
  const button = $('#btn-clock');
  if (button) {
    button.textContent = timed ? '🚨 20s clock' : '🕊️ Zen clock';
    button.classList.toggle('border-amber-400/60', !timed);
    button.classList.toggle('text-amber-200', !timed);
  }
});

bind('#btn-sound', 'click', () => {
  settings.audio = !settings.audio;
  saveSettings();
  setRuntimeEnabled(settings.audio);
  const button = $('#btn-sound');
  if (button) {
    button.textContent = settings.audio ? '🔊' : '🔇';
    button.setAttribute('aria-pressed', String(settings.audio));
    button.classList.toggle('opacity-60', !settings.audio);
  }
});

bind('#btn-map', 'click', () => openAtlas());
bind('#btn-close-atlas', 'click', () => closeAtlas());

bind('#atlas-modal', 'click', (event) => {
  if (event.target.id === 'atlas-modal') closeAtlas();
});

/* ------------------------------ keyboard ------------------------------- */

window.addEventListener('keydown', (event) => {
  const run = getRun();
  const atlasOpen = !$('#atlas-modal')?.classList.contains('hidden');

  if (event.key === 'Escape' && atlasOpen) {
    closeAtlas();
    return;
  }

  if (event.key === 'Enter' && run.phase === 'REVEAL' && !atlasOpen) {
    const active = document.activeElement;
    if (active?.id === 'answer-input') return;
    event.preventDefault();
    advance();
  }
});

/* -------------------------------- loop --------------------------------- */

let last = performance.now();

function frame(now) {
  const dt = Math.min(0.1, Math.max(0, (now - last) / 1000));
  last = now;

  engine?.render(dt);
  tick(dt);

  requestAnimationFrame(frame);
}

requestAnimationFrame(frame);

/* Keep the canvas art and ambient warp alive behind the launch screen. */
if (engine) {
  const wp = COSMIC_WAYPOINTS[0];
  engine.setDestination(wp, imageCandidates(wp));
}

/* Initial HUD/source state. */
showTelemetry(false);
setTimer(settings.timed ? 20 : 0, settings.timed);
if (!settings.audio) {
  const button = $('#btn-sound');
  if (button) {
    button.textContent = '🔇';
    button.setAttribute('aria-pressed', 'false');
  }
}
if (!settings.timed) {
  const button = $('#btn-clock');
  if (button) button.textContent = '🕊️ Zen clock';
}
setRuntimeEnabled(settings.audio);
showScreen('start');

const recordsPill = $('#records-pill');
if (recordsPill) recordsPill.classList.remove('hidden');

/* --------------------------- debug utilities --------------------------- */

const params = new URLSearchParams(window.location.search);
if (params.has('debug')) {
  const strip = $('#debug-strip');
  if (strip) {
    strip.classList.remove('hidden');
    strip.classList.add('flex');

    const addButton = (label, handler) => {
      const button = document.createElement('button');
      button.type = 'button';
      button.className =
        'cursor-pointer rounded border border-fuchsia-400/40 bg-fuchsia-500/15 px-1.5 py-0.5 hover:bg-fuchsia-500/30';
      button.textContent = label;
      button.addEventListener('click', handler);
      strip.appendChild(button);
    };

    addButton('T1', () => forceTier(1));
    addButton('T3', () => forceTier(3));
    addButton('T5', () => forceTier(5));
    addButton('Auto', () => forceTier(null));
    addButton('+🛡', () => debugShield(1));
    addButton('−🛡', () => debugShield(-1));
    addButton('Timeout', () => debugTimeout());

    const jump = document.createElement('select');
    jump.className =
      'cursor-pointer rounded border border-fuchsia-400/40 bg-slate-900 px-1 py-0.5 text-fuchsia-200';
    jump.innerHTML =
      '<option value="">Jump to…</option>' +
      COSMIC_WAYPOINTS.map((wp) => `<option value="${wp.id}">${wp.name}</option>`).join('');
    jump.addEventListener('change', () => {
      if (jump.value) debugJump(jump.value);
    });
    strip.appendChild(jump);

    const record = document.createElement('span');
    record.textContent = `best ${records.bestDistLabel}`;
    strip.appendChild(record);
  }
}
