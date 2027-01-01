import { type CameraState, type Snapshot } from './contracts';
import { displayStatus } from './state';

/** Two cameras and the unseen stretch between them. */
export function Brand() {
  return <svg className="mark" viewBox="0 0 40 24" width="40" height="24" aria-hidden="true">
    <path d="M7 17C13 3 27 3 33 17" /><circle cx="7" cy="17" r="5" /><circle cx="33" cy="17" r="5" />
  </svg>;
}

export function percent(value: number | null): string {
  return value === null ? 'Unavailable' : `${Math.round(value)}%`;
}

export function Status({ value }: { value: string }) {
  const color = value === 'active' || value === 'connected' ? 'good'
    : value === 'suspected' || value === 'stale' || value === 'draining' || value === 'resyncing' || value === 'connecting' ? 'warn' : 'bad';
  return <span className={`status status-${color}`}><i />{value.replaceAll('-', ' ')}</span>;
}

export function Meter({ label, value, stale }: { label: string; value: number | null; stale?: boolean }) {
  return <div className="meter">
    <div className="meter-label"><span>{label}</span><strong>{percent(value)}{stale && value !== null && <small> (stale)</small>}</strong></div>
    <div className="meter-track" aria-hidden="true">
      {value !== null && <div className={value >= 80 ? 'meter-fill hot' : 'meter-fill'} style={{ width: `${value}%` }} />}
    </div>
  </div>;
}

export function cameraStatus(camera: CameraState, snapshot: Snapshot, now: number): string {
  if (camera.status === 'unavailable' || camera.status === 'offline' || camera.status === 'removed') return camera.status;
  const owner = snapshot.nodes.find((node) => node.node_id === camera.node_id);
  if (!owner) return 'unavailable';
  const status = displayStatus(owner, now);
  if (status !== 'active') return status;
  const stream = snapshot.links.find((link) => link.id === `stream:${camera.camera_id}`);
  if (stream?.status === 'down') return 'offline';
  if (stream?.status === 'waiting') return 'connecting';
  if (snapshot.site && (!stream || stream.kind !== 'stream' || stream.source !== camera.camera_id || stream.target !== camera.node_id)) return 'unavailable';
  return camera.status;
}
