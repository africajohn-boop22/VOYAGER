import { $, show } from './dom.js';

const FEEDBACK_TONES = {
  neutral: 'text-slate-400',
  good: 'text-emerald-300 font-bold',
  warn: 'text-amber-300 font-bold',
  bad: 'text-rose-300 font-bold',
};

export function initConsole() {
  setFeedback('Think obscure for a higher warp factor.', 'neutral');
}

export function renderPrompt(prompt) {
  const category = $('#q-category');
  const meta = $('#q-meta');
  const text = $('#q-text');
  const input = $('#answer-input');
  const hint = $('#hint-banner');
  const form = $('#answer-form');
  const reveal = $('#reveal');

  if (category) category.textContent = `${prompt.icon} ${prompt.genre.toUpperCase()}`;
  if (meta) {
    const count = prompt.entities.length;
    meta.textContent = `${count} valid answer${count === 1 ? '' : 's'} · ${
      prompt.source === 'WIKIDATA' ? '🌐 live Wikidata' : '📦 offline archive'
    }`;
  }
  if (text) text.textContent = prompt.q;

  if (input) input.value = '';
  if (hint) hint.hidden = true;
  show(form, true);
  show(reveal, false);
  show($('#q-loading'), false);

  setFeedback('Rarer answers propel the ship exponentially farther.', 'neutral');
  focusInput();
}

export function showForm() {
  show($('#answer-form'), true);
  show($('#reveal'), false);
  show($('#q-loading'), false);
  focusInput();
}

export function showReveal() {
  show($('#answer-form'), false);
  show($('#q-loading'), false);
  show($('#reveal'), true);
  // Move keyboard users straight to the forward action; the typing form is gone.
  setTimeout(() => {
    const next = $('#btn-next');
    if (next && !document.hidden) next.focus({ preventScroll: true });
  }, 30);
}

export function setFeedback(text, tone = 'neutral') {
  const el = $('#input-feedback');
  if (!el) return;
  el.textContent = text;
  el.className = `truncate ${FEEDBACK_TONES[tone] ?? FEEDBACK_TONES.neutral}`;
}

export function showHint(text) {
  const el = $('#hint-banner');
  if (!el) return;
  el.textContent = `🛰️ Sensor hint — ${text}`;
  el.hidden = false;
}

export function hideHint() {
  const el = $('#hint-banner');
  if (el) el.hidden = true;
}

export function clearInput() {
  const input = $('#answer-input');
  if (input) input.value = '';
}

export function readInput() {
  return $('#answer-input')?.value ?? '';
}

export function focusInput() {
  const input = $('#answer-input');
  if (!input) return;
  setTimeout(() => {
    if (!document.hidden) input.focus({ preventScroll: true });
  }, 40);
}
