/**
 * Fuzzy answer matching.
 *
 * Normalisation folds case, diacritics and punctuation, then compares against
 * the entity label and its curated aliases with a Damerau–Levenshtein distance
 * (adjacent transpositions count as one edit, so "einstien" is a one-typo miss).
 */

export function normalizeText(str) {
  return String(str ?? '')
    .toLowerCase()
    .normalize('NFD')
    .replace(/[\u0300-\u036f]/g, '')
    .replace(/&/g, ' and ')
    .replace(/\+/g, ' plus ')
    .replace(/#/g, ' sharp ')
    .replace(/['`’]/g, '')
    .replace(/[^a-z0-9\s]/g, ' ')
    .replace(/\b(the|a|an)\b/g, ' ')
    .replace(/\s+/g, ' ')
    .trim();
}

/** Optimal string alignment distance (Levenshtein + adjacent transposition). */
export function editDistance(a, b) {
  if (a === b) return 0;
  const m = a.length;
  const n = b.length;
  if (m === 0) return n;
  if (n === 0) return m;

  const d = Array.from({ length: m + 1 }, () => new Array(n + 1).fill(0));
  for (let i = 0; i <= m; i += 1) d[i][0] = i;
  for (let j = 0; j <= n; j += 1) d[0][j] = j;

  for (let i = 1; i <= m; i += 1) {
    for (let j = 1; j <= n; j += 1) {
      const cost = a[i - 1] === b[j - 1] ? 0 : 1;
      d[i][j] = Math.min(d[i - 1][j] + 1, d[i][j - 1] + 1, d[i - 1][j - 1] + cost);
      if (i > 1 && j > 1 && a[i - 1] === b[j - 2] && a[i - 2] === b[j - 1]) {
        d[i][j] = Math.min(d[i][j], d[i - 2][j - 2] + 1);
      }
    }
  }
  return d[m][n];
}

function pluralStem(word) {
  return word.length > 3 && word.endsWith('s') ? word.slice(0, -1) : word;
}

/** Distance that treats a trailing plural -s as free. */
export function tolerantDistance(a, b) {
  if (a === b) return 0;
  const d1 = editDistance(a, b);
  const sa = pluralStem(a);
  const sb = pluralStem(b);
  const d2 = sa === sb ? 0 : editDistance(sa, sb);
  return Math.min(d1, d2);
}

/** Typo budget by candidate length: short answers must be exact. */
export function typoBudget(length) {
  if (length >= 8) return 2;
  if (length >= 4) return 1;
  return 0;
}

/**
 * @returns {{entity: object, matchedAs: string, distance: number, exact: boolean}|null}
 */
export function matchAnswer(input, entities = []) {
  const norm = normalizeText(input);
  if (!norm) return null;

  let best = null;
  let bestDistance = Infinity;

  for (const entity of entities) {
    const candidates = [entity.label, ...(entity.aliases ?? [])];
    for (const candidate of candidates) {
      const normCandidate = normalizeText(candidate);
      if (!normCandidate) continue;

      if (normCandidate === norm) {
        return { entity, matchedAs: entity.label, distance: 0, exact: true };
      }

      const budget = typoBudget(Math.min(norm.length, normCandidate.length));
      if (budget === 0) continue;
      if (Math.abs(norm.length - normCandidate.length) > budget) continue;

      const distance = tolerantDistance(norm, normCandidate);
      if (distance <= budget && distance < bestDistance) {
        bestDistance = distance;
        best = { entity, matchedAs: entity.label, distance, exact: false };
      }
    }
  }

  return best;
}
