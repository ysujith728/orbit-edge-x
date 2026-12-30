import { useEffect, useMemo, useState } from 'react';
import {
  Activity as ActivityIcon, ArrowRightLeft, BellRing, Camera, CircleDot, Cpu, GitBranch,
  HardDrive, LayoutGrid, Network, RefreshCw, Server, ShieldCheck, TimerReset,
  TriangleAlert, Wifi, WifiOff,
} from 'lucide-react';
import { type Activity, type Connection, type NodeState, type Snapshot } from './contracts';
import { fixtureSource, type FixtureScenario } from './fixture';
import { monitor, type MonitorState } from './monitor';
import { liveSource, type DashboardSource } from './source';
import { LiveMap } from './LiveMap';
import { Alerts, AskPanel, WhatIf } from './Operator';
import { displayStatus, telemetryStale } from './state';
import { Meter, Status } from './ui';
import './styles.css';

const EMPTY: MonitorState = { connection: 'connecting', snapshot: null, message: null };
const scenarioOptions: { value: FixtureScenario; label: string }[] = [
  { value: 'normal', label: 'Normal cluster' },
  { value: 'no-leader', label: 'No active leader' },
  { value: 'stale', label: 'Stale node' },
  { value: 'gap', label: 'Sequence gap' },
  { value: 'disconnect', label: 'Connection loss' },
];

function useMonitor(source: DashboardSource): MonitorState {
  const [view, setView] = useState<{ source: DashboardSource; state: MonitorState }>({ source, state: EMPTY });
  useEffect(() => monitor(source, (state) => setView({ source, state })), [source]);
  return view.source === source ? view.state : EMPTY;
}

function useNow(): number {
  const [now, setNow] = useState(Date.now());
  useEffect(() => {
    const id = setInterval(() => setNow(Date.now()), 1_000);
    return () => clearInterval(id);
  }, []);
  return now;
}

function timeLabel(ms: number): string {
  const date = new Date(ms);
  const today = new Date().toISOString().slice(0, 10);
  const day = date.toISOString().slice(0, 10);
  const prefix = day === today ? '' : day + ' ';
  return prefix + new Intl.DateTimeFormat('en-GB', {
    hour: '2-digit', minute: '2-digit', second: '2-digit', timeZone: 'UTC',
  }).format(ms) + ' UTC';
}

function bytes(value: number | null): string {
  return value === null ? 'Unavailable' : `${(value / 1_000_000_000).toFixed(1)} GB`;
}

function ConnectionBadge({ value }: { value: Connection }) {
  return <Status value={value} />;
}

function Metric({ label, value, subtitle, icon }: {
  label: string; value: string | number; subtitle: string; icon: React.ReactNode;
}) {
  return <section className="metric">
    <div className="metric-title">{label}<span className="metric-icon">{icon}</span></div>
    <div className="metric-value">{value}</div>
    <div className="metric-caption">{subtitle}</div>
  </section>;
}

function NodeDetail({ node, now, source }: { node: NodeState | undefined; now: number; source: DashboardSource }) {
  if (!node) return <section className="panel details"><header className="panel-head"><h2>Node details</h2></header><div className="empty">Select a registered worker.</div></section>;
  const stale = telemetryStale(node, now);
  const status = displayStatus(node, now);
  const canSchedule = status === 'active' && node.schedulable;
  return <section className="panel details">
    <header className="panel-head"><div><h2><Server size={18} /> Node details</h2><p>Selected worker</p></div><Status value={status} /></header>
    <div className="detail-body">
      <h3>{node.node_id}</h3><p className="endpoint">{node.endpoint}</p>
      <div className="detail-tags">{node.capabilities.providers.map((provider) => <span key={provider} className="tag">{provider.toUpperCase()}</span>)}<span className={`tag ${canSchedule ? 'tag-active' : 'tag-inactive'}`}>{canSchedule ? 'Schedulable' : 'Not schedulable'}</span></div>
      <div className="detail-rule" />
      <Meter label="CPU utilization" value={node.telemetry?.cpu_pct ?? null} stale={stale} />
      <Meter label="GPU utilization" value={node.telemetry?.gpu_pct ?? null} stale={stale} />
      <dl className="detail-list">
        <div><dt><Cpu size={15} /> Logical cores</dt><dd>{node.capabilities.cpu_cores ?? 'Unavailable'}</dd></div>
        <div><dt><HardDrive size={15} /> RAM available</dt><dd>{bytes(node.telemetry?.available_memory_bytes ?? null)}{stale && <small> · stale</small>}</dd></div>
        <div><dt><LayoutGrid size={15} /> Queue depth</dt><dd>{node.telemetry?.queue_depth ?? 'Unavailable'}</dd></div>
        <div><dt><TimerReset size={15} /> Last heartbeat</dt><dd>{timeLabel(node.last_seen_ms)}</dd></div>
        <div><dt><ActivityIcon size={15} /> Telemetry sample</dt><dd>{node.telemetry ? timeLabel(node.telemetry.timestamp_ms) : 'Unavailable'}</dd></div>
      </dl>
      {stale && <p className="notice"><TriangleAlert size={15} /> Latest resource sample is stale.</p>}
      <WhatIf source={source} node={node.node_id} />
    </div>
  </section>;
}

function Timeline({ snapshot }: { snapshot: Snapshot }) {
  const [filter, setFilter] = useState<'all' | 'decision' | 'recovery' | 'membership'>('all');
  const events = [...snapshot.activity]
    .filter((entry) => filter === 'all' || entry.kind === filter)
    .sort((left, right) => right.timestamp_ms - left.timestamp_ms);
  const icons: Record<Activity['kind'], React.ReactNode> = {
    decision: <GitBranch size={16} />, recovery: <RefreshCw size={16} />, membership: <Server size={16} />,
  };
  return <section className="panel timeline"><header className="panel-head"><div><h2><ActivityIcon size={18} /> Activity timeline</h2><p>Scheduling, membership and recovery events</p></div></header>
    <div className="timeline-filters" aria-label="Activity type">
      {(['all', 'decision', 'recovery', 'membership'] as const).map((kind) => <button key={kind} className={kind === filter ? 'filter-active' : ''} aria-pressed={kind === filter} onClick={() => setFilter(kind)}>{kind}</button>)}
    </div>
    <div className="timeline-events">
      {events.length ? events.map((event) => <article className="timeline-event" key={event.id}>
        <span className={`event-icon event-${event.kind}`}>{icons[event.kind]}</span>
        <div><div className="event-heading"><strong>{event.title}</strong><time dateTime={new Date(event.timestamp_ms).toISOString()}>{timeLabel(event.timestamp_ms)}</time></div><p>{event.detail}</p><small>{event.kind}{event.node_id && ` · ${event.node_id}`}</small></div>
      </article>) : <div className="empty">No matching events.</div>}
    </div>
  </section>;
}

export default function App() {
  // The Head serves the built page itself, so open with its live data.
  const served = window.location.port !== '5173';
  const home = served ? window.location.origin : 'http://127.0.0.1:8765';
  const [mode, setMode] = useState<'fixture' | 'live'>(served ? 'live' : 'fixture');
  const [count, setCount] = useState(4);
  const [scenario, setScenario] = useState<FixtureScenario>('normal');
  const [selected, setSelected] = useState<string | null>(null);
  const [apiInput, setApiInput] = useState(home);
  const [apiUrl, setApiUrl] = useState(home);
  const [sourceError, setSourceError] = useState<string | null>(null);
  const [retryKey, setRetryKey] = useState(0);
  const source = useMemo(
    () => mode === 'fixture' ? fixtureSource(count, scenario) : liveSource(apiUrl),
    [mode, count, scenario, apiUrl, retryKey],
  );
  const state = useMonitor(source);
  const now = useNow();
  const snapshot = state.snapshot;
  const selectedNode = snapshot?.nodes.find((node) => node.node_id === selected) ?? snapshot?.nodes[0];
  const schedulable = snapshot?.nodes.filter((node) => displayStatus(node, now) === 'active' && node.schedulable).length;

  function connectLive(event: React.FormEvent) {
    event.preventDefault();
    try {
      liveSource(apiInput);
      setApiUrl(apiInput);
      setSourceError(null);
      setRetryKey((key) => key + 1);
    } catch (error) {
      setSourceError(error instanceof Error ? error.message : 'Invalid API origin');
    }
  }

  return <div className="app-shell">
    <header className="app-header">
      <div className="brand"><span className="brand-icon"><Network size={24} /></span><div><strong>ORBIT<span>–</span>EDGE X</strong><small>COMMAND CENTER</small></div></div>
      <div className="header-status"><span className={`mode-pill ${mode}`}>{mode === 'fixture' ? 'Fixture data' : 'Live API'}</span><ConnectionBadge value={state.connection} /><span className="header-time">{timeLabel(now)}</span></div>
    </header>
    <main>
      <div className="page-heading"><div><span className="eyebrow">EDGE OPERATIONS</span><h1>Live safety network</h1><p>Every camera, laptop and connection, with alerts and search.</p></div>
        <button className="refresh-button" onClick={() => setRetryKey((key) => key + 1)}><RefreshCw size={16} /> Refresh snapshot</button>
      </div>
      <section className="controls" aria-label="Data source controls">
        <div className="source-control"><span>Source</span><div className="segmented"><button className={mode === 'fixture' ? 'active' : ''} aria-pressed={mode === 'fixture'} onClick={() => setMode('fixture')}>Fixture</button><button className={mode === 'live' ? 'active' : ''} aria-pressed={mode === 'live'} onClick={() => setMode('live')}>Live API</button></div></div>
        {mode === 'fixture' ? <>
          <label>Workers<select aria-label="Worker count" value={count} onChange={(event) => setCount(Number(event.target.value))}>{[1, 2, 3, 4, 5].map((n) => <option key={n} value={n}>{n} worker{n > 1 ? 's' : ''}</option>)}</select></label>
          <label>Scenario<select aria-label="Fixture scenario" value={scenario} onChange={(event) => setScenario(event.target.value as FixtureScenario)}>{scenarioOptions.map((option) => <option key={option.value} value={option.value}>{option.label}</option>)}</select></label>
          <div className="source-note"><CircleDot size={15} /> Sample data, no real cameras</div>
        </> : <form className="live-form" onSubmit={connectLive}><label>API origin<input value={apiInput} onChange={(event) => setApiInput(event.target.value)} placeholder="http://192.168.1.10:8765" /></label><button type="submit">Connect <ArrowRightLeft size={15} /></button>{sourceError && <small role="alert">{sourceError}</small>}</form>}
      </section>
      {state.message && <div className="connection-alert" role="status"><WifiOff size={18} /> {state.message}. Reconnection is automatic.</div>}
      {!snapshot ? <section className="panel waiting"><Wifi size={24} /><h2>Waiting for a snapshot</h2><p>{mode === 'live' ? 'Connect an available Head API to see cluster state.' : 'Loading fixture state.'}</p></section> : <>
        <div className="metrics">
          <Metric label="Compute nodes" value={snapshot.nodes.length} subtitle="Registered membership" icon={<Server size={20} />} />
          <Metric label="Schedulable" value={schedulable ?? 0} subtitle="Active and fresh workers" icon={<ShieldCheck size={20} />} />
          <Metric label="Camera sources" value={snapshot.cameras.length} subtitle="Registered camera inventory" icon={<Camera size={20} />} />
          <Metric label="Open alerts" value={snapshot.alerts.filter((alert) => alert.status === 'missing').length} subtitle="Expected arrivals missed" icon={<BellRing size={20} />} />
        </div>
        <div className="primary-grid"><LiveMap snapshot={snapshot} now={now} selected={selectedNode?.node_id ?? null} onSelect={setSelected}/><NodeDetail node={selectedNode} now={now} source={source} /></div>
        <div className="tools-grid"><Alerts alerts={snapshot.alerts} /><AskPanel source={source} /></div>
        <Timeline snapshot={snapshot} />
      </>}
    </main>
    <footer className="app-footer"><span>ORBIT-EDGE X · CORE-09</span><span>{mode === 'fixture' ? 'Fixture mode · no physical camera feed' : 'Live mode · actual connected API only'}</span></footer>
  </div>;
}
