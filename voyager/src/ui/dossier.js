import { escapeHtml, formatInt } from './dom.js';
import { imageCandidates, creditFor } from '../game/nasa.js';

const KNOWLEDGE = {
  RICH: { label: 'FULL TELEMETRY', cls: 'border-emerald-400/40 bg-emerald-500/15 text-emerald-300' },
  TELESCOPE: { label: 'TELESCOPE ONLY', cls: 'border-sky-400/40 bg-sky-500/15 text-sky-300' },
  FRONTIER: { label: 'FRONTIER · INFERRED', cls: 'border-purple-400/40 bg-purple-500/15 text-purple-300' },
};

export function lightLeftText(wp) {
  if (!wp) return '';
  if (wp.lightYears == null) {
    return wp.id === 'edge'
      ? 'That light has travelled 13.8 billion years — released 380,000 years after the Big Bang.'
      : '';
  }

  const ly = wp.lightYears;
  if (ly === 0) return `Signals from here reach Earth in ${wp.lightTime}.`;
  if (ly < 0.01) return 'Signals from here reach Earth in well under a second.';
  if (ly < 1) return `Light needs ${wp.lightTime} to reach Earth.`;
  if (ly >= 100000) return `That light travelled ${formatInt(ly)} years to reach us.`;

  const year = 2026 - Math.round(ly);
  if (year <= 0) {
    return `You are seeing it as it was around ${Math.round(1 - year)} BC — ${formatInt(ly)} light-years away.`;
  }
  return `You are seeing it as it was in ${year} — ${formatInt(ly)} light-years away.`;
}

/**
 * Render the sensor dossier for an arrived waypoint.
 * @param {HTMLElement} el
 * @param {object} wp
 * @param {{answer?:string, tierName?:string, pct?:number|string, rank?:number, total?:number}} ctx
 */
export function renderDossier(el, wp, ctx = {}) {
  if (!el || !wp) return;

  const knowledge = KNOWLEDGE[wp.knowledge] ?? KNOWLEDGE.TELESCOPE;
  const image = imageCandidates(wp)[0];
  const credit = creditFor(wp);
  const facts = (wp.facts ?? [])
    .map((fact) => `<li class="dossier-fact">${escapeHtml(fact)}</li>`)
    .join('');
  const survey =
    ctx.answer && ctx.tierName
      ? `Arrived via <strong class="text-slate-200">${escapeHtml(ctx.answer)}</strong> · ${escapeHtml(
          ctx.tierName,
        )} · ${escapeHtml(String(ctx.pct ?? ''))}% sector survey` +
        (ctx.rank ? ` · rank ${ctx.rank}/${ctx.total}` : '')
      : '';

  el.innerHTML = `
    <div class="grid sm:grid-cols-[168px_1fr]">
      <div class="relative h-32 overflow-hidden bg-gradient-to-br from-slate-800 to-slate-950 sm:h-full sm:min-h-[150px]">
        <img class="dossier-img" src="${escapeHtml(image)}" alt="${escapeHtml(
          `NASA imagery of ${wp.name}`,
        )}" loading="lazy" />
        <div class="absolute inset-x-0 bottom-0 bg-gradient-to-t from-slate-950 via-slate-950/70 to-transparent px-2 pb-1 pt-5 text-[9px] leading-tight text-slate-300">
          ${escapeHtml(credit)}
        </div>
      </div>
      <div class="space-y-1.5 p-3">
        <div class="flex items-center justify-between gap-2">
          <span class="rounded border px-1.5 py-0.5 font-mono text-[9px] font-bold ${knowledge.cls}">${knowledge.label}</span>
          <span class="font-mono text-[10px] text-slate-400">${escapeHtml(wp.objectClass)}</span>
        </div>
        <div class="flex items-baseline justify-between gap-2">
          <h4 class="truncate text-sm font-black text-white">${escapeHtml(wp.name)}</h4>
          <span class="shrink-0 font-mono text-[10px] text-sky-300">${escapeHtml(wp.distLabel)}</span>
        </div>
        <div class="font-mono text-[10px] text-slate-400">
          ${escapeHtml(wp.catalog)} · light time ${escapeHtml(wp.lightTime)}
        </div>
        <p class="font-mono text-[10px] text-amber-300/90">${escapeHtml(lightLeftText(wp))}</p>
        <ul class="space-y-1 text-[11px] leading-snug text-slate-300">${facts}</ul>
        <details class="text-[11px] text-slate-400">
          <summary class="cursor-pointer font-mono text-[10px] uppercase tracking-wide text-sky-300">Sensor briefing</summary>
          <p class="mt-1 leading-snug">${escapeHtml(wp.desc)}</p>
        </details>
        ${
          survey
            ? `<div class="border-t border-slate-800 pt-1.5 font-mono text-[10px] text-slate-500">${survey}</div>`
            : ''
        }
      </div>
    </div>
  `;

  const img = el.querySelector('img');
  if (img) {
    img.addEventListener('error', () => {
      img.style.display = 'none';
    });
  }
  el.hidden = false;
}
