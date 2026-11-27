import { COSMIC_WAYPOINTS, waypointById, waypointIndex } from '../data/waypoints.js';
import { promptsForGenre, shuffled } from '../data/prompts/index.js';
import { streakMultiplier } from '../data/tiers.js';
import { matchAnswer } from './fuzzy.js';
import { classifyEntity } from './rarity.js';
import { advanceVoyage } from './navigation.js';
import { createRun, commitRun, records, settings, ROUND_SECONDS } from './state.js';
import { WikidataPools } from './wikidata.js';
import { imageCandidates } from './nasa.js';
import { BridgeAudio } from '../engine/audio.js';
import * as hud from '../ui/hud.js';
import * as bridge from '../ui/console.js';
import { renderDossier } from '../ui/dossier.js';
import { renderAtlas } from '../ui/atlas.js';
import { showScreen, renderEndScreen, showAtlas } from '../ui/screens.js';
import { $, escapeHtml, formatInt } from '../ui/dom.js';

export const wiki = new WikidataPools();
export const audio = new BridgeAudio();

let engine = null;
let run = createRun();
let localDeck = [];
let lastPromptId = null;

export function getRun() {
  return run;
}

export function initFlow(spaceEngine) {
  engine = spaceEngine;
  wiki.onChange = updateSourceUI;
  updateSourceUI();
}

function updateSourceUI() {
  const label = $('#source-label');
  const status = $('#source-status');
  const button = $('#btn-source');

  if (label) label.textContent = wiki.enabled ? '🌐 Wikidata' : '📦 Offline';
  if (status) {
    status.textContent = wiki.enabled
      ? wiki.statusLabel()
      : 'Offline curated archive · always available';
  }
  if (button) {
    button.className = wiki.enabled
      ? 'cursor-pointer truncate rounded-xl border border-emerald-400/50 bg-emerald-500/15 px-2 py-2 text-xs font-bold text-emerald-300 transition hover:bg-emerald-500/25 focus-visible:outline focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-amber-300'
      : 'cursor-pointer truncate rounded-xl border border-slate-700 bg-slate-900 px-2 py-2 text-xs font-bold text-slate-300 transition hover:bg-slate-800 focus-visible:outline focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-amber-300';
    button.setAttribute('aria-pressed', String(wiki.enabled));
    button.title = wiki.enabled
      ? 'Using live Wikidata pools — click for the offline archive'
      : 'Using the offline curated archive — click for live Wikidata pools';
  }
}

function takeLocalPrompt() {
  if (localDeck.length === 0) {
    localDeck = shuffled(promptsForGenre(wiki.genre));
  }
  let prompt = localDeck.pop();
  if (localDeck.length > 0 && prompt?.id === lastPromptId) {
    localDeck.unshift(prompt);
    prompt = localDeck.pop();
  }
  lastPromptId = prompt?.id ?? lastPromptId;
  return prompt;
}

function updateDestination(wp) {
  if (!engine || !wp) return;

  hud.setZone(wp);
  hud.setDistance(wp);
  engine.setDestination(wp, imageCandidates(wp));

  const index = waypointIndex(wp.id);
  for (const offset of [1, 2]) {
    const neighbour = COSMIC_WAYPOINTS[index + offset];
    if (neighbour) engine.art.ensure(neighbour.id, imageCandidates(neighbour));
  }
}

function setNextButton({ danger = false, final = false, victory = false } = {}) {
  const button = $('#btn-next');
  if (!button) return;

  if (victory) {
    button.textContent = '🌌 Final log';
    button.className =
      'shrink-0 cursor-pointer rounded-2xl bg-gradient-to-r from-amber-400 to-orange-500 px-6 py-3 text-xs font-black uppercase tracking-wider text-slate-950 transition hover:brightness-110 focus-visible:outline focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-amber-300 sm:text-sm';
  } else if (danger || final) {
    button.textContent = '📊 Voyage log';
    button.className =
      'shrink-0 cursor-pointer rounded-2xl bg-gradient-to-r from-rose-500 to-amber-500 px-6 py-3 text-xs font-black uppercase tracking-wider text-white transition hover:brightness-110 focus-visible:outline focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-amber-300 sm:text-sm';
  } else {
    button.textContent = 'Next warp vector ↵';
    button.className =
      'shrink-0 cursor-pointer rounded-2xl bg-gradient-to-r from-sky-400 via-cyan-300 to-emerald-300 px-6 py-3 text-xs font-black uppercase tracking-wider text-slate-950 transition hover:brightness-110 focus-visible:outline focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-amber-300 sm:text-sm';
  }
}

export function startVoyage() {
  audio.unlock();
  audio.computerChirp();

  run = createRun();
  localDeck = [];
  lastPromptId = null;

  showScreen('game');
  hud.showTelemetry(true);
  hud.setScore(0);
  hud.setShields(run.shields, run.maxShields);
  hud.setStreak(0);
  hud.setTimer(ROUND_SECONDS, settings.timed);
  hud.setDistance(run.currentWaypoint);
  hud.setZone(run.currentWaypoint);

  updateDestination(run.currentWaypoint);
  loadNextPrompt();
  wiki.warmUp();
}

export function loadNextPrompt() {
  run.phase = 'TYPING';
  run.timeLeft = ROUND_SECONDS;
  run.lastTickSec = ROUND_SECONDS;

  const prompt = wiki.takePrompt() ?? takeLocalPrompt();
  run.currentPrompt = prompt;

  bridge.renderPrompt(prompt);
  hud.setStreak(run.streak);
  hud.setTimer(run.timeLeft, settings.timed);
}

function renderSpectrum(entities) {
  const el = $('#spectrum-inline');
  if (!el) return;
  const first = entities[0]?.label ?? '';
  const last = entities[entities.length - 1]?.label ?? '';
  el.innerHTML = `Common: <strong class="text-slate-200">${escapeHtml(first)}</strong> · 1-in-a-Million: <strong class="text-amber-300">${escapeHtml(last)}</strong>`;
}

export function submitAnswer(raw) {
  if (!run.active || run.phase !== 'TYPING') return;

  const prompt = run.currentPrompt;
  if (!prompt) return;

  const typed = raw == null ? null : String(raw).trim();

  if (typed === '') {
    bridge.setFeedback('⚠️ Enter an answer before engaging warp drive.', 'warn');
    return;
  }

  const matched = typed == null ? null : matchAnswer(typed, prompt.entities);
  const key = matched ? `${prompt.q}::${matched.entity.label}` : null;
  const duplicate = Boolean(key && run.used.has(key));

  run.phase = 'REVEAL';
  bridge.showReveal();

  const banner = $('#result-banner');
  const tierBadge = $('#result-tier');
  const warpBadge = $('#result-warp');
  const titleEl = $('#result-title');
  const subEl = $('#result-sub');
  const pointsEl = $('#result-points');
  const dossier = $('#dossier');

  if (!matched || duplicate) {
    audio.shieldHit();
    run.shields = Math.max(0, run.shields - 1);
    run.streak = 0;

    if (banner) {
      banner.className =
        'flex items-center justify-between gap-3 rounded-2xl border border-rose-500/60 bg-rose-500/10 p-3 text-rose-100';
    }
    if (tierBadge) {
      tierBadge.className =
        'rounded border border-rose-400 bg-rose-500/25 px-2 py-0.5 font-mono text-[10px] font-black uppercase text-rose-200';
      tierBadge.textContent = 'Warp core stall';
    }
    if (warpBadge) warpBadge.textContent = '−1 deflector shield';

    if (tierBadge && run.shields <= 0) tierBadge.textContent = 'Critical';

    if (typed == null) {
      titleEl.textContent = '🚨 Red alert: subspace clock expired';
      subEl.textContent = 'Voyager held station while the shields absorbed another hit.';
    } else if (duplicate) {
      titleEl.textContent = `🔁 Duplicate coordinates: “${matched.entity.label}” already logged`;
      subEl.textContent = 'The navigation computer requires a unique entity on every jump.';
    } else {
      titleEl.textContent = `❌ Unrecognised target: “${typed}”`;
      subEl.textContent = 'That answer is not in this sector’s valid-answer pool.';
    }

    if (pointsEl) {
      pointsEl.textContent = '+0 pts';
      pointsEl.className =
        'shrink-0 rounded-xl bg-rose-950/85 px-3 py-1 font-mono text-base font-black text-rose-300 sm:text-lg';
    }
    if (dossier) dossier.hidden = true;

    setNextButton({ danger: run.shields <= 0, final: run.shields <= 0 });
    bridge.setFeedback(
      run.shields <= 0 ? 'Shields down — end the voyage to log it.' : 'Shield drained — recalibrate on the next vector.',
      'bad',
    );
  } else {
    run.used.add(key);

    const rarity = classifyEntity(matched.entity, prompt.entities);
    const effectiveTier = run.forcedTier ?? rarity.tierLevel;
    const nav = advanceVoyage(run, effectiveTier);

    run.jumps += 1;
    run.answered += 1;
    run.streak += 1;
    run.bestStreak = Math.max(run.bestStreak, run.streak);

    if (rarity.tierLevel === 5) run.mythicCount += 1;
    if (!run.rarest || rarity.pct < run.rarest.pct) {
      run.rarest = { label: matched.entity.label, pct: rarity.pct, tierName: rarity.tierName };
    }

    run.currentLogKm = nav.logKm;
    run.currentWaypoint = nav.waypoint;
    run.currentIndex = nav.index;
    run.completed = nav.victory;

    const mult = streakMultiplier(run.streak);
    const earned = Math.round(rarity.basePts * mult);
    run.score += earned;

    let shieldNote = '';
    if (run.shields < run.maxShields && (rarity.tierLevel === 5 || run.streak % 4 === 0)) {
      run.shields += 1;
      shieldNote = ' · 🛡️ shield recharged';
    }

    run.flightLog.push({
      kind: 'arrival',
      waypoint: nav.waypoint,
      answer: matched.entity.label,
      tierName: rarity.tierName,
      pct: rarity.pct,
      pts: earned,
    });

    if (engine) engine.warpBurst(effectiveTier);
    audio.warp(effectiveTier);

    if (banner) {
      banner.className = `flex items-center justify-between gap-3 rounded-2xl border p-3 ${rarity.bannerClass}`;
    }
    if (tierBadge) {
      tierBadge.className = `rounded px-2 py-0.5 font-mono text-[10px] font-black uppercase ${rarity.badgeClass}`;
      tierBadge.textContent = `Tier ${rarity.tierLevel}: ${rarity.tierName} · ${rarity.pct}%`;
    }
    if (warpBadge) warpBadge.textContent = rarity.warpLabel;

    if (titleEl) {
      titleEl.textContent = nav.victory
        ? `🌌 “${matched.entity.label}” → Particle horizon reached${shieldNote}`
        : `✅ “${matched.entity.label}” → arrived at ${nav.waypoint.name}${shieldNote}`;
    }

    if (subEl) {
      if (nav.victory) {
        subEl.textContent =
          '46.5 billion light-years from Earth. There is no further charted space.';
      } else if (nav.crossedHeliopause) {
        subEl.textContent = `🌌 Heliopause crossed — you have officially left the Solar System (${nav.waypoint.distLabel} from Earth).`;
      } else {
        subEl.textContent = `Distance from Earth: ${nav.waypoint.distLabel} · light travel time ${nav.waypoint.lightTime}`;
      }
    }

    if (pointsEl) {
      pointsEl.textContent = `+${formatInt(earned)} PTS`;
      pointsEl.className =
        'shrink-0 rounded-xl bg-slate-950/85 px-3 py-1 font-mono text-base font-black text-amber-300 sm:text-lg';
    }

    renderDossier(dossier, nav.waypoint, {
      answer: matched.entity.label,
      tierName: rarity.tierName,
      pct: rarity.pct,
      rank: rarity.rank,
      total: rarity.total,
    });

    renderSpectrum(prompt.entities);
    updateDestination(nav.waypoint);
    bridge.setFeedback(
      rarity.tierLevel === 5
        ? 'Transwarp hit. That answer was genuinely rare.'
        : 'Coordinates accepted. Next vector?',
      'good',
    );

    setNextButton({ victory: nav.victory });
  }

  hud.setScore(run.score);
  hud.setShields(run.shields, run.maxShields);
  hud.setStreak(run.streak);
}

export function advance() {
  if (run.phase !== 'REVEAL') return;

  if (run.completed) {
    endVoyage('victory');
    return;
  }
  if (run.shields <= 0) {
    endVoyage('shields');
    return;
  }

  audio.computerChirp();
  loadNextPrompt();
}

export function endVoyage(reason = 'command') {
  if (!run.active) return;

  run.active = false;
  run.phase = 'IDLE';

  if (reason === 'victory') {
    run.score += 500 + run.shields * 250;
    audio.victory();
  } else if (reason === 'shields') {
    audio.defeat();
  } else {
    audio.computerChirp();
  }

  const improved = commitRun(run);
  hud.setRecords();
  hud.showTelemetry(false);
  renderEndScreen(run, {
    victory: reason === 'victory',
    reason,
    improved,
  });
}

export function useHint() {
  if (!run.currentPrompt || run.phase !== 'TYPING') return;
  run.hints += 1;
  audio.computerChirp();
  bridge.showHint(run.currentPrompt.hint);
}

export function setGenre(genre) {
  wiki.setGenre(genre);
  localDeck = [];
  lastPromptId = null;
  if (run.active && run.phase === 'TYPING') loadNextPrompt();
}

export function toggleSource() {
  audio.computerChirp();
  wiki.setEnabled(!wiki.enabled);
}

export function toggleTimed() {
  audio.computerChirp();
  settings.timed = !settings.timed;
  hud.setTimer(run.timeLeft, settings.timed);
  return settings.timed;
}

export function tick(dt) {
  if (!run.active || !settings.timed || run.phase !== 'TYPING') return;

  const atlas = $('#atlas-modal');
  if (document.hidden || (atlas && !atlas.classList.contains('hidden'))) return;

  run.timeLeft = Math.max(0, run.timeLeft - dt);
  hud.setTimer(run.timeLeft, true);

  const whole = Math.ceil(run.timeLeft);
  if (whole <= 5 && whole > 0 && whole < run.lastTickSec) {
    run.lastTickSec = whole;
    audio.alertTick();
  }

  if (run.timeLeft <= 0) submitAnswer(null);
}

export function openAtlas() {
  const visited = new Set(run.flightLog.map((entry) => entry.waypoint.id));
  showAtlas(true);
  renderAtlas({
    currentId: run.currentWaypoint.id,
    reachedLogKm: Math.max(run.currentLogKm, records.bestLogKm),
    visitedIds: visited,
  });
}

export function closeAtlas() {
  showAtlas(false);
}

export function setRuntimeEnabled(enabled) {
  audio.setEnabled(enabled);
}

/* ----------------------------- debug helpers ---------------------------- */

export function forceTier(level) {
  run.forcedTier = level ? Number(level) : null;
}

export function debugJump(id) {
  const wp = waypointById(id);
  if (!wp) return;
  run.currentLogKm = wp.logKm;
  run.currentWaypoint = wp;
  run.currentIndex = waypointIndex(id);
  run.completed = wp.id === 'edge';
  hud.setDistance(wp);
  hud.setZone(wp);
  updateDestination(wp);
  if (run.phase === 'REVEAL') {
    renderDossier($('#dossier'), wp, {});
  }
}

export function debugShield(delta) {
  run.shields = Math.max(0, Math.min(run.maxShields, run.shields + delta));
  hud.setShields(run.shields, run.maxShields);
}

export function debugTimeout() {
  if (run.active && run.phase === 'TYPING') submitAnswer(null);
}
