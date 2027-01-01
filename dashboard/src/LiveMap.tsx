import { Camera, Server, ShieldCheck, TriangleAlert } from 'lucide-react';
import { type CameraState, type Link, type Snapshot } from './contracts';
import { currentLeader, displayStatus, telemetryStale } from './state';
import { cameraStatus, Meter, Status } from './ui';

const ROW_PX = 164;
const middle = (index: number, count: number) => ((index + 0.5) / count) * 100;

/** Cameras follow the order of their laptops, so stream lines do not cross. */
export function orderedCameras(snapshot: Snapshot): CameraState[] {
  const rank = new Map(snapshot.nodes.map((node, index) => [node.node_id, index]));
  return [...snapshot.cameras].sort((a, b) =>
    (rank.get(a.node_id) ?? 0) - (rank.get(b.node_id) ?? 0) || a.camera_id.localeCompare(b.camera_id));
}

export function linkText(link: Link | undefined): string {
  if (!link) return 'Link data unavailable';
  if (link.status === 'down') return 'Disconnected';
  if (link.kind === 'stream') {
    if (link.status === 'waiting') return 'Reconnecting';
    return link.fps === null ? 'Live, FPS unavailable' : `Live, ${link.fps} FPS`;
  }
  if (link.status === 'waiting') return 'Heartbeat missed';
  return link.rtt_ms === null ? 'Head delay unavailable' : `Head delay ${link.rtt_ms} ms`;
}

export function arrivalText(expectedAt: number, now: number): string {
  const seconds = Math.ceil((expectedAt - now) / 1000);
  return seconds > 0 ? `expected in ${seconds} s` : 'due now';
}

export function LiveMap({ snapshot, now, selected, onSelect }: {
  snapshot: Snapshot; now: number; selected: string | null; onSelect: (id: string) => void;
}) {
  const cameras = orderedCameras(snapshot);
  const nodes = snapshot.nodes;
  const links = new Map(snapshot.links.map((link) => [link.id, link]));
  const leader = currentLeader(snapshot, now);
  const fixed = snapshot.head?.mode === 'fixed' ? snapshot.head : null;
  const headUp = Boolean(fixed || leader);
  const cameraY = new Map(cameras.map((camera, i) => [camera.camera_id, middle(i, cameras.length)]));
  const nodeY = new Map(nodes.map((node, i) => [node.node_id, middle(i, nodes.length)]));
  const predicted = snapshot.links.filter((link) =>
    link.kind === 'predicted' && cameraY.has(link.source) && cameraY.has(link.target));

  return <section className="panel topology">
    <header className="panel-head"><div><h2>Connections</h2><p className="line-note">Thick lines carry video. Thin lines carry only text.</p></div>
      <ul className="map-legend" aria-label="Line meanings">
        <li className="line-live">Connected</li><li className="line-waiting">Waiting</li>
        <li className="line-down">Lost</li><li className="line-predicted">Expected arrival</li>
      </ul>
    </header>
    <div className="topology-body">
      {nodes.length > 0 && <div className="map-captions" aria-hidden="true"><span>Phones film</span><span>Laptops analyse the video</span><span>The Head gets text</span></div>}
      {nodes.length ? <div className="live-map" style={{ minHeight: Math.max(cameras.length, nodes.length) * ROW_PX }}>
        <svg className="map-lines" viewBox="0 0 100 100" preserveAspectRatio="none" aria-hidden="true">
          {cameras.map((camera) => <path key={camera.camera_id}
            className={`carries-video line-${links.get(`stream:${camera.camera_id}`)?.status ?? 'unknown'}`}
            d={`M27 ${cameraY.get(camera.camera_id)} L38 ${nodeY.get(camera.node_id) ?? 50}`} />)}
          {nodes.map((node) => <path key={node.node_id}
            className={`carries-text line-${links.get(`control:${node.node_id}`)?.status ?? 'unknown'}`}
            d={`M66 ${nodeY.get(node.node_id)} L77 50`} />)}
          {predicted.map((link) => <path key={link.id} className="line-predicted"
            d={`M27 ${cameraY.get(link.source)} C35 ${cameraY.get(link.source)} 35 ${cameraY.get(link.target)} 27 ${cameraY.get(link.target)}`} />)}
        </svg>
        <div className="map-column map-cameras">
          {cameras.map((camera) => {
            const arriving = predicted.find((link) => link.target === camera.camera_id);
            return <article className="camera-card map-item" key={camera.camera_id} style={{ top: `${cameraY.get(camera.camera_id)}%` }}>
              <span className="camera-icon"><Camera size={18} /></span>
              <div><strong>{snapshot.site?.cameras.find((place) => place.camera_id === camera.camera_id)?.name ?? camera.camera_id}</strong><small>{camera.camera_id} to {camera.node_id}</small>
                <small>{linkText(links.get(`stream:${camera.camera_id}`))}</small>
                {arriving?.expected_at_ms != null && <small className="arriving">Person {arrivalText(arriving.expected_at_ms, now)}</small>}
              </div>
              <Status value={cameraStatus(camera, snapshot, now)} />
            </article>;
          })}
        </div>
        <div className="map-column map-nodes">
          {nodes.map((node) => <button key={node.node_id} style={{ top: `${nodeY.get(node.node_id)}%` }}
            className={`node-card map-item ${selected === node.node_id ? 'selected' : ''}`}
            onClick={() => onSelect(node.node_id)} aria-pressed={selected === node.node_id}>
            <span className="node-card-top"><span className="server-icon"><Server size={16} /></span><Status value={displayStatus(node, now)} /></span>
            <strong className="node-name">{node.node_id}</strong>
            <small>{linkText(links.get(`control:${node.node_id}`))}</small>
            <Meter label="CPU" value={node.telemetry?.cpu_pct ?? null} stale={telemetryStale(node, now)} />
          </button>)}
        </div>
        <div className="map-column map-head">
          <div className={`head-node map-item ${headUp ? '' : 'head-lost'}`} style={{ top: '50%' }}>
            <span className="head-icon">{headUp ? <ShieldCheck size={20} /> : <TriangleAlert size={20} />}</span>
            <div><span className="head-label">Head</span><strong>{fixed?.node_id ?? leader?.node_id ?? 'No active leader'}</strong>
              <small>{fixed ? 'Fixed Head, no election yet' : leader ? 'Elected Head' : 'Coordination unavailable'}</small></div>
          </div>
        </div>
      </div> : <div className="empty">No registered laptops.</div>}
    </div>
  </section>;
}
