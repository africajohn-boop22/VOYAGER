import { describe, expect, it } from 'vitest';
import {
  TURN_ONE_LOGKM,
  advanceVoyage,
  milestoneFractions,
  nextLogKm,
  progressFraction,
  resolveWaypoint,
  waypointIndexForLogKm,
} from '../src/game/navigation.js';
import { COSMIC_WAYPOINTS, EDGE_LOGKM } from '../src/data/waypoints.js';

const runAt = (logKm, jumps = 0) => ({
  currentLogKm: logKm,
  currentWaypoint: resolveWaypoint(logKm).waypoint,
  jumps,
});

describe('turn one blueprint ladder', () => {
  it('maps each tier to its scripted destination', () => {
    expect(nextLogKm(2.61, 1, 0)).toBeCloseTo(5.58, 5); // Moon
    expect(nextLogKm(2.61, 2, 0)).toBeCloseTo(8.89, 5); // Jupiter
    expect(nextLogKm(2.61, 3, 0)).toBeCloseTo(9.65, 5); // Neptune
    expect(nextLogKm(2.61, 4, 0)).toBeCloseTo(13.6, 5); // Proxima
    expect(nextLogKm(2.61, 5, 0)).toBeCloseTo(16.79, 5); // Crab Nebula
  });

  it('resolves each scripted target to the intended waypoint', () => {
    const expected = {
      1: 'moon',
      2: 'jupiter',
      3: 'neptune',
      4: 'proxima',
      5: 'crab',
    };
    for (const [tier, id] of Object.entries(expected)) {
      const run = { currentLogKm: 2.61, currentWaypoint: resolveWaypoint(2.61).waypoint, jumps: 0 };
      const nav = advanceVoyage(run, Number(tier));
      expect(nav.waypoint.id, `tier ${tier}`).toBe(id);
    }
  });

  it('never regresses or exceeds the horizon', () => {
    expect(nextLogKm(20, 1, 0)).toBeGreaterThanOrEqual(20);
    expect(nextLogKm(23.5, 5, 0)).toBeLessThanOrEqual(EDGE_LOGKM);
  });
});

describe('later jumps', () => {
  it('always makes at least one waypoint of progress', () => {
    for (const tier of [1, 2, 3, 4, 5]) {
      for (const wp of COSMIC_WAYPOINTS.slice(0, -1)) {
        const logKm = nextLogKm(wp.logKm, tier, 1);
        const from = waypointIndexForLogKm(wp.logKm);
        const to = waypointIndexForLogKm(logKm);
        expect(to).toBeGreaterThan(from);
      }
    }
  });

  it('is monotonic and bounded by the horizon', () => {
    for (const tier of [1, 2, 3, 4, 5]) {
      let current = 5.58;
      for (let i = 0; i < 120; i += 1) {
        const next = nextLogKm(current, tier, 1);
        expect(next).toBeGreaterThanOrEqual(current);
        expect(next).toBeLessThanOrEqual(EDGE_LOGKM);
        current = next;
      }
      expect(current).toBe(EDGE_LOGKM);
    }
  });

  it('reaches the particle horizon for every tier', () => {
    for (const tier of [1, 2, 3, 4, 5]) {
      let run = runAt(2.61);
      let steps = 0;
      while (steps < 200 && run.currentWaypoint.id !== 'edge') {
        const nav = advanceVoyage(run, tier);
        run = {
          currentLogKm: nav.logKm,
          currentWaypoint: nav.waypoint,
          jumps: run.jumps + 1,
        };
        steps += 1;
      }
      expect(run.currentWaypoint.id).toBe('edge');
      expect(steps).toBeLessThan(80);
    }
  });
});

describe('progress', () => {
  it('spans Earth orbit to the particle horizon', () => {
    expect(progressFraction(COSMIC_WAYPOINTS[0].logKm)).toBe(0);
    expect(progressFraction(EDGE_LOGKM)).toBe(1);
    expect(progressFraction(EDGE_LOGKM + 5)).toBe(1);
    expect(progressFraction(-5)).toBe(0);
  });

  it('locates milestones inside the ladder', () => {
    const milestones = milestoneFractions();
    expect(milestones).toHaveLength(4);
    for (const milestone of milestones) {
      expect(milestone.fraction).toBeGreaterThanOrEqual(0);
      expect(milestone.fraction).toBeLessThanOrEqual(1);
    }
  });
});

describe('advanceVoyage', () => {
  it('flags the heliopause crossing', () => {
    const run = {
      currentLogKm: 9.77,
      currentWaypoint: resolveWaypoint(9.77).waypoint,
      jumps: 1,
    };
    const nav = advanceVoyage(run, 5);
    expect(nav.waypoint.logKm).toBeGreaterThan(10.26);
    expect(nav.crossedHeliopause).toBe(true);
  });

  it('flags victory at the horizon', () => {
    const run = {
      currentLogKm: 23.5,
      currentWaypoint: resolveWaypoint(23.5).waypoint,
      jumps: 3,
    };
    const nav = advanceVoyage(run, 5);
    expect(nav.victory).toBe(true);
    expect(nav.waypoint.id).toBe('edge');
  });
});

describe('10,000-run playthrough simulation', () => {
  it('every random voyage finishes, and none finish absurdly fast', () => {
    let totalJumps = 0;
    let minJumps = Infinity;
    let maxJumps = 0;

    for (let i = 0; i < 10000; i += 1) {
      let run = runAt(2.61);
      let steps = 0;

      while (steps < 200 && run.currentWaypoint.id !== 'edge') {
        const tier = 1 + Math.floor(Math.random() * 5);
        const nav = advanceVoyage(run, tier);
        run = {
          currentLogKm: nav.logKm,
          currentWaypoint: nav.waypoint,
          jumps: run.jumps + 1,
        };
        steps += 1;
      }

      expect(run.currentWaypoint.id).toBe('edge');
      totalJumps += steps;
      minJumps = Math.min(minJumps, steps);
      maxJumps = Math.max(maxJumps, steps);
    }

    const average = totalJumps / 10000;
    expect(average).toBeGreaterThan(6);
    expect(average).toBeLessThan(45);
    expect(minJumps).toBeGreaterThanOrEqual(5);
    expect(maxJumps).toBeLessThan(80);
  });
});
