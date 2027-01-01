import { type Activity, type Alert, type CameraHealth, type Delta, type History, type Link, type NodeState, type Report, type Site, type Snapshot } from './contracts';
import { type DashboardSource, type StreamHandlers } from './source';
import { sampleGhost, samplePicture } from './sample';
import { applyDelta } from './state';

const names = ['edge-alpha', 'edge-bravo', 'edge-charlie', 'edge-delta', 'edge-echo'];
export type FixtureScenario = 'normal' | 'no-leader' | 'stale' | 'gap' | 'disconnect' | 'blind';

const places = [['Main gate', 5, 84], ['Stage entrance', 36, 10], ['Food court', 92, 66], ['Parking', 50, 98], ['Back gate', 90, 2]] as const;

export function fixtureSite(size: number): Site {
  return {
    name: 'Sample college fest',
    cameras: places.slice(0, size).map(([name, x, y], i) => ({ camera_id: `phone-${i + 1}`, name, x, y })),
    routes: [
      { source: 'phone-1', target: 'phone-2', hidden_area: 'Service lane', max_ms: 9_000 },
      { source: 'phone-2', target: 'phone-3', hidden_area: 'Library corner', max_ms: 12_000 },
      { source: 'phone-3', target: 'phone-5', hidden_area: 'Back stairs', max_ms: 10_000 },
    ].filter((route) => Number(route.source.at(-1)) <= size && Number(route.target.at(-1)) <= size),
  };
}

function fixtureHistory(nodes: NodeState[], now: number): History {
  return Object.fromEntries(nodes.map((node, i) => [node.node_id, Array.from({ length: 90 }, (_, step) => {
    const wave = (at: number) => Math.max(3, Math.min(100, (node.telemetry?.cpu_pct ?? 0) + 14 * Math.sin(at / 9 + i * 2) + 5 * Math.sin(at / 3)));
    return { at_ms: now - (89 - step) * 2_000, cpu_pct: wave(step), forecast_pct: wave(step + 2.5), inference_ms: 90 + i * 30, rtt_ms: 4 + i };
  })]));
}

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
  if (size > 1) links.push({ ...blank, id: 'predicted:fixture', kind: 'predicted', source: 'phone-1', target: 'phone-2', status: 'waiting', expected_at_ms: now + 7_000 });
  const alerts: Alert[] = size < 2 || scenario === 'blind' ? [] : [{
    id: 'fixture-alert', status: 'missing', timestamp_ms: now - 45_000, title: 'Expected arrival missed', synthetic: true,
    detail: 'A person left Main gate and was expected at Stage entrance. Please check: Service lane.',
    source_camera_id: 'phone-1', target_camera_id: 'phone-2', hidden_area: 'Service lane', left_at_ms: now - 54_000, review: null,
  }];
  const camera_health: CameraHealth[] = cameras.map((camera, i) => ({
    camera_id: camera.camera_id, kind: 'network', pace: ['active', 'waking', 'on_guard', 'idle', 'idle'][i],
    target_fps: [5, 5, 5, 2, 2][i], analysed: 1_200 + i * 140, frames_skipped: 3_100 + i * 90, reconnects: i === 2 ? 3 : 0,
  }));
  if (scenario === 'blind') {
    const stream = links.find(link => link.id === 'stream:phone-2') ?? links[0];
    stream.status = 'down';
    stream.fps = null;
  }
  return {
    schema_version: 1, sequence: 3, timestamp_ms: now,
    leader_id: scenario === 'no-leader' ? null : names[0],
    nodes, activity, cameras, links, alerts, camera_health, head: null, site: fixtureSite(size),
  };
}

export function fixtureSource(count: number, scenario: FixtureScenario): DashboardSource {
  let state = fixtureSnapshot(count, Date.now(), scenario);
  let gapSent = false;
  let disconnected = false;
  let missed = 1;
  let push: ((delta: Delta) => void) | undefined;

  return {
    async snapshot() { return state; },
    async ask(question) {
      const now = Date.now();
      const colour = ['red', 'blue', 'green'].find((word) => question.toLowerCase().includes(word));
      const person = /person|people|man|woman/i.test(question);
      const silent = state.nodes.slice(2, 3).map((node) => node.node_id);
      const answered = state.nodes.map((node) => node.node_id).filter((id) => !silent.includes(id));
      const all = (person ? [['red', 0, 240_000], ['blue', 0, 95_000], ['red', 1, 231_000]] : [['red', 0, 240_000]]) as [string, number, number][];
      return {
        sightings: all.filter(([shade, index]) => (!colour || shade === colour) && index < state.nodes.length).map(([shade, index, ago]) => ({
          node_id: names[index], camera_id: `phone-${index + 1}`, local_track_id: `${shade}-${person ? 'person' : 'backpack'}`,
          label: person ? 'person' : 'backpack', colour: shade, first_seen_ms: now - ago - 4_000, last_seen_ms: now - ago,
        })),
        answered, unavailable: silent, ignored_words: [], complete: !silent.length, answer_bytes: 176 * answered.length,
      };
    },
    async history() { return fixtureHistory(state.nodes, Date.now()); },
    reportUrl: null,
    async report(): Promise<Report> {
      const reviewed = (verdict: string) => state.alerts.filter((alert) => alert.review?.verdict === verdict).length;
      const real = 8 + reviewed('real');
      const false_alarm = 1 + reviewed('false_alarm');
      return {
        site: 'Sample college fest', duration_s: 1_860, synthetic: true,
        totals: { records: 4_812, duplicates: 6, replayed: 211, text_bytes: 1_310_000, pictures_analysed: 6_400, video_bytes: 6_200_000 },
        delay_ms: { samples: 4_601, median: 180, p95: 410 }, wake_lead_ms: { samples: 22, median: 2_300, p95: 4_100 },
        arrivals: { pending: 1, arrived: 22, missing: 9, arrived_late: 1, unverifiable: 2 },
        score: {
          real, false_alarm, unclear: reviewed('unclear'), unreviewed: state.alerts.filter((alert) => !alert.review).length,
          missed: missed, precision: real / (real + false_alarm), recall: real / (real + missed),
        },
        nodes: state.nodes.map((node, i) => ({
          node_id: node.node_id, times_offline: i === 2 ? 2 : 0, cpu_pct: { samples: 900, median: node.telemetry?.cpu_pct ?? 0, p95: Math.min(100, (node.telemetry?.cpu_pct ?? 0) + 18) },
          inference_ms: { samples: 900, median: 90 + i * 30, p95: 140 + i * 40 }, rtt_ms: { samples: 900, median: 4 + i, p95: 11 + i * 2 },
        })),
      };
    },
    async review(id, verdict, note) {
      state = { ...state, alerts: state.alerts.map((alert) => alert.id === id ? { ...alert, review: { verdict, note, at_ms: Date.now() } } : alert) };
      const alert = state.alerts.find((entry) => entry.id === id);
      if (alert) push?.({ schema_version: 1, sequence: state.sequence += 1, timestamp_ms: Date.now(), kind: 'alert', alert });
    },
    async logMissed() { missed += 1; },
    async clip(camera, since, until) {
      const from = Math.max(since, until - 6_000);
      const at_ms = Array.from({ length: Math.max(0, Math.floor((until - from) / 200)) }, (_, i) => Math.round(from + i * 200));
      return { at_ms, keep_ms: 600_000, synthetic: true, async picture(at) { return samplePicture(camera, at, (at - from) / (until - from), Date.now() - at < 150_000 && Date.now() - at > 90_000 ? 'blue' : 'red'); } };
    },
    async live(camera) {
      const stream = state.links.find((link) => link.id === `stream:${camera}`);
      if (stream?.status !== 'live') throw new Error('No picture from this camera right now');
      return async () => ({ bytes: 42_000, value: samplePicture(camera, Date.now(), (Date.now() % 7_000) / 7_000, ['blue', 'green', 'grey'][Number(camera.at(-1)) % 3]) });
    },
    async ghost(camera) {
      const stream = state.links.find((link) => link.id === `stream:${camera}`);
      if (stream?.status !== 'live') throw new Error('No picture from this camera right now');
      return async () => ({ bytes: 480, value: sampleGhost(Date.now(), (Date.now() % 7_000) / 7_000, ['blue', 'green', 'grey'][Number(camera.at(-1)) % 3], String(Math.floor(Date.now() / 7_000) % 90 + 1)) });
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
      push = handlers.delta;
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
