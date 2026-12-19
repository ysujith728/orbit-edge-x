import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest';
import { type Delta, type Snapshot } from '../../src/contracts';
import { fixtureSnapshot } from '../../src/fixture';
import { monitor, type MonitorState } from '../../src/monitor';
import { type DashboardSource, type StreamHandlers } from '../../src/source';

const NOW = 100_000;
const base = () => fixtureSnapshot(2, NOW);

function sourceHarness() {
  let handlers: StreamHandlers;
  let snapshot = base();
  let opens = 0;
  let closes = 0;
  let resolve: ((value: Snapshot) => void) | null = null;
  let delayed = false;
  const source: DashboardSource = {
    snapshot: async () => delayed ? new Promise<Snapshot>((done) => { resolve = done; }) : snapshot,
    stream: (newHandlers) => {
      handlers = newHandlers;
      opens += 1;
      queueMicrotask(newHandlers.open);
      return () => { closes += 1; };
    },
  };
  return {
    source, get handlers() { return handlers; }, get opens() { return opens; },
    get closes() { return closes; }, setSnapshot(value: Snapshot) { snapshot = value; },
    delay() { delayed = true; }, resolve() { resolve?.(snapshot); delayed = false; },
  };
}

const leaderDelta = (sequence: number): Delta => ({
  kind: 'leader', leader_id: null, schema_version: 1, sequence, timestamp_ms: NOW + 1,
});

describe('stream synchronization', () => {
  beforeEach(() => vi.useFakeTimers());
  afterEach(() => vi.useRealTimers());

  it('buffers ordered deltas while the initial snapshot is pending', async () => {
    const harness = sourceHarness();
    harness.delay();
    const states: MonitorState[] = [];
    const stop = monitor(harness.source, (state) => states.push(state));
    await vi.advanceTimersByTimeAsync(0);
    harness.handlers.delta(leaderDelta(base().sequence + 1));
    harness.resolve();
    await vi.advanceTimersByTimeAsync(0);
    expect(states.at(-1)?.connection).toBe('connected');
    expect(states.at(-1)?.snapshot?.leader_id).toBeNull();
    stop();
    expect(harness.closes).toBe(1);
  });

  it('detects a sequence gap, reconnects and reads a new authoritative snapshot', async () => {
    const harness = sourceHarness();
    const states: MonitorState[] = [];
    const stop = monitor(harness.source, (state) => states.push(state));
    await vi.advanceTimersByTimeAsync(0);
    const next = { ...base(), sequence: 8, leader_id: null };
    harness.setSnapshot(next);
    harness.handlers.delta(leaderDelta(8));
    expect(states.at(-1)?.connection).toBe('disconnected');
    expect(states.at(-1)?.message).toContain('gap');
    await vi.advanceTimersByTimeAsync(1000);
    expect(harness.opens).toBe(2);
    expect(states.at(-1)?.connection).toBe('connected');
    expect(states.at(-1)?.snapshot?.sequence).toBe(8);
    stop();
  });

  it('reconnects on transport loss and ignores callbacks from the prior generation', async () => {
    const harness = sourceHarness();
    const states: MonitorState[] = [];
    const stop = monitor(harness.source, (state) => states.push(state));
    await vi.advanceTimersByTimeAsync(0);
    const old = harness.handlers;
    old.close();
    old.delta(leaderDelta(4));
    await vi.advanceTimersByTimeAsync(1000);
    expect(states.at(-1)?.connection).toBe('connected');
    expect(states.at(-1)?.snapshot?.sequence).toBe(3);
    stop();
    old.open();
    await vi.advanceTimersByTimeAsync(1000);
    expect(harness.opens).toBe(2);
  });
});
