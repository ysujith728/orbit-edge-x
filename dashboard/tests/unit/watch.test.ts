import { describe, expect, it } from 'vitest';
import { headline } from '../../src/App';
import { linePath } from '../../src/Charts';
import { clock } from '../../src/format';
import { parseDelta, parseHistory, parseReport, parseSnapshot } from '../../src/contracts';
import { fixtureSnapshot, fixtureSource } from '../../src/fixture';
import { cameraText, curve, places, plateAbove, routes } from '../../src/SiteMap';
import { applyDelta } from '../../src/state';

const now = 1_800_000_000_000;
const calm = () => {
  const snapshot = fixtureSnapshot(2, now);
  return { ...snapshot, alerts: [], links: snapshot.links.filter((link) => link.kind !== 'predicted') };
};

describe('site map', () => {
  it('moves from quiet to expected, overdue and missing', () => {
    const base = fixtureSnapshot(2, now);
    expect(routes(calm(), now)[0].state).toBe('quiet');
    expect(routes(base, now)[0]).toMatchObject({ state: 'missing', area: 'Service lane' });
    const waiting = { ...base, alerts: [] };
    expect(routes(waiting, now)[0]).toMatchObject({ state: 'expected', label: 'Person due in 7 s' });
    const refreshed = { ...waiting, nodes: waiting.nodes.map(node => ({ ...node, last_seen_ms: now + 8_000 })) };
    expect(routes(refreshed, now + 8_000)[0].state).toBe('late');
    expect(routes(waiting, now + 8_000)[0].state).toBe('unverifiable');
  });

  it('stops showing an alert after someone reviews it', () => {
    const base = fixtureSnapshot(2, now);
    base.alerts[0].review = { verdict: 'real', note: '', at_ms: now };
    base.links = calm().links;
    expect(routes(base, now)[0].state).toBe('quiet');
  });

  it('places cameras that have no position', () => {
    const snapshot = { ...calm(), site: null };
    expect(places(snapshot).map((place) => place.x)).toEqual([25, 75]);
    expect(routes(snapshot, now)).toEqual([]);
  });

  it('keeps name plates off the paths and off each other', () => {
    const [low, high] = [{ camera_id: 'a', name: 'a', x: 10, y: 90 }, { camera_id: 'b', name: 'b', x: 60, y: 10 }];
    const path = [{ from: low, to: high }];
    expect(plateAbove(high, [low, high], path)).toBe(true);
    expect(plateAbove(low, [low, high], path)).toBe(false);
    expect(plateAbove(high, [low, high, { camera_id: 'c', name: 'c', x: 62, y: 0 }], path)).toBe(false);
    expect(plateAbove(high, [low, high], [])).toBe(false);
  });

  it('walks a curve from one camera to the other and separates the two directions', () => {
    const [a, b] = [{ x: 10, y: 90 }, { x: 90, y: 10 }];
    expect(curve(a, b).along(0)).toEqual(a);
    expect(curve(a, b).along(1)).toEqual(b);
    expect(curve(a, b).upTo(0.5)).toContain(`${curve(a, b).along(0.5).x.toFixed(2)} ${curve(a, b).along(0.5).y.toFixed(2)}`);
    expect(Math.abs(curve(a, b).along(0.5).x - curve(b, a).along(0.5).x)).toBeGreaterThan(10);
  });

  it('never calls a broken camera working', () => {
    expect(cameraText(calm(), 'phone-1', 'offline')).toBe('Not working');
    expect(cameraText({ ...calm(), camera_health: [] }, 'phone-1', 'active')).toBe('Working');
  });
});

describe('headline', () => {
  it('names both ends of the walk and never invents a position for a missing person', () => {
    const base = fixtureSnapshot(2, now);
    expect(headline(base, now).walk).toEqual({ from: 'Main gate', to: 'Stage entrance', progress: null });
    expect(headline({ ...base, site: null }, now).walk).toMatchObject({ from: 'phone-1', to: 'phone-2' });
    expect(headline({ ...base, alerts: [{ ...base.alerts[0], source_camera_id: null }] }, now).walk).toBeUndefined();
    expect(headline({ ...base, alerts: [] }, now).walk?.progress).toBeGreaterThan(0);
    expect(headline(calm(), now).walk).toBeUndefined();
  });

  it('does not say all clear while an arrival could not be checked', () => {
    const base = calm();
    const unsure = { ...fixtureSnapshot(2, now).alerts[0], status: 'unverifiable' as const };
    expect(headline({ ...base, alerts: [unsure] }, now)).toMatchObject({ tone: 'warn', title: 'One arrival could not be checked. Look at Service lane.' });
    const reviewed = { ...unsure, review: { verdict: 'unclear' as const, note: '', at_ms: now } };
    expect(headline({ ...base, alerts: [reviewed] }, now).title).toBe('All clear.');
  });

  it('dates an alert that is not from today', () => {
    expect(clock(now, now)).toMatch(/^\d\d:\d\d:\d\d$/);
    expect(clock(now - 86_400_000, now)).toMatch(/^\d+ \w+, \d\d:/);
    const base = fixtureSnapshot(2, now);
    expect(headline({ ...base, alerts: [{ ...base.alerts[0], timestamp_ms: now - 86_400_000 }] }, now).detail).toContain('Raised');
  });

  it('puts the most important thing first', () => {
    expect(headline(calm(), now)).toMatchObject({ tone: 'good', title: 'All clear.' });
    expect(headline(fixtureSnapshot(2, now), now).title).toBe('Someone did not arrive. Check Service lane.');
    expect(headline(calm(), now + 60_000).tone).toBe('warn');
    expect(headline({ ...calm(), nodes: [], cameras: [] }, now).title).toBe('Waiting for laptops to join.');
  });
});

describe('charts and results', () => {
  it('breaks the line where a reading is missing', () => {
    const path = linePath([1, 2, 3, 4].map((at) => ({ at, value: at === 2 ? null : at })), (at) => at, (value) => value);
    expect(path).toBe('M1.0 1.0M3.0 3.0L4.0 4.0');
  });

  it('keeps unmeasured values as null', async () => {
    const report = await fixtureSource(2, 'normal').report();
    const empty = { ...report, delay_ms: null, score: { ...report.score, precision: null } };
    expect(parseReport(empty)).toMatchObject({ delay_ms: null, score: { precision: null } });
    expect(() => parseReport({ ...report, score: { ...report.score, precision: 7 } })).toThrow();
    expect(parseHistory({ nodes: { a: [{ at_ms: 1 }] } }).a[0].cpu_pct).toBeNull();
  });
});

describe('contract additions', () => {
  it('accepts an older Head and applies camera health', () => {
    const { site, camera_health, ...older } = fixtureSnapshot(2, now);
    expect(site && camera_health.length).toBeTruthy();
    const snapshot = parseSnapshot(older);
    expect(snapshot).toMatchObject({ site: null, camera_health: [] });
    const next = applyDelta(snapshot, parseDelta({ schema_version: 1, sequence: 4, timestamp_ms: now, kind: 'camera_health', cameras: camera_health }));
    expect(next.camera_health).toHaveLength(2);
  });
});
