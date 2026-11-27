import { $, escapeHtml, formatInt, toggleHidden } from './dom.js';
import { waypointIndex } from '../data/waypoints.js';
import { records } from '../game/state.js';

const SCREENS = {
  start: '#screen-start',
  game: '#screen-game',
  end: '#screen-end',
};

export function showScreen(name) {
  for (const [key, selector] of Object.entries(SCREENS)) {
    const el = $(selector);
    if (!el) continue;
    const visible = key === name;
    el.classList.toggle('hidden', !visible);
    if (key === 'end') el.classList.toggle('flex', visible);
    if (key === 'start') el.classList.toggle('flex', visible);
  }
}

export function renderFlightLog(run) {
  const list = $('#flight-log');
  if (!list) return;
  list.innerHTML = '';

  run.flightLog.forEach((entry, i) => {
    const wp = entry.waypoint;
    const row = document.createElement('div');
    row.className =
      'flex items-center justify-between gap-3 rounded-xl border border-slate-800 bg-slate-950/80 p-3 text-xs';
    const detail =
      entry.kind === 'departure'
        ? 'Spacedock departure'
        : `Typed <strong class="text-slate-200">${escapeHtml(entry.answer)}</strong> · ${escapeHtml(
            entry.tierName,
          )}${entry.pct != null ? ` (${escapeHtml(String(entry.pct))}%)` : ''}`;

    row.innerHTML = `
      <div class="flex min-w-0 items-center gap-2.5">
        <span class="shrink-0 font-mono font-bold text-sky-400">#${String(i).padStart(2, '0')}</span>
        <div class="min-w-0">
          <div class="truncate font-extrabold text-white">
            ${escapeHtml(wp.name)}
            <span class="font-mono font-normal text-slate-400">(${escapeHtml(wp.distLabel)})</span>
          </div>
          <div class="truncate text-[11px] text-slate-400">${detail}</div>
        </div>
      </div>
      <span class="shrink-0 font-mono font-black text-amber-300">
        ${entry.kind === 'departure' ? 'START' : `+${formatInt(entry.pts)}`}
      </span>
    `;
    list.appendChild(row);
  });
}

/**
 * @param {object} run
 * @param {{victory:boolean, reason:'shields'|'command'|'victory', improved:object}} outcome
 */
export function renderEndScreen(run, outcome) {
  const { victory, reason, improved } = outcome;
  const wp = run.currentWaypoint;
  const index = waypointIndex(wp.id);

  const badge = $('#end-badge');
  const prefix = $('#end-title-prefix');
  const name = $('#end-name');
  const distance = $('#end-distance');

  if (victory) {
    if (badge) {
      badge.textContent = '🌌 Particle horizon reached';
      badge.className =
        'inline-block rounded-full border border-amber-400/50 bg-amber-400/15 px-3 py-0.5 font-mono text-[11px] font-extrabold uppercase text-amber-300';
    }
    if (prefix) prefix.textContent = 'You reached';
  } else if (reason === 'command') {
    if (badge) {
      badge.textContent = '🖖 Voyage concluded at command';
      badge.className =
        'inline-block rounded-full border border-sky-400/40 bg-sky-500/15 px-3 py-0.5 font-mono text-[11px] font-extrabold uppercase text-sky-300';
    }
    if (prefix) prefix.textContent = 'Reached';
  } else {
    if (badge) {
      badge.textContent = '🛡️ Deflector shields depleted';
      badge.className =
        'inline-block rounded-full border border-rose-400/30 bg-rose-500/15 px-3 py-0.5 font-mono text-[11px] font-extrabold uppercase text-rose-300';
    }
    if (prefix) prefix.textContent = 'Reached';
  }

  if (name) name.textContent = wp.name;
  if (distance) {
    const improvedNote = improved.distance ? ' · new distance record' : '';
    distance.textContent = `${wp.distLabel} from Earth · stop ${index} of 26 · ${wp.region}${improvedNote}`;
  }

  const score = $('#end-score');
  if (score) score.textContent = formatInt(run.score);
  const jumps = $('#end-jumps');
  if (jumps) jumps.textContent = String(run.jumps);
  const rarest = $('#end-rarest');
  if (rarest) {
    rarest.textContent = run.rarest ? `${run.rarest.label} (${run.rarest.pct}%)` : 'None';
  }

  const achievements = [];
  if (victory) achievements.push('Crossed 46.5 billion light-years');
  if (run.bestStreak >= 4) achievements.push(`${run.bestStreak}× streak`);
  if (run.mythicCount > 0) achievements.push(`${run.mythicCount} transwarp hit${run.mythicCount === 1 ? '' : 's'}`);
  if (improved.score) achievements.push('new score record');
  if (run.hints === 0) achievements.push('no hints used');

  const again = $('#btn-again');
  if (again) again.textContent = victory ? '🖖 Fly again' : '🖖 Launch again';

  renderFlightLog(run);

  const list = $('#flight-log');
  if (list && achievements.length) {
    const ribbon = document.createElement('div');
    ribbon.className =
      'rounded-xl border border-emerald-400/30 bg-emerald-500/10 p-2 text-[11px] text-emerald-200';
    ribbon.textContent = `🖖 ${achievements.join(' · ')}`;
    list.prepend(ribbon);
  }

  showScreen('end');
}

export function showAtlas(visible) {
  const modal = $('#atlas-modal');
  if (!modal) return;
  toggleHidden(modal, !visible, 'flex');
}

export function recordsLine() {
  return `Best ${records.bestDistLabel} · ${formatInt(records.bestScore)} pts · ${records.runs} voyages`;
}
