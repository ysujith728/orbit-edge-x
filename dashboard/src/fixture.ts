import { type Activity, type Alert, type Delta, type Link, type NodeState, type Snapshot } from './contracts';
import { type DashboardSource, type StreamHandlers } from './source';
import { applyDelta } from './state';

const names = ['edge-alpha', 'edge-bravo', 'edge-charlie', 'edge-delta', 'edge-echo'];
export type FixtureScenario = 'normal' | 'no-leader' | 'stale' | 'gap' | 'disconnect';

export function fixtureSnapshot(count: number, now: number, scenario: FixtureScenario = 'normal'): Snapshot {
  const size = Math.max(1, Math.min(5, count));
  const nodes: NodeState[] = names.slice(0, size).map((node_id, i) => ({
    node_id,
    endpoint: `http://192.168.1.${20 + i}:8766`,
    status: scenario === 'stale' && i === size - 1 ? 'active' : (i === 2 ? 'suspected' : 'active'),
    last_seen_ms: scenario === 'stale' && i === size - 1 ? now - 20_000 : now - i * 600,
    schedulable: i !== 2,
    capabilities: {
      cpu_cores: [8, 12, 4, 8, 6][i],
      memory_bytes: [16, 16, 8, 16, 8][i] * 1_000_000_000,
      providers: i === 0 ? ['cpu', 'gpu'] : ['cpu'], models: ['fixture-detector'],
    },
    telemetry: {
      timestamp_ms: scenario === 'stale' && i === size - 1 ? now - 20_000 : now - i * 600,
      cpu_pct: [37, 62, 89, 28, 45][i],
      available_memory_bytes: [9, 5, 2, 12, 4][i] * 1_000_000_000,
      queue_depth: [2, 5, 8, 0, 3][i], gpu_pct: i === 0 ? 43 : null,
    },
  }));
  const activity: Activity[] = [
    { id: 'fixture-3', kind: 'decision', timestamp_ms: now - 8_000, title: 'Placement evaluated', detail: 'edge-alpha selected for an eligible synthetic task.', node_id: names[0] },
    { id: 'fixture-2', kind: 'recovery', timestamp_ms: now - 21_000, title: 'Connection restored', detail: 'Fixture worker session recovered and snapshot synchronized.', node_id: names[0] },
    { id: 'fixture-1', kind: 'membership', timestamp_ms: now - 38_000, title: 'Node registered', detail: 'Fixture cluster inventory initialized.', node_id: names[0] },
  ];
  const cameras = nodes.map((node, i) => ({ camera_id: `phone-${i + 1}`, node_id: node.node_id, status: node.status }));
  const blank = { fps: null, rtt_ms: null, expected_at_ms: null };
  const links: Link[] = nodes.flatMap((node, i): Link[] => [
    { ...blank, id: `stream:phone-${i + 1}`, kind: 'stream', source: `phone-${i + 1}`, target: node.node_id, status: i === 2 ? 'waiting' : 'live', fps: i === 2 ? null : [12, 10, 0, 9.8, 11][i] },
    { ...blank, id: `control:${node.node_id}`, kind: 'control', source: node.node_id, target: 'head', status: i === 2 ? 'waiting' : 'live', rtt_ms: i === 2 ? null : [2, 8, 0, 5, 11][i] },
  ]);
  if (size > 1) links.push({ ...blank, id: 'predicted:fixture', kind: 'predicted', source: 'phone-1', target: 'phone-2', status: 'waiting', expected_at_ms: now + 6_000 });
  const alerts: Alert[] = [{
    id: 'fixture-alert', status: 'missing', timestamp_ms: now - 45_000, title: 'Expected arrival missed', synthetic: true,
    detail: 'A person left phone-1 and was expected at phone-2. Please check the area between them.',
  }];
  return {
    schema_version: 1, sequence: 3, timestamp_ms: now,
    leader_id: scenario === 'no-leader' ? null : names[0],
    nodes, activity, cameras, links, alerts, head: null,
  };
}

export function fixtureSource(count: number, scenario: FixtureScenario): DashboardSource {
  let state = fixtureSnapshot(count, Date.now(), scenario);
  let gapSent = false;
  let disconnected = false;

  return {
    async snapshot() { return state; },
    async ask() {
      const seen = Date.now() - 240_000;
      return {
        sightings: [{ node_id: names[0], camera_id: 'phone-1', local_track_id: 'fixture', label: 'backpack', colour: 'red', first_seen_ms: seen - 4_000, last_seen_ms: seen }],
        answered: [names[0]], unavailable: state.nodes.slice(2, 3).map((node) => node.node_id),
        ignored_words: [], complete: state.nodes.length < 3, answer_bytes: 176,
      };
    },
    async whatIf(node) {
      const camera = state.cameras.find((entry) => entry.node_id === node)?.camera_id ?? 'phone-1';
      const target = state.nodes.find((entry) => entry.node_id !== node && entry.status === 'active')?.node_id ?? null;
      return {
        failed_node: node, verdict: target ? 'all_cameras_covered' : 'all_cameras_lost',
        cameras: [{ camera_id: camera, moves_to: target, reason: target ? 'would_move' : 'no_laptop_has_room' }],
      };
    },
    stream(handlers: StreamHandlers) {
      const open = setTimeout(handlers.open, 10);
      const ticker = setInterval(() => {
        const now = Date.now();
        if (scenario === 'disconnect' && !disconnected) {
          disconnected = true;
          handlers.close();
          return;
        }
        if (scenario === 'gap' && !gapSent) {
          gapSent = true;
          state = { ...state, sequence: state.sequence + 2, timestamp_ms: now };
          const event: Delta = { schema_version: 1, sequence: state.sequence, timestamp_ms: now, kind: 'leader', leader_id: state.leader_id };
          handlers.delta(event);
          return;
        }
        const lastId = state.nodes.at(-1)?.node_id;
        for (const worker of state.nodes) {
          if (!worker.telemetry || worker.status !== 'active' || (scenario === 'stale' && worker.node_id === lastId)) continue;
          const event: Delta = {
            schema_version: 1, sequence: state.sequence + 1, timestamp_ms: now, kind: 'node_upsert',
            node: { ...worker, last_seen_ms: now, telemetry: { ...worker.telemetry, timestamp_ms: now } },
          };
          state = applyDelta(state, event);
          handlers.delta(event);
        }
      }, 2_000);
      return () => { clearTimeout(open); clearInterval(ticker); };
    },
  };
}
