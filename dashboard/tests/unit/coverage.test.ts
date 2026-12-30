import { describe, expect, it } from 'vitest';
import { coverage } from '../../src/coverage';
import { fixtureSnapshot, fixtureSource } from '../../src/fixture';
import { headline } from '../../src/App';
import { routes } from '../../src/SiteMap';
import { traffic } from '../../src/Traffic';

const now = 1_800_000_000_000;
describe('coverage', () => {
  it('retains configured paths when a worker never registers', () => {
    const s = fixtureSnapshot(2, now);
    s.cameras.pop();
    s.alerts = [];
    expect(coverage(s, now)).toMatchObject({ live: 1, ready: 0, total: 1 });
    expect(coverage(s, now).rows[1]).toMatchObject({ reason: 'Start the assigned worker', fps: null });
    expect(headline(s, now).tone).toBe('warn');
  });
  it('does not combine a prior worker stream with the new owner', () => {
    const s = fixtureSnapshot(2, now);
    s.cameras[1].node_id = s.nodes[0].node_id;
    expect(coverage(s, now).rows[1].verified).toBe(false);
  });
  it('distinguishes unavailable, zero and expired metrics', () => {
    const s = fixtureSnapshot(2, now);
    s.nodes[0].telemetry!.cpu_pct = 0;
    s.links[0].fps = 0;
    s.links[1].rtt_ms = null;
    expect(coverage(s, now).rows[0]).toMatchObject({ cpu: 0, fps: 0, rtt: null });
    expect(coverage(s, now + 6_000).rows[0]).toMatchObject({ cpu: null, fps: null, rtt: null });
  });
  it('does not call an empty site or missing Head clear', () => {
    const s = fixtureSnapshot(2, now, 'no-leader');
    s.alerts = [];
    expect(headline(s, now).tone).toBe('warn');
    expect(headline({ ...s, site: null, cameras: [], leader_id: s.nodes[0].node_id }, now).tone).toBe('warn');
  });
  it('keeps an unresolved missing alert ahead of a different blind walk on the same route', () => {
    const s = fixtureSnapshot(2, now);
    s.alerts.unshift({ ...s.alerts[0], id: 'blind', status: 'unverifiable' });
    expect(routes(s, now)[0].state).toBe('missing');
  });
});

describe('traffic model', () => {
  it('uses decimal units and a matched duration, including a larger metadata load', async () => {
    const report = await fixtureSource(2, 'normal').report();
    report.duration_s = 2;
    report.totals.text_bytes = 1_250_000;
    expect(traffic(report, 2, 2)).toEqual({ video: 1_000_000, bytes: 1_250_000, kbps: 5000, share: 125 });
    report.totals.text_bytes = 0;
    expect(traffic(report, 2, 2)?.kbps).toBe(0);
    expect(traffic({ ...report, duration_s: 0 }, 2, 2)).toBeNull();
    expect(traffic(report, 0, 2)).toBeNull();
    expect(traffic(report, 1, NaN)).toBeNull();
  });
});
