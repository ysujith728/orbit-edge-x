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

export interface Snapshot {
  schema_version: 1;
  sequence: number;
  timestamp_ms: number;
  leader_id: string | null;
  nodes: NodeState[];
  cameras: CameraState[];
  activity: Activity[];
}

type Change =
  | { kind: 'node_upsert'; node: NodeState }
  | { kind: 'node_remove'; node_id: string }
  | { kind: 'camera_upsert'; camera: CameraState }
  | { kind: 'camera_remove'; camera_id: string }
  | { kind: 'telemetry'; node_id: string; telemetry: Telemetry }
  | { kind: 'leader'; leader_id: string | null }
  | { kind: 'activity'; activity: Activity };

export type Delta = Change & { schema_version: 1; sequence: number; timestamp_ms: number };

export const MAX_INVENTORY = 10_000;
export const MAX_ACTIVITY = 100;

export function recentActivity(items: Activity[]): Activity[] {
  return [...items]
    .sort((left, right) => right.timestamp_ms - left.timestamp_ms || left.id.localeCompare(right.id))
    .slice(0, MAX_ACTIVITY);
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
    default: throw new Error('Unsupported event kind');
  }
}
