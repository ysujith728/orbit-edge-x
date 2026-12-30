import type { Snapshot } from './contracts';
import { currentLeader, displayStatus, telemetryStale } from './state';
import { cameraStatus } from './ui';

/** A configured camera remains part of the denominator even before its worker joins. */
export function coverage(snapshot: Snapshot, now: number) {
  const configured = snapshot.site?.cameras ?? [];
  const inventory = new Map(snapshot.cameras.map(camera => [camera.camera_id, camera]));
  const names = new Map(configured.map(camera => [camera.camera_id, camera.name]));
  const routes = snapshot.site?.routes ?? [];
  const ids = new Set([...names.keys(), ...inventory.keys(), ...routes.flatMap(r => [r.source, r.target])]);
  const nodes = new Map(snapshot.nodes.map(node => [node.node_id, node]));
  const links = new Map(snapshot.links.map(link => [link.id, link]));
  const rows = [...ids].map(id => {
    const camera = inventory.get(id);
    const node = camera && nodes.get(camera.node_id);
    const stream = links.get('stream:' + id);
    const control = node && links.get('control:' + node.node_id);
    const active = node && displayStatus(node, now) === 'active';
    const status = camera ? cameraStatus(camera, snapshot, now) : 'unregistered';
    const verified = status === 'active' && stream?.kind === 'stream' && stream.status === 'live'
      && stream.source === id && stream.target === camera?.node_id;
    const reason = !camera ? 'Start the assigned worker'
      : !active ? 'Check worker heartbeat'
      : status === 'connecting' ? 'Check camera Wi-Fi'
      : status !== 'active' ? 'Check camera feed'
      : !verified ? 'Verify stream ownership'
      : null;
    return {
      id, name: names.get(id) ?? id, node, reason, verified,
      fps: verified ? stream?.fps ?? null : null,
      cpu: active && !telemetryStale(node, now) ? node.telemetry?.cpu_pct ?? null : null,
      rtt: active && control?.status === 'live' && control.source === node.node_id ? control.rtt_ms : null,
      areas: routes.filter(r => r.source === id || r.target === id).map(r => r.hidden_area ?? r.source + ' → ' + r.target),
    };
  });
  const live = new Set(rows.filter(row => row.verified).map(row => row.id));
  const ready = routes.filter(r => live.has(r.source) && live.has(r.target)).length;
  const head = snapshot.head?.mode === 'fixed' ? snapshot.head.node_id : currentLeader(snapshot, now)?.node_id;
  return { rows, live: live.size, ready, total: routes.length, head,
    active: snapshot.nodes.filter(node => displayStatus(node, now) === 'active').length };
}
export type Coverage = ReturnType<typeof coverage>;
