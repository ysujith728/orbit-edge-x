import { Camera, CameraOff } from 'lucide-react';
import { type Alert, type Snapshot } from './contracts';
import { cameraStatus } from './ui';

export interface Place { camera_id: string; name: string; x: number; y: number }
export type RouteState = 'quiet' | 'expected' | 'late' | 'missing' | 'unverifiable';
export interface RouteView {
  id: string; from: Place; to: Place; area: string; state: RouteState; label: string; progress: number | null;
}

/** Cameras without a position are spread along the middle, so any setup is usable. */
export function places(snapshot: Snapshot): Place[] {
  const known = new Map(snapshot.site?.cameras.map((camera) => [camera.camera_id, camera]));
  const unknown = snapshot.cameras.filter((camera) => !known.has(camera.camera_id));
  return snapshot.cameras.map((camera) => known.get(camera.camera_id) ?? {
    camera_id: camera.camera_id, name: camera.camera_id, y: 50,
    x: ((unknown.indexOf(camera) + 0.5) / unknown.length) * 100,
  });
}

const openAlert = (alert: Alert) => !alert.review && (alert.status === 'missing' || alert.status === 'unverifiable');

export function routes(snapshot: Snapshot, now: number): RouteView[] {
  const spots = new Map(places(snapshot).map((place) => [place.camera_id, place]));
  return (snapshot.site?.routes ?? []).flatMap((route): RouteView[] => {
    const from = spots.get(route.source);
    const to = spots.get(route.target);
    if (!from || !to) return [];
    const between = (item: { source: string | null; target: string | null }) => item.source === route.source && item.target === route.target;
    const waiting = snapshot.links
      .filter((link) => link.kind === 'predicted' && between(link) && link.expected_at_ms !== null)
      .sort((a, b) => a.expected_at_ms! - b.expected_at_ms!)[0];
    const alerts = snapshot.alerts.filter((entry) => openAlert(entry) && between({ source: entry.source_camera_id, target: entry.target_camera_id }));
    const alert = alerts.find(entry => entry.status === 'missing') ?? alerts[0];
    const base = { id: `${route.source}>${route.target}`, from, to, area: route.hidden_area ?? 'No camera here' };
    if (alert?.status === 'missing') return [{ ...base, state: 'missing' as const, label: 'Not arrived. Check here', progress: null }];
    if (waiting && [route.source, route.target].some(id => {
      const camera = snapshot.cameras.find(c => c.camera_id === id);
      return !camera || cameraStatus(camera, snapshot, now) !== 'active';
    })) return [{ ...base, state: 'unverifiable', label: 'Check camera coverage', progress: null }];
    if (waiting) {
      const left = waiting.expected_at_ms! - now;
      return [{
        ...base, state: left > 0 ? 'expected' as const : 'late' as const,
        label: left > 0 ? `Person due in ${Math.ceil(left / 1000)} s` : 'Person overdue',
        progress: Math.max(0.05, Math.min(0.95, 1 - left / route.max_ms)),
      }];
    }
    if (alert) return [{ ...base, state: 'unverifiable' as const, label: 'Could not be checked', progress: null }];
    return [{ ...base, state: 'quiet' as const, label: 'Quiet', progress: null }];
  });
}

const paces: Record<string, string> = {
  idle: 'Quiet, saving power', active: 'Watching someone', waking: 'Awake for an arrival',
  on_guard: 'On guard', steady: 'Watching',
};

export function cameraText(snapshot: Snapshot, cameraId: string, status: string): string {
  if (status !== 'active') return status === 'connecting' ? 'Reconnecting' : 'Not working';
  const health = snapshot.camera_health.find((entry) => entry.camera_id === cameraId);
  return paces[health?.pace ?? ''] ?? 'Working';
}

export function SiteMap({ snapshot, now }: { snapshot: Snapshot; now: number }) {
  const paths = routes(snapshot, now);
  return <section className="panel site" aria-label="Site map">
    <header className="panel-head"><div><h2>{snapshot.site?.name ?? 'Site map'}</h2>
      <p>Striped paths are places no camera can see.</p></div><span className="map-key">Site map</span></header>
    <div className="site-body"><div className="site-map">
      <svg viewBox="0 0 100 100" preserveAspectRatio="none" aria-hidden="true">
        {paths.map(({ id, from, to, state }) => <g key={id} className={`route route-${state}`}>
          <line className="route-bed" x1={from.x} y1={from.y} x2={to.x} y2={to.y} />
          <line className="route-line" x1={from.x} y1={from.y} x2={to.x} y2={to.y} />
        </g>)}
      </svg>
      {paths.map(({ id, from, to, progress }) => progress !== null && <span key={id} className="walker" aria-hidden="true"
        style={{ left: `${from.x + (to.x - from.x) * progress}%`, top: `${from.y + (to.y - from.y) * progress}%` }} />)}
      {paths.map(({ id, from, to, area, state, label }) => <div key={id} className={`area area-${state}`}
        style={{ left: `${(from.x + to.x) / 2}%`, top: `${(from.y + to.y) / 2}%` }}><strong>{area}</strong><span>{label}</span></div>)}
      {places(snapshot).map((place) => {
        const camera = snapshot.cameras.find((entry) => entry.camera_id === place.camera_id)!;
        const status = cameraStatus(camera, snapshot, now);
        const health = snapshot.camera_health.find((entry) => entry.camera_id === place.camera_id);
        const look = status !== 'active' ? 'off' : health?.pace ?? 'steady';
        return <article key={place.camera_id} className={`spot spot-${look}`} style={{ left: `${place.x}%`, top: `${place.y}%` }}>
          <span className="spot-icon">{status === 'active' ? <Camera size={18} /> : <CameraOff size={18} />}</span>
          <div><strong>{place.name}</strong><span>{cameraText(snapshot, place.camera_id, status)}</span></div>
        </article>;
      })}
      {!snapshot.cameras.length && <div className="empty">No cameras have joined yet.</div>}
    </div></div>
  </section>;
}
