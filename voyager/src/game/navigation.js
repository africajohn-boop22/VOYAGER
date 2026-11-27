import { COSMIC_WAYPOINTS, EDGE_LOGKM } from '../data/waypoints.js';
import { TIERS } from '../data/tiers.js';

/**
 * Turn-1 destinations, straight from the design brief.
 * Common → Moon · Uncommon → Jupiter · Rare → Neptune
 * Deep Cut → Proxima Centauri · One-in-a-Million → Crab Nebula
 */
export const TURN_ONE_LOGKM = {
  1: 5.58, // The Moon
  2: 8.89, // Jupiter
  3: 9.65, // Neptune
  4: 13.6, // Proxima Centauri — leaves the Solar System
  5: 16.79, // Crab Nebula
};

/** Tolerance used when snapping a log-distance onto the nearest node. */
const SNAP_TOLERANCE = 0.15;
const MIN_STEP = 0.12;

export function waypointIndexForLogKm(logKm) {
  let nearest = -1;
  let nearestDiff = Infinity;

  for (let i = 0; i < COSMIC_WAYPOINTS.length; i += 1) {
    const diff = Math.abs(COSMIC_WAYPOINTS[i].logKm - logKm);
    if (diff <= SNAP_TOLERANCE && diff < nearestDiff) {
      nearest = i;
      nearestDiff = diff;
    }
  }

  if (nearest >= 0) return nearest;

  // Between nodes: report the last waypoint actually passed.
  let index = 0;
  for (let i = 0; i < COSMIC_WAYPOINTS.length; i += 1) {
    if (COSMIC_WAYPOINTS[i].logKm <= logKm) index = i;
    else break;
  }
  return index;
}

export function resolveWaypoint(logKm) {
  const index = waypointIndexForLogKm(logKm);
  return { waypoint: COSMIC_WAYPOINTS[index], index };
}

/**
 * Advance along the ladder.
 *
 * Turn 1 teleports to the tier's scripted destination. Afterwards the jump
 * covers a fraction of the remaining logarithmic distance, but never less than
 * one whole waypoint — so a valid answer always makes visible progress.
 */
export function nextLogKm(currentLogKm, tierLevel, jumpIndex) {
  if (jumpIndex === 0) {
    const target = TURN_ONE_LOGKM[tierLevel] ?? TURN_ONE_LOGKM[1];
    return Math.min(EDGE_LOGKM, Math.max(currentLogKm, target));
  }

  const remaining = Math.max(0, EDGE_LOGKM - currentLogKm);
  const fraction = TIERS[tierLevel]?.fraction ?? 0.1;
  const raw = currentLogKm + Math.max(MIN_STEP, remaining * fraction);

  const index = waypointIndexForLogKm(currentLogKm);
  const nextNode = COSMIC_WAYPOINTS[Math.min(index + 1, COSMIC_WAYPOINTS.length - 1)];
  const floor = nextNode.logKm + 0.001;

  return Math.min(EDGE_LOGKM, Math.max(raw, floor));
}

/** 0 → Earth orbit, 1 → particle horizon. Drives the altitude track. */
export function progressFraction(logKm) {
  const start = COSMIC_WAYPOINTS[0].logKm;
  return Math.min(1, Math.max(0, (logKm - start) / (EDGE_LOGKM - start)));
}

export const MILESTONES = [
  { id: 'leo', label: 'EARTH' },
  { id: 'heliopause', label: 'HELIOPAUSE' },
  { id: 'sgrA', label: 'GALACTIC CORE' },
  { id: 'edge', label: '46.5B LY' },
];

export function milestoneFractions() {
  return MILESTONES.map((m) => {
    const wp = COSMIC_WAYPOINTS.find((w) => w.id === m.id);
    return { ...m, fraction: wp ? progressFraction(wp.logKm) : 0 };
  });
}

/**
 * Full navigation step for one valid answer.
 *
 * @returns {{logKm:number, waypoint:object, index:number, victory:boolean,
 *            previous:object, crossedHeliopause:boolean}}
 */
export function advanceVoyage(run, tierLevel) {
  const previous = run.currentWaypoint;
  const jumpIndex = run.jumps;
  const logKm = nextLogKm(run.currentLogKm, tierLevel, jumpIndex);
  const { waypoint, index } = resolveWaypoint(logKm);

  return {
    logKm,
    waypoint,
    index,
    victory: waypoint.id === 'edge',
    previous,
    crossedHeliopause: previous.logKm <= 10.26 && waypoint.logKm > 10.26,
  };
}
