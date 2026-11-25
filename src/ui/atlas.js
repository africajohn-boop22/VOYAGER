import { COSMIC_WAYPOINTS, WAYPOINT_ZONES, waypointIndex } from '../data/waypoints.js';
import { escapeHtml } from './dom.js';
import { lightLeftText } from './dossier.js';
import { creditFor } from '../game/nasa.js';

let detailEl = null;

const knowledgeLabel = (wp) =>
  wp.knowledge === 'RICH' ? 'FULL TELEMETRY' : wp.knowledge === 'FRONTIER' ? 'FRONTIER' : 'TELESCOPE ONLY';

export function initAtlas() {
  detailEl = document.getElementById('atlas-detail');
  const grid = document.getElementById('atlas-grid');
  if (!grid) return;

  grid.addEventListener('click', (event) => {
    const button = event.target.closest('[data-waypoint-id]');
    if (!button) return;
    const wp = COSMIC_WAYPOINTS.find((w) => w.id === button.dataset.waypointId);
    if (wp) showAtlasDetail(wp);
  });
}

export function renderAtlas({ currentId, reachedLogKm, visitedIds }) {
  const grid = document.getElementById('atlas-grid');
  if (!grid) return;

  const reached = Math.max(reachedLogKm ?? 0, 0);
  const visited = visitedIds ?? new Set();
  grid.innerHTML = '';

  for (const zone of WAYPOINT_ZONES) {
    const nodes = COSMIC_WAYPOINTS.filter((wp) => wp.zone === zone);
    if (!nodes.length) continue;

    const heading = document.createElement('div');
    heading.className =
      'col-span-full mt-1 flex items-center gap-2 font-mono text-[9px] font-bold uppercase tracking-widest text-slate-500 first:mt-0';
    heading.innerHTML = `<span>${escapeHtml(zone)}</span><span class="h-px flex-1 bg-slate-800"></span>`;
    grid.appendChild(heading);

    for (const wp of nodes) {
      const index = waypointIndex(wp.id);
      const isCurrent = wp.id === currentId;
      const isVisited = visited.has(wp.id) || reached >= wp.logKm - 0.15;

      const button = document.createElement('button');
      button.type = 'button';
      button.dataset.waypointId = wp.id;
      button.className = `atlas-node rounded-xl border p-2 ${
        isCurrent
          ? 'border-amber-400/70 bg-amber-400/10'
          : isVisited
            ? 'border-sky-400/40 bg-sky-500/10'
            : 'border-slate-800 bg-slate-950/70'
      }`;
      button.innerHTML = `
        <div class="flex items-center justify-between gap-2 font-mono text-[9px]">
          <span class="text-slate-400">#${String(index).padStart(2, '0')} · ${escapeHtml(knowledgeLabel(wp))}</span>
          ${
            isCurrent
              ? '<span class="rounded bg-amber-400/20 px-1.5 py-0.5 font-bold text-amber-300">HERE</span>'
              : isVisited
                ? '<span class="rounded bg-emerald-500/15 px-1.5 py-0.5 font-bold text-emerald-300">CHARTED</span>'
                : '<span class="text-slate-600">UNCHARTED</span>'
          }
        </div>
        <div class="mt-1 flex items-baseline justify-between gap-2">
          <span class="truncate text-xs font-black text-white">${escapeHtml(wp.name)}</span>
          <span class="shrink-0 font-mono text-[9px] ${isVisited ? 'text-sky-300' : 'text-slate-500'}">${escapeHtml(wp.distLabel)}</span>
        </div>
      `;
      grid.appendChild(button);
    }
  }

  if (detailEl) {
    detailEl.hidden = true;
    detailEl.innerHTML = '';
  }
}

export function showAtlasDetail(wp) {
  if (!detailEl || !wp) return;

  const facts = (wp.facts ?? [])
    .map((fact) => `<li class="dossier-fact">${escapeHtml(fact)}</li>`)
    .join('');

  detailEl.innerHTML = `
    <div class="flex flex-wrap items-baseline justify-between gap-2">
      <span class="text-sm font-black text-white">${escapeHtml(wp.name)}</span>
      <span class="text-sky-300">${escapeHtml(wp.distLabel)} · ${escapeHtml(wp.lightTime)}</span>
    </div>
    <div class="text-slate-500">${escapeHtml(wp.catalog)} · ${escapeHtml(wp.objectClass)} · ${escapeHtml(
      knowledgeLabel(wp),
    )}</div>
    <div class="text-amber-300/90">${escapeHtml(lightLeftText(wp))}</div>
    <ul class="mt-1 space-y-1 text-[11px] leading-snug">${facts}</ul>
    <p class="mt-1 text-[11px] leading-snug text-slate-400">${escapeHtml(wp.desc)}</p>
    <div class="mt-1 text-[10px] text-slate-600">Image: ${escapeHtml(creditFor(wp))}</div>
  `;
  detailEl.hidden = false;
}

/** Deep link helper for the flight summary: index → waypoint. */
export function waypointAt(index) {
  return COSMIC_WAYPOINTS[index] ?? null;
}

export function formatDistanceLine(wp) {
  return `${wp.distLabel} from Earth · ${wp.region}`;
}

export function atlasSummary() {
  const richest = COSMIC_WAYPOINTS.filter((w) => w.knowledge === 'RICH').length;
  return `${COSMIC_WAYPOINTS.length} waypoints · ${richest} with in-situ telemetry`;
}
