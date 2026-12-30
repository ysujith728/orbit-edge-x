import { MAX_INVENTORY, recentActivity, recentAlerts, type Delta, type NodeState, type Snapshot } from './contracts';

export const STALE_AFTER_MS = 6_000;
const MAX_FUTURE_SKEW_MS = 2_000;

export class SequenceGap extends Error {}

function upsert<T>(items: T[], incoming: T, key: (item: T) => string): T[] {
  const id = key(incoming);
  const index = items.findIndex((item) => key(item) === id);
  if (index < 0) {
    if (items.length >= MAX_INVENTORY) throw new Error('Inventory limit exceeded');
    return [...items, incoming];
  }
  return items.map((item, i) => i === index ? incoming : item);
}

function removeNode(snapshot: Snapshot, nodeId: string): Snapshot {
  return {
    ...snapshot,
    nodes: snapshot.nodes.filter((node) => node.node_id !== nodeId),
    cameras: snapshot.cameras.filter((camera) => camera.node_id !== nodeId),
    leader_id: snapshot.leader_id === nodeId ? null : snapshot.leader_id,
  };
}

export function applyDelta(snapshot: Snapshot, event: Delta): Snapshot {
  if (event.sequence <= snapshot.sequence) return snapshot;
  if (event.sequence !== snapshot.sequence + 1) throw new SequenceGap('Snapshot required after event gap');
  const next: Snapshot = {
    ...snapshot, sequence: event.sequence, timestamp_ms: Math.max(snapshot.timestamp_ms, event.timestamp_ms),
  };
  switch (event.kind) {
    case 'node_upsert': {
      if (event.node.status === 'removed') return removeNode(next, event.node.node_id);
      const current = snapshot.nodes.find((node) => node.node_id === event.node.node_id);
      if (current && current.last_seen_ms > event.node.last_seen_ms) return next;
      const freshest = current?.telemetry && (
        !event.node.telemetry || current.telemetry.timestamp_ms >= event.node.telemetry.timestamp_ms
      ) ? current.telemetry : event.node.telemetry;
      next.nodes = upsert(snapshot.nodes, { ...event.node, telemetry: freshest }, (node) => node.node_id);
      break;
    }
    case 'node_remove':
      return removeNode(next, event.node_id);
    case 'camera_upsert':
      next.cameras = event.camera.status === 'removed'
        ? snapshot.cameras.filter((camera) => camera.camera_id !== event.camera.camera_id)
        : upsert(snapshot.cameras, event.camera, (camera) => camera.camera_id);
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
    case 'links':
      next.links = event.links;
      break;
    case 'camera_health':
      next.camera_health = event.cameras;
      break;
    case 'alert':
      // The same alert ID changes state, for example from missing to late arrival.
      next.alerts = recentAlerts([...snapshot.alerts.filter((entry) => entry.id !== event.alert.id), event.alert]);
      break;
    case 'leader':
      next.leader_id = event.leader_id;
      break;
    case 'activity':
      if (!snapshot.activity.some((entry) => entry.id === event.activity.id)) {
        next.activity = recentActivity([...snapshot.activity, event.activity]);
      }
      break;
  }
  return next;
}

function isStale(timestamp: number, now: number): boolean {
  return now - timestamp >= STALE_AFTER_MS || timestamp - now > MAX_FUTURE_SKEW_MS;
}

export function displayStatus(node: NodeState, now: number): string {
  if (node.status === 'active' && isStale(node.last_seen_ms, now)) return 'stale';
  return node.status;
}

export function telemetryStale(node: NodeState, now: number): boolean {
  return node.telemetry !== null && isStale(node.telemetry.timestamp_ms, now);
}

export function currentLeader(snapshot: Snapshot, now: number): NodeState | undefined {
  const node = snapshot.nodes.find((entry) => entry.node_id === snapshot.leader_id);
  return node && displayStatus(node, now) === 'active' ? node : undefined;
}
