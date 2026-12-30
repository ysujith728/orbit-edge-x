import { describe, expect, it } from 'vitest';
import { type Alert, type Link, parseDelta, parseSnapshot } from '../../src/contracts';
import { fixtureSnapshot } from '../../src/fixture';
import { arrivalText, linkText, orderedCameras } from '../../src/LiveMap';
import { applyDelta } from '../../src/state';
import { cameraStatus } from '../../src/ui';

const now = 1_800_000_000_000;
const stream: Link = {
  id: 'stream:phone-1', kind: 'stream', source: 'phone-1', target: 'edge-alpha',
  status: 'live', fps: 12, rtt_ms: null, expected_at_ms: null,
};

describe('live map contract', () => {
  it('accepts snapshots from a Head that predates the live map', () => {
    const { links, alerts, head, ...older } = fixtureSnapshot(2, now);
    expect(links.length + alerts.length).toBeGreaterThan(0);
    expect(head).toBeNull();
    expect(parseSnapshot(older)).toMatchObject({ links: [], alerts: [], head: null });
  });

  it('replaces links and updates an alert in place', () => {
    const start = fixtureSnapshot(2, now);
    const missing: Alert = { ...start.alerts[0], id: 'a', timestamp_ms: now };
    const envelope = { schema_version: 1, timestamp_ms: now };
    let state = applyDelta(start, parseDelta({ ...envelope, sequence: 4, kind: 'links', links: [stream] }));
    state = applyDelta(state, parseDelta({ ...envelope, sequence: 5, kind: 'alert', alert: missing }));
    state = applyDelta(state, parseDelta({ ...envelope, sequence: 6, kind: 'alert', alert: { ...missing, status: 'arrived_late' } }));
    expect(state.links).toEqual([stream]);
    expect(state.alerts.filter((alert) => alert.id === 'a').map((alert) => alert.status)).toEqual(['arrived_late']);
  });

  it('stays in step when the Head sends camera health', () => {
    const start = fixtureSnapshot(2, now);
    const next = applyDelta(start, parseDelta({ schema_version: 1, timestamp_ms: now, sequence: 4, kind: 'camera_health', cameras: [] }));
    expect(next).toMatchObject({ sequence: 4, nodes: start.nodes, links: start.links });
  });

  it('rejects unknown link states', () => {
    expect(() => parseDelta({
      schema_version: 1, sequence: 1, timestamp_ms: now, kind: 'links', links: [{ ...stream, status: 'perfect' }],
    })).toThrow();
  });
});

describe('live map wording', () => {
  it('never turns missing measurements into zero', () => {
    expect(linkText(undefined)).toBe('Link data unavailable');
    expect(linkText({ ...stream, fps: null })).toBe('Live, FPS unavailable');
    expect(linkText({ ...stream, kind: 'control' })).toBe('Head delay unavailable');
    expect(linkText({ ...stream, status: 'down' })).toBe('Disconnected');
  });

  it('counts down to an expected arrival', () => {
    expect(arrivalText(now + 3_200, now)).toBe('expected in 4 s');
    expect(arrivalText(now - 1, now)).toBe('due now');
  });

  it('shows a camera offline when only its stream is lost', () => {
    const state = fixtureSnapshot(1, now);
    state.links = [{ ...stream, status: 'down', fps: null }];
    expect(cameraStatus(state.cameras[0], state, now)).toBe('offline');
  });

  it('orders cameras by laptop so lines do not cross', () => {
    const state = fixtureSnapshot(3, now);
    state.cameras.reverse();
    expect(orderedCameras(state).map((camera) => camera.camera_id)).toEqual(['phone-1', 'phone-2', 'phone-3']);
  });
});
