import { Camera, CameraOff, PersonStanding } from 'lucide-react';
import { type Alert, type Snapshot } from './contracts';
import { cameraStatus } from './ui';

export interface Place { camera_id: string; name: string; x: number; y: number }
export type RouteState = 'quiet' | 'expected' | 'late' | 'missing' | 'unverifiable';
export interface RouteView {
  id: string; from: Place; to: Place; area: string; state: RouteState; label: string; progress: number | null;
  next?: string;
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
    const blind = [route.source, route.target].some(id => {
      const camera = snapshot.cameras.find(c => c.camera_id === id);
      return !camera || cameraStatus(camera, snapshot, now) !== 'active';
    });
    const missing = alert?.status === 'missing';
    if (waiting && !blind) {
      const left = waiting.expected_at_ms! - now;
      const prediction = left > 0 ? `Person due in ${Math.ceil(left / 1000)} s` : 'Person overdue';
      const progress = Math.max(0.05, Math.min(0.95, 1 - left / Math.max(1, route.max_ms)));
      if (missing) return [{ ...base, state: 'missing', label: 'Check this area', next: prediction, progress }];
      return [{
        ...base, state: left > 0 ? 'expected' as const : 'late' as const,
        label: prediction, progress,
      }];
    }
    if (missing) return [{ ...base, state: 'missing', label: 'Check this area', progress: null }];
    if (blind) return [{ ...base, state: 'unverifiable', label: 'Check camera coverage', progress: null }];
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

type Point = { x: number; y: number };
const mix = (a: Point, b: Point, t: number): Point => ({ x: a.x + (b.x - a.x) * t, y: a.y + (b.y - a.y) * t });

/** A path bends gently to its own side, so the two directions of one walk never share a line.
    `along(t)` is the spot reached at t, and `upTo(t)` draws the part already walked. */
export function curve(from: Point, to: Point) {
  const bend = { x: (from.x + to.x) / 2 - (to.y - from.y) * 0.2, y: (from.y + to.y) / 2 + (to.x - from.x) * 0.2 };
  const along = (t: number) => mix(mix(from, bend, t), mix(bend, to, t), t);
  const upTo = (t: number) => {
    const [turn, end] = [mix(from, bend, t), along(t)];
    return `M${from.x} ${from.y}Q${turn.x.toFixed(2)} ${turn.y.toFixed(2)} ${end.x.toFixed(2)} ${end.y.toFixed(2)}`;
  };
  return { along, upTo };
}

/** Put a name plate above its camera when the paths lead down and nothing else is overhead. */
export function plateAbove(place: Place, all: Place[], paths: Pick<RouteView, 'from' | 'to'>[]): boolean {
  const drop = paths.reduce((sum, { from, to }) =>
    sum + (from.camera_id === place.camera_id ? to.y - place.y : to.camera_id === place.camera_id ? from.y - place.y : 0), 0);
  return drop > 0 && !all.some((other) => other.y < place.y && Math.abs(other.x - place.x) < 36);
}

export function SiteMap({ snapshot, now }: { snapshot: Snapshot; now: number }) {
  const paths = routes(snapshot, now);
  const cameras = places(snapshot);
  const compact = cameras.length > 2 || paths.length > 1;
  const crowded = cameras.length > 5 || cameras.some((p, i) => cameras.slice(0, i).some(q =>
    Math.abs(p.x - q.x) < 36 && Math.abs(p.y - q.y) < 40));
  const listed = compact || crowded;
  const at = ({ x, y }: Point) => ({ left: `${x}%`, top: `${y}%` });
  const working = (place: Place) => cameraStatus(snapshot.cameras.find((entry) => entry.camera_id === place.camera_id)!, snapshot, now) === 'active';
  const letter = (index: number) => index < 26 ? String.fromCharCode(65 + index) : String(index + 1);
  const legend = paths.map(({ id, from, to, area, state, label, next }, index) =>
    <div key={id} className={`area area-${state}${(to.x - from.x) * (to.y - from.y) < 0 ? ' beside-rise' : ''}`}
      style={listed ? undefined : at(curve(from, to).along(0.5))}>
      {listed && <i className={`pin pin-${state}`} aria-hidden="true">{letter(index)}</i>}
      <strong>{area}</strong>
      {listed && <small>{from.name} to {to.name}</small>}
      <span>{label}</span>
      {next && <small className="next-arrival">Next: {next}</small>}
    </div>);
  return <section className={`panel site${compact ? ' compact-map' : ''}${crowded ? ' grid-map' : ''}`} aria-label="Site map">
    <header className="panel-head"><h2>{snapshot.site?.name ?? 'Site map'}</h2></header>
    <div className="site-body"><div className="site-map">
      {cameras.map((place) => <span key={place.camera_id} className={`sight${working(place) ? '' : ' sight-out'}`} style={at(place)} aria-hidden="true" />)}
      <svg viewBox="0 0 100 100" preserveAspectRatio="none" aria-hidden="true">
        {paths.map(({ id, from, to, state, progress }) => {
          const line = curve(from, to);
          const walked = progress === null ? null : line.upTo(progress);
          return <g key={id} className={`route route-${state}`}>
            <path className="route-kerb" d={line.upTo(1)} /><path className="route-bed" d={line.upTo(1)} /><path className="route-line" d={line.upTo(1)} />
            {walked && <path className="route-walked" d={walked} style={{ d: `path("${walked}")` } as React.CSSProperties} />}
          </g>;
        })}
      </svg>
      {paths.map(({ id, from, to, progress }) => progress !== null && <span key={id} className="walker" aria-hidden="true"
        style={at(curve(from, to).along(progress))}><PersonStanding size={20} /></span>)}
      {paths.map((path, index) => (listed || path.state === 'missing') && <i key={path.id} className={`pin map-pin pin-${path.state}`} aria-hidden="true"
        style={at(curve(path.from, path.to).along(0.5))}>{listed ? letter(index) : '?'}</i>)}
      {!listed && legend}
      {cameras.map((place) => {
        const camera = snapshot.cameras.find((entry) => entry.camera_id === place.camera_id)!;
        const status = cameraStatus(camera, snapshot, now);
        const health = snapshot.camera_health.find((entry) => entry.camera_id === place.camera_id);
        const look = status !== 'active' ? 'off' : health?.pace ?? 'steady';
        return <article key={place.camera_id} className={`spot spot-${look}${plateAbove(place, cameras, paths) ? ' plate-above' : ''}`} style={at(place)}>
          <span className="spot-icon">{status === 'active' ? <Camera size={19} /> : <CameraOff size={19} />}</span>
          <div><strong>{place.name}</strong><span>{cameraText(snapshot, place.camera_id, status)}</span></div>
        </article>;
      })}
      {!snapshot.cameras.length && <div className="empty">No cameras have joined yet.</div>}
    </div></div>
    {listed && legend.length > 0 && <div className="route-list">{legend}</div>}
    <ul className="route-key" aria-label="Map key"><li className="key-sight">Camera watching (not to scale)</li><li className="key-blind">Blind area</li><li className="key-walk">Predicted arrival</li>
      <li className="key-check">Check now</li><li className="key-unsure">Cannot verify</li></ul>
  </section>;
}
