export type NodeStatus = 'active' | 'suspected' | 'offline' | 'draining' | 'removed';
export type CameraStatus = NodeStatus | 'unavailable';
export type Connection = 'connecting' | 'connected' | 'resyncing' | 'disconnected';

export interface Telemetry {
  timestamp_ms: number;
  cpu_pct: number | null;
  available_memory_bytes: number | null;
  queue_depth: number | null;
  gpu_pct: number | null;
}

export interface NodeState {
  node_id: string;
  endpoint: string;
  status: NodeStatus;
  last_seen_ms: number;
  schedulable: boolean;
  capabilities: {
    cpu_cores: number | null;
    memory_bytes: number | null;
    providers: string[];
    models: string[];
  };
  telemetry: Telemetry | null;
}

export interface CameraState {
  camera_id: string;
  node_id: string;
  status: CameraStatus;
}

export interface Activity {
  id: string;
  kind: 'decision' | 'recovery' | 'membership';
  timestamp_ms: number;
  title: string;
  detail: string;
  node_id: string | null;
}

export interface Link {
  id: string;
  kind: 'stream' | 'control' | 'predicted';
  source: string;
  target: string;
  status: 'live' | 'waiting' | 'down';
  fps: number | null;
  rtt_ms: number | null;
  expected_at_ms: number | null;
}

export interface Alert {
  id: string;
  status: 'missing' | 'arrived_late' | 'unverifiable';
  timestamp_ms: number;
  title: string;
  detail: string;
  synthetic: boolean;
  source_camera_id: string | null;
  target_camera_id: string | null;
  hidden_area: string | null;
  /** When the person was last seen leaving. Older Heads do not send it. */
  left_at_ms: number | null;
  review: Review | null;
}

export type Verdict = 'real' | 'false_alarm' | 'unclear';

export interface Review {
  verdict: Verdict;
  note: string;
  at_ms: number;
}

export interface CameraHealth {
  camera_id: string;
  kind: string;
  pace: string | null;
  target_fps: number | null;
  analysed: number | null;
  frames_skipped: number;
  reconnects: number;
}

export interface Site {
  name: string;
  cameras: { camera_id: string; name: string; x: number; y: number }[];
  routes: { source: string; target: string; hidden_area: string | null; max_ms: number }[];
}

export interface HistoryRow {
  at_ms: number;
  cpu_pct: number | null;
  forecast_pct: number | null;
  inference_ms: number | null;
  rtt_ms: number | null;
}

export type History = Record<string, HistoryRow[]>;

export interface Spread {
  samples: number;
  median: number;
  p95: number;
}

export interface Report {
  site: string;
  duration_s: number;
  synthetic: boolean | null;
  totals: { records: number; duplicates: number; replayed: number; text_bytes: number; pictures_analysed: number; video_bytes: number | null };
  delay_ms: Spread | null;
  wake_lead_ms: Spread | null;
  arrivals: { pending: number; arrived: number; missing: number; arrived_late: number; unverifiable: number };
  score: {
    real: number; false_alarm: number; unclear: number; unreviewed: number; missed: number;
    precision: number | null; recall: number | null;
  };
  nodes: { node_id: string; times_offline: number; cpu_pct: Spread | null; inference_ms: Spread | null; rtt_ms: Spread | null }[];
}

/** A fixed Head is a separate process; an elected one is also a node. */
export interface HeadInfo {
  node_id: string;
  mode: 'fixed' | 'elected';
}

export interface Sighting {
  node_id: string; camera_id: string; local_track_id: string; label: string;
  colour: string | null; first_seen_ms: number; last_seen_ms: number;
}

/** One tracked object in a picture. Edges are left, top, right and bottom, from 0 to 1. */
export interface Box { track_id: string; label: string; colour: string | null; edges: [number, number, number, number] }
export interface ClipLink { node_id: string; expires_ms: number; index_url: string | null; picture_url: string | null; ghost_url: string | null }
export interface GhostFigure { track_id: string | null; colour: string | null; points: ([number, number] | null)[] }
/** Body points and outlines of one moment. It holds no picture. */
export interface GhostFrame { at_ms: number; aspect: number; figures: GhostFigure[]; outlines: Box[]; synthetic: boolean }
export interface ClipIndex { at_ms: number[]; keep_ms: number; synthetic: boolean }

export interface SearchAnswer {
  sightings: Sighting[];
  answered: string[];
  unavailable: string[];
  ignored_words: string[];
  complete: boolean;
  answer_bytes: number;
}

export interface WhatIfAnswer {
  failed_node: string;
  verdict: string;
  cameras: { camera_id: string; moves_to: string | null; reason: string }[];
}

export interface Snapshot {
  schema_version: 1;
  sequence: number;
  timestamp_ms: number;
  leader_id: string | null;
  nodes: NodeState[];
  cameras: CameraState[];
  activity: Activity[];
  head: HeadInfo | null;
  links: Link[];
  alerts: Alert[];
  camera_health: CameraHealth[];
  site: Site | null;
}

type Change =
  | { kind: 'node_upsert'; node: NodeState }
  | { kind: 'node_remove'; node_id: string }
  | { kind: 'camera_upsert'; camera: CameraState }
  | { kind: 'camera_remove'; camera_id: string }
  | { kind: 'telemetry'; node_id: string; telemetry: Telemetry }
  | { kind: 'leader'; leader_id: string | null }
  | { kind: 'activity'; activity: Activity }
  | { kind: 'links'; links: Link[] }
  | { kind: 'alert'; alert: Alert }
  | { kind: 'camera_health'; cameras: CameraHealth[] };

export type Delta = Change & { schema_version: 1; sequence: number; timestamp_ms: number };

export const MAX_INVENTORY = 10_000;
export const MAX_ACTIVITY = 100;

export function recentActivity(items: Activity[]): Activity[] {
  return [...items]
    .sort((left, right) => right.timestamp_ms - left.timestamp_ms || left.id.localeCompare(right.id))
    .slice(0, MAX_ACTIVITY);
}

export function recentAlerts(items: Alert[]): Alert[] {
  return [...items].sort((left, right) => right.timestamp_ms - left.timestamp_ms).slice(0, MAX_ACTIVITY);
}

const statuses = ['active', 'suspected', 'offline', 'draining', 'removed'] as const;
const cameraStatuses = [...statuses, 'unavailable'] as const;
const activityKinds = ['decision', 'recovery', 'membership'] as const;

function object(value: unknown): Record<string, unknown> {
  if (!value || typeof value !== 'object' || Array.isArray(value)) throw new Error('Expected an object');
  return value as Record<string, unknown>;
}

function string(value: unknown): string {
  if (typeof value !== 'string' || !value.trim() || value.length > 4096) throw new Error('Invalid text');
  return value;
}

function number(value: unknown, max = Number.MAX_SAFE_INTEGER): number {
  if (typeof value !== 'number' || !Number.isFinite(value) || value < 0 || value > max) {
    throw new Error('Invalid numeric field');
  }
  return value;
}

function integer(value: unknown): number {
  const parsed = number(value);
  if (!Number.isSafeInteger(parsed)) throw new Error('Expected an integer');
  return parsed;
}

function timestamp(value: unknown): number {
  const parsed = integer(value);
  if (parsed > 8_640_000_000_000_000) throw new Error('Timestamp out of range');
  return parsed;
}

function nullable<T>(value: unknown, parse: (value: unknown) => T): T | null {
  return value === null || value === undefined ? null : parse(value);
}

function array<T>(value: unknown, parse: (value: unknown) => T): T[] {
  if (!Array.isArray(value) || value.length > MAX_INVENTORY) throw new Error('Invalid list');
  return value.map(parse);
}

function enumeration<T extends string>(value: unknown, allowed: readonly T[]): T {
  if (typeof value !== 'string' || !allowed.includes(value as T)) throw new Error('Unknown state');
  return value as T;
}

function version(value: unknown): 1 {
  if (value !== 1) throw new Error('Unsupported schema version');
  return 1;
}

function boolean(value: unknown): boolean {
  if (typeof value !== 'boolean') throw new Error('Expected boolean');
  return value;
}

function telemetry(value: unknown): Telemetry {
  const item = object(value);
  return {
    timestamp_ms: timestamp(item.timestamp_ms),
    cpu_pct: nullable(item.cpu_pct, (v) => number(v, 100)),
    available_memory_bytes: nullable(item.available_memory_bytes, number),
    queue_depth: nullable(item.queue_depth, integer),
    gpu_pct: nullable(item.gpu_pct, (v) => number(v, 100)),
  };
}

function node(value: unknown): NodeState {
  const item = object(value);
  const caps = object(item.capabilities);
  return {
    node_id: string(item.node_id),
    endpoint: string(item.endpoint),
    status: enumeration(item.status, statuses),
    schedulable: boolean(item.schedulable),
    last_seen_ms: timestamp(item.last_seen_ms),
    capabilities: {
      cpu_cores: nullable(caps.cpu_cores, integer),
      memory_bytes: nullable(caps.memory_bytes, number),
      providers: array(caps.providers, string),
      models: array(caps.models, string),
    },
    telemetry: nullable(item.telemetry, telemetry),
  };
}

function camera(value: unknown): CameraState {
  const item = object(value);
  return { camera_id: string(item.camera_id), node_id: string(item.node_id), status: enumeration(item.status, cameraStatuses) };
}

function activity(value: unknown): Activity {
  const item = object(value);
  return {
    id: string(item.id), kind: enumeration(item.kind, activityKinds),
    timestamp_ms: timestamp(item.timestamp_ms), title: string(item.title),
    detail: string(item.detail), node_id: nullable(item.node_id, string),
  };
}

function link(value: unknown): Link {
  const item = object(value);
  return {
    id: string(item.id), kind: enumeration(item.kind, ['stream', 'control', 'predicted'] as const),
    source: string(item.source), target: string(item.target),
    status: enumeration(item.status, ['live', 'waiting', 'down'] as const),
    fps: nullable(item.fps, number), rtt_ms: nullable(item.rtt_ms, number),
    expected_at_ms: nullable(item.expected_at_ms, timestamp),
  };
}

function alert(value: unknown): Alert {
  const item = object(value);
  return {
    id: string(item.id), status: enumeration(item.status, ['missing', 'arrived_late', 'unverifiable'] as const),
    timestamp_ms: timestamp(item.timestamp_ms), title: string(item.title), detail: string(item.detail),
    synthetic: boolean(item.synthetic),
    source_camera_id: nullable(item.source_camera_id, string),
    target_camera_id: nullable(item.target_camera_id, string),
    hidden_area: nullable(item.hidden_area, string),
    left_at_ms: nullable(item.left_at_ms, timestamp),
    review: nullable(item.review, (entry) => {
      const row = object(entry);
      return {
        verdict: enumeration(row.verdict, ['real', 'false_alarm', 'unclear'] as const),
        note: typeof row.note === 'string' ? row.note.slice(0, 200) : '', at_ms: timestamp(row.at_ms),
      };
    }),
  };
}

function cameraHealth(value: unknown): CameraHealth {
  const item = object(value);
  return {
    camera_id: string(item.camera_id), kind: string(item.kind), pace: nullable(item.pace, string),
    target_fps: nullable(item.target_fps, number), analysed: nullable(item.analysed, integer),
    frames_skipped: integer(item.frames_skipped), reconnects: integer(item.reconnects),
  };
}

function site(value: unknown): Site {
  const item = object(value);
  return {
    name: string(item.name),
    cameras: array(item.cameras, (entry) => {
      const row = object(entry);
      return { camera_id: string(row.camera_id), name: string(row.name), x: number(row.x, 100), y: number(row.y, 100) };
    }),
    routes: array(item.routes, (entry) => {
      const row = object(entry);
      return { source: string(row.source), target: string(row.target), hidden_area: nullable(row.hidden_area, string), max_ms: number(row.max_ms) };
    }),
  };
}

export function parseHistory(value: unknown): History {
  const measured = (entry: unknown) => nullable(entry, number);
  return Object.fromEntries(Object.entries(object(object(value).nodes)).map(([node, rows]) => [node, array(rows, (entry) => {
    const row = object(entry);
    return {
      at_ms: timestamp(row.at_ms), cpu_pct: measured(row.cpu_pct), forecast_pct: measured(row.forecast_pct),
      inference_ms: measured(row.inference_ms), rtt_ms: measured(row.rtt_ms),
    };
  })]));
}

function spread(value: unknown): Spread {
  const item = object(value);
  return { samples: integer(item.samples), median: number(item.median), p95: number(item.p95) };
}

export function parseReport(value: unknown): Report {
  const item = object(value);
  const totals = object(item.totals);
  const arrivals = object(item.arrivals);
  const score = object(item.score);
  return {
    site: string(item.site), duration_s: integer(item.duration_s), synthetic: nullable(item.synthetic, boolean),
    totals: {
      records: integer(totals.records), duplicates: integer(totals.duplicates), replayed: integer(totals.replayed),
      text_bytes: integer(totals.text_bytes), pictures_analysed: integer(totals.pictures_analysed),
      video_bytes: nullable(totals.video_bytes, integer),
    },
    delay_ms: nullable(item.delay_ms, spread), wake_lead_ms: nullable(item.wake_lead_ms, spread),
    arrivals: {
      pending: integer(arrivals.pending), arrived: integer(arrivals.arrived), missing: integer(arrivals.missing),
      arrived_late: integer(arrivals.arrived_late), unverifiable: integer(arrivals.unverifiable),
    },
    score: {
      real: integer(score.real), false_alarm: integer(score.false_alarm), unclear: integer(score.unclear),
      unreviewed: integer(score.unreviewed), missed: integer(score.missed),
      precision: nullable(score.precision, (entry) => number(entry, 1)), recall: nullable(score.recall, (entry) => number(entry, 1)),
    },
    nodes: array(item.nodes, (entry) => {
      const row = object(entry);
      return {
        node_id: string(row.node_id), times_offline: integer(row.times_offline), cpu_pct: nullable(row.cpu_pct, spread),
        inference_ms: nullable(row.inference_ms, spread), rtt_ms: nullable(row.rtt_ms, spread),
      };
    }),
  };
}

function head(value: unknown): HeadInfo {
  const item = object(value);
  return { node_id: string(item.node_id), mode: enumeration(item.mode, ['fixed', 'elected'] as const) };
}

export function parseSearch(value: unknown): SearchAnswer {
  const item = object(value);
  return {
    sightings: array(item.sightings, (entry) => {
      const row = object(entry);
      return {
        node_id: string(row.node_id), camera_id: string(row.camera_id), local_track_id: string(row.local_track_id),
        label: string(row.label), colour: nullable(row.colour, string),
        first_seen_ms: timestamp(row.first_seen_ms), last_seen_ms: timestamp(row.last_seen_ms),
      };
    }),
    answered: array(item.answered, string), unavailable: array(item.unavailable, string),
    ignored_words: array(item.ignored_words, string), complete: boolean(item.complete),
    answer_bytes: integer(item.answer_bytes),
  };
}

const webAddress = (value: unknown): string => {
  const address = string(value);
  if (!['http:', 'https:'].includes(new URL(address).protocol)) throw new Error('Expected a web address');
  return address;
};

export function parseClipLink(value: unknown): ClipLink {
  const item = object(value);
  return {
    node_id: string(item.node_id), expires_ms: timestamp(item.expires_ms),
    index_url: nullable(item.index_url, webAddress), picture_url: nullable(item.picture_url, webAddress),
    ghost_url: nullable(item.ghost_url, webAddress),
  };
}

export function parseClipIndex(value: unknown): ClipIndex {
  const item = object(value);
  version(item.schema_version);
  return { at_ms: array(item.at_ms, timestamp), keep_ms: integer(item.keep_ms), synthetic: boolean(item.synthetic) };
}

export function parseBoxes(value: unknown): Box[] {
  return array(value, (entry) => {
    const item = object(entry);
    const edges = array(item.edges, (edge) => number(edge, 1));
    if (edges.length !== 4 || edges[0] >= edges[2] || edges[1] >= edges[3]) throw new Error('Invalid box');
    return { track_id: string(item.track_id), label: string(item.label), colour: nullable(item.colour, string), edges: edges as Box['edges'] };
  });
}

export function parseGhost(value: unknown): GhostFrame {
  const item = object(value);
  version(item.schema_version);
  const aspect = number(item.aspect, 10);
  if (aspect < 0.1) throw new Error('Invalid picture shape');
  return {
    at_ms: timestamp(item.at_ms), aspect, outlines: parseBoxes(item.outlines), synthetic: boolean(item.synthetic),
    figures: array(item.figures, (entry) => {
      const row = object(entry);
      const points = array(row.points, (point) => nullable(point, (pair) => {
        const spot = array(pair, (edge) => number(edge, 1));
        if (spot.length !== 2) throw new Error('Invalid point');
        return spot as [number, number];
      }));
      if (points.length !== 17) throw new Error('Expected 17 body points');
      return { track_id: nullable(row.track_id, string), colour: nullable(row.colour, string), points };
    }),
  };
}

export function parseWhatIf(value: unknown): WhatIfAnswer {
  const item = object(value);
  return {
    failed_node: string(item.failed_node), verdict: string(item.verdict),
    cameras: array(item.cameras, (entry) => {
      const row = object(entry);
      return { camera_id: string(row.camera_id), moves_to: nullable(row.moves_to, string), reason: string(row.reason) };
    }),
  };
}

function unique<T>(items: T[], id: (item: T) => string): T[] {
  if (new Set(items.map(id)).size !== items.length) throw new Error('Duplicate identifiers in snapshot');
  return items;
}

export function parseSnapshot(value: unknown): Snapshot {
  const item = object(value);
  const nodes = unique(array(item.nodes, node), (entry) => entry.node_id);
  const removed = new Set(nodes.filter((entry) => entry.status === 'removed').map((entry) => entry.node_id));
  const cameras = unique(array(item.cameras, camera), (entry) => entry.camera_id);
  const leader = nullable(item.leader_id, string);
  return {
    schema_version: version(item.schema_version),
    sequence: integer(item.sequence),
    timestamp_ms: timestamp(item.timestamp_ms),
    leader_id: leader !== null && removed.has(leader) ? null : leader,
    nodes: nodes.filter((entry) => entry.status !== 'removed'),
    cameras: cameras.filter((entry) => entry.status !== 'removed' && !removed.has(entry.node_id)),
    activity: recentActivity(unique(array(item.activity, activity), (entry) => entry.id)),
    // Added for the live map. Older Heads do not send these fields.
    head: nullable(item.head, head),
    links: unique(array(item.links ?? [], link), (entry) => entry.id),
    alerts: recentAlerts(unique(array(item.alerts ?? [], alert), (entry) => entry.id)),
    camera_health: unique(array(item.camera_health ?? [], cameraHealth), (entry) => entry.camera_id),
    site: nullable(item.site, site),
  };
}

export function parseDelta(value: unknown): Delta {
  const item = object(value);
  const envelope = {
    schema_version: version(item.schema_version), sequence: integer(item.sequence),
    timestamp_ms: timestamp(item.timestamp_ms),
  };
  switch (item.kind) {
    case 'node_upsert': return { ...envelope, kind: item.kind, node: node(item.node) };
    case 'node_remove': return { ...envelope, kind: item.kind, node_id: string(item.node_id) };
    case 'camera_upsert': return { ...envelope, kind: item.kind, camera: camera(item.camera) };
    case 'camera_remove': return { ...envelope, kind: item.kind, camera_id: string(item.camera_id) };
    case 'telemetry': return { ...envelope, kind: item.kind, node_id: string(item.node_id), telemetry: telemetry(item.telemetry) };
    case 'leader': return { ...envelope, kind: item.kind, leader_id: nullable(item.leader_id, string) };
    case 'activity': return { ...envelope, kind: item.kind, activity: activity(item.activity) };
    case 'links': return { ...envelope, kind: item.kind, links: unique(array(item.links, link), (entry) => entry.id) };
    case 'camera_health': return { ...envelope, kind: item.kind, cameras: unique(array(item.cameras, cameraHealth), (entry) => entry.camera_id) };
    case 'alert': return { ...envelope, kind: item.kind, alert: alert(item.alert) };
    default: throw new Error('Unsupported event kind');
  }
}
