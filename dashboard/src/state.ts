import { type Delta, type NodeState, type Snapshot } from './contracts';

export const STALE_AFTER_MS = 6_000;
const MAX_ACTIVITY = 100;

export class SequenceGap extends Error {}

function upsert<T>(items: T[], incoming: T, key: (item: T) => string): T[] {
  const id = key(incoming);
  const index = items.findIndex((item) => key(item) === id);
  if (index < 0) return [...items, incoming];
  return items.map((item, i) => i === index ? incoming : item);
}

export function applyDelta(snapshot: Snapshot, event: Delta): Snapshot {
  if (event.sequence <= snapshot.sequence) return snapshot;
  if (event.sequence !== snapshot.sequence + 1) throw new SequenceGap('Snapshot required after event gap');
  const next: Snapshot = {
    ...snapshot, sequence: event.sequence, timestamp_ms: Math.max(snapshot.timestamp_ms, event.timestamp_ms),
  };
  switch (event.kind) {
    case 'node_upsert': {
      const current = snapshot.nodes.find((node) => node.node_id === event.node.node_id);
      if (current && current.last_seen_ms > event.node.last_seen_ms) return next;
      const freshest = current?.telemetry && (
        !event.node.telemetry || current.telemetry.timestamp_ms > event.node.telemetry.timestamp_ms
      ) ? current.telemetry : event.node.telemetry;
      next.nodes = upsert(snapshot.nodes, { ...event.node, telemetry: freshest }, (node) => node.node_id);
      break;
    }
    case 'node_remove':
      next.nodes = snapshot.nodes.filter((node) => node.node_id !== event.node_id);
      next.cameras = snapshot.cameras.filter((camera) => camera.node_id !== event.node_id);
      if (next.leader_id === event.node_id) next.leader_id = null;
      break;
    case 'camera_upsert':
      next.cameras = upsert(snapshot.cameras, event.camera, (camera) => camera.camera_id);
      break;
    case 'camera_remove':
      next.cameras = snapshot.cameras.filter((camera) => camera.camera_id !== event.camera_id);
      break;
    case 'telemetry':
      next.nodes = snapshot.nodes.map((node) => {
        if (node.node_id !== event.node_id || (node.telemetry && node.telemetry.timestamp_ms >= event.telemetry.timestamp_ms)) return node;
        return { ...node, telemetry: event.telemetry };
      });
      break;
    case 'leader':
      next.leader_id = event.leader_id;
      break;
    case 'activity':
      if (!snapshot.activity.some((entry) => entry.id === event.activity.id)) {
        next.activity = [event.activity, ...snapshot.activity].slice(0, MAX_ACTIVITY);
      }
      break;
  }
  return next;
}

export function displayStatus(node: NodeState, now: number): string {
  if (node.status === 'active' && now - node.last_seen_ms >= STALE_AFTER_MS) return 'stale';
  return node.status;
}

export function telemetryStale(node: NodeState, now: number): boolean {
  return node.telemetry !== null && now - node.telemetry.timestamp_ms >= STALE_AFTER_MS;
}

export function currentLeader(snapshot: Snapshot, now: number): NodeState | undefined {
  const node = snapshot.nodes.find((entry) => entry.node_id === snapshot.leader_id);
  return node && displayStatus(node, now) === 'active' ? node : undefined;
}
