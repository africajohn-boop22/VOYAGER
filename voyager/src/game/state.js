import { COSMIC_WAYPOINTS } from '../data/waypoints.js';

const RECORDS_KEY = 'voyager_records_v2';
const SETTINGS_KEY = 'voyager_settings_v2';

export const ROUND_SECONDS = 20;
export const MAX_SHIELDS = 3;

export const settings = {
  timed: true,
  audio: true,
};

export const records = {
  bestLogKm: COSMIC_WAYPOINTS[0].logKm,
  bestDistLabel: COSMIC_WAYPOINTS[0].distLabel,
  bestScore: 0,
  runs: 0,
  bestStreak: 0,
};

function readJson(key) {
  try {
    return JSON.parse(localStorage.getItem(key) || 'null');
  } catch {
    return null;
  }
}

function writeJson(key, value) {
  try {
    localStorage.setItem(key, JSON.stringify(value));
  } catch {
    /* private mode / quota — records simply do not persist */
  }
}

export function loadRecords() {
  const saved = readJson(RECORDS_KEY);
  if (saved && typeof saved === 'object') {
    records.bestLogKm = Number(saved.bestLogKm) || COSMIC_WAYPOINTS[0].logKm;
    records.bestDistLabel = saved.bestDistLabel || COSMIC_WAYPOINTS[0].distLabel;
    records.bestScore = Number(saved.bestScore) || 0;
    records.runs = Number(saved.runs) || 0;
    records.bestStreak = Number(saved.bestStreak) || 0;
  }
  return records;
}

export function saveRecords() {
  writeJson(RECORDS_KEY, { ...records });
}

export function loadSettings() {
  const saved = readJson(SETTINGS_KEY);
  if (saved && typeof saved === 'object') {
    settings.timed = saved.timed !== false;
    settings.audio = saved.audio !== false;
  }
  return settings;
}

export function saveSettings() {
  writeJson(SETTINGS_KEY, { ...settings });
}

export function createRun() {
  const start = COSMIC_WAYPOINTS[0];
  return {
    active: true,
    phase: 'TYPING', // TYPING | REVEAL | IDLE
    score: 0,
    shields: MAX_SHIELDS,
    maxShields: MAX_SHIELDS,
    streak: 0,
    bestStreak: 0,
    jumps: 0,
    mythicCount: 0,
    rarest: null, // { label, pct, tierName }
    currentLogKm: start.logKm,
    currentWaypoint: start,
    currentIndex: 0,
    flightLog: [
      { kind: 'departure', waypoint: start, answer: 'DEPARTURE', tierName: 'LAUNCH', pts: 0 },
    ],
    used: new Set(),
    currentPrompt: null,
    timeLeft: ROUND_SECONDS,
    lastTickSec: ROUND_SECONDS,
    completed: false,
    forcedTier: null,
    answered: 0,
    hints: 0,
  };
}

/** Persist the outcome of a finished run. Returns which records improved. */
export function commitRun(run) {
  const improved = { distance: false, score: false, streak: false };

  if (run.currentWaypoint.logKm > records.bestLogKm) {
    records.bestLogKm = run.currentWaypoint.logKm;
    records.bestDistLabel = run.currentWaypoint.distLabel;
    improved.distance = true;
  }
  if (run.score > records.bestScore) {
    records.bestScore = run.score;
    improved.score = true;
  }
  if (run.bestStreak > records.bestStreak) {
    records.bestStreak = run.bestStreak;
    improved.streak = true;
  }

  records.runs += 1;
  saveRecords();
  return improved;
}
