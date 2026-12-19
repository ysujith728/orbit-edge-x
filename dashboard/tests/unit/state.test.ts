import { describe, expect, it } from 'vitest';
import { parseDelta, parseSnapshot, type Delta } from '../../src/contracts';
import { fixtureSnapshot } from '../../src/fixture';
import { applyDelta, currentLeader, displayStatus, SequenceGap, telemetryStale } from '../../src/state';
import { liveSource } from '../../src/source';

const NOW = 123_456;

describe('dashboard contract and state', () => {
  it.each([1, 2, 3, 4, 5])('validates a dynamic %i-node snapshot', (count) => {
    const input = fixtureSnapshot(count, NOW);
    expect(parseSnapshot(input).nodes).toHaveLength(count);
    expect(parseSnapshot(input).cameras).toHaveLength(count);
  });

  it('rejects malformed schemas, percent values, duplicate nodes and invalid timestamps', () => {
    const snapshot = fixtureSnapshot(2, NOW);
    expect(() => parseSnapshot({ ...snapshot, schema_version: 2 })).toThrow();
    expect(() => parseSnapshot({ ...snapshot, sequence: -1 })).toThrow();
    expect(() => parseSnapshot({ ...snapshot, nodes: [snapshot.nodes[0], snapshot.nodes[0]] })).toThrow();
    expect(() => parseSnapshot({ ...snapshot, timestamp_ms: Number.MAX_SAFE_INTEGER })).toThrow();
    expect(() => parseDelta({ schema_version: 1, sequence: 4, timestamp_ms: NOW, kind: 'telemetry',
      node_id: 'edge-alpha', telemetry: { timestamp_ms: NOW, cpu_pct: 150 } })).toThrow();
  });

  it('distinguishes missing GPU and stale timestamps from measured zero', () => {
    const snapshot = parseSnapshot(fixtureSnapshot(2, NOW, 'stale'));
    expect(snapshot.nodes[1].telemetry?.gpu_pct).toBeNull();
    expect(telemetryStale(snapshot.nodes[1], NOW)).toBe(true);
    expect(displayStatus(snapshot.nodes[1], NOW)).toBe('stale');
    expect(currentLeader(fixtureSnapshot(2, NOW, 'no-leader'), NOW)).toBeUndefined();
  });

  it('rejects gaps, deduplicates sequences and ignores older telemetry', () => {
    const snapshot = fixtureSnapshot(2, NOW);
    const delta: Delta = {
      schema_version: 1, sequence: snapshot.sequence + 1, timestamp_ms: NOW + 1,
      kind: 'telemetry', node_id: 'edge-alpha',
      telemetry: { timestamp_ms: NOW - 1_000, cpu_pct: 10, available_memory_bytes: null, queue_depth: null, gpu_pct: null },
    };
    const next = applyDelta(snapshot, delta);
    expect(next.nodes[0].telemetry?.cpu_pct).toBe(snapshot.nodes[0].telemetry?.cpu_pct);
    expect(next.sequence).toBe(delta.sequence);
    expect(applyDelta(next, delta)).toBe(next);
    expect(() => applyDelta(next, { ...delta, sequence: next.sequence + 2 })).toThrow(SequenceGap);
  });

  it('handles removing a leader/worker and its camera inventory', () => {
    const snapshot = fixtureSnapshot(3, NOW);
    const next = applyDelta(snapshot, {
      schema_version: 1, sequence: snapshot.sequence + 1, timestamp_ms: NOW,
      kind: 'node_remove', node_id: snapshot.leader_id!,
    });
    expect(next.nodes).toHaveLength(2);
    expect(next.cameras).toHaveLength(2);
    expect(next.leader_id).toBeNull();
  });

  it('retains fresher telemetry when an older node event arrives', () => {
    const snapshot = fixtureSnapshot(1, NOW);
    const next = applyDelta(snapshot, {
      schema_version: 1, sequence: snapshot.sequence + 1, timestamp_ms: NOW + 1,
      kind: 'node_upsert', node: {
        ...snapshot.nodes[0], last_seen_ms: NOW + 1,
        telemetry: { ...snapshot.nodes[0].telemetry!, timestamp_ms: NOW - 1, cpu_pct: 0 },
      },
    });
    expect(next.nodes[0].telemetry?.cpu_pct).toBe(snapshot.nodes[0].telemetry?.cpu_pct);
    const equal = applyDelta(next, {
      schema_version: 1, sequence: next.sequence + 1, timestamp_ms: NOW + 2,
      kind: 'node_upsert', node: {
        ...next.nodes[0], last_seen_ms: NOW + 2,
        telemetry: { ...next.nodes[0].telemetry!, cpu_pct: 99 },
      },
    });
    expect(equal.nodes[0].telemetry?.cpu_pct).toBe(snapshot.nodes[0].telemetry?.cpu_pct);
  });

  it('cleans removed memberships from snapshot and ordered deltas', () => {
    const snapshot = fixtureSnapshot(3, NOW);
    const retired = { ...snapshot.nodes[0], status: 'removed' as const };
    const parsed = parseSnapshot({ ...snapshot, nodes: [retired, ...snapshot.nodes.slice(1)] });
    expect(parsed.nodes).toHaveLength(2);
    expect(parsed.cameras).toHaveLength(2);
    expect(parsed.leader_id).toBeNull();
    const next = applyDelta(snapshot, {
      schema_version: 1, sequence: 4, timestamp_ms: NOW, kind: 'node_upsert', node: retired,
    });
    expect(next.nodes).toHaveLength(2);
    expect(next.cameras).toHaveLength(2);
    expect(next.leader_id).toBeNull();
    const final = applyDelta(next, {
      schema_version: 1, sequence: 5, timestamp_ms: NOW, kind: 'camera_upsert',
      camera: { ...next.cameras[0], status: 'removed' },
    });
    expect(final.cameras).toHaveLength(1);
  });

  it('marks future-skewed heartbeat and telemetry as stale', () => {
    const snapshot = fixtureSnapshot(1, NOW);
    const future = { ...snapshot.nodes[0], last_seen_ms: NOW + 2_001,
      telemetry: { ...snapshot.nodes[0].telemetry!, timestamp_ms: NOW + 2_001 } };
    expect(displayStatus(future, NOW)).toBe('stale');
    expect(telemetryStale(future, NOW)).toBe(true);
    expect(currentLeader({ ...snapshot, nodes: [future] }, NOW)).toBeUndefined();
  });

  it('retains the latest 100 activity entries by timestamps despite delayed delivery', () => {
    const snapshot = fixtureSnapshot(1, NOW);
    const entries = Array.from({ length: 110 }, (_, index) => ({
      ...snapshot.activity[0], id: String(index), timestamp_ms: NOW + index,
    }));
    const parsed = parseSnapshot({ ...snapshot, activity: entries });
    expect(parsed.activity).toHaveLength(100);
    expect(parsed.activity[0].id).toBe('109');
    const next = applyDelta(parsed, { schema_version: 1, sequence: 4, timestamp_ms: NOW + 111,
      kind: 'activity', activity: { ...entries[0], id: 'delayed-event', timestamp_ms: NOW - 10 },
    });
    expect(next.activity).toEqual(parsed.activity);
  });

  it.each(['relative/path', 'file:///tmp/x', 'https://api.example/path', 'https://api.example/?q=1', 'http://a:b@localhost'])('rejects invalid API origin %s', (origin) => {
    expect(() => liveSource(origin)).toThrow();
  });
});
