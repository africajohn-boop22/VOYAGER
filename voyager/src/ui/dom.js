export const $ = (selector, root = document) => root.querySelector(selector);
export const $$ = (selector, root = document) => Array.from(root.querySelectorAll(selector));

export function escapeHtml(value) {
  return String(value ?? '').replace(/[&<>"']/g, (char) => {
    switch (char) {
      case '&':
        return '&amp;';
      case '<':
        return '&lt;';
      case '>':
        return '&gt;';
      case '"':
        return '&quot;';
      default:
        return '&#39;';
    }
  });
}

export function setText(selectorOrEl, text) {
  const el = typeof selectorOrEl === 'string' ? $(selectorOrEl) : selectorOrEl;
  if (el) el.textContent = text;
}

export function show(el, visible = true) {
  if (!el) return;
  el.hidden = !visible;
}

export function toggleHidden(el, hidden, displayClass = 'flex') {
  if (!el) return;
  el.classList.toggle('hidden', hidden);
  if (displayClass) el.classList.toggle(displayClass, !hidden);
}

export function formatInt(value) {
  return Number(value || 0).toLocaleString('en-US');
}
