import { useEffect, useMemo, useRef, useState } from 'react';
import {
  Bell, BellOff, GitBranch, Maximize, Moon, RefreshCw, Server, Sun, WifiOff,
} from 'lucide-react';
import { type Activity, type History, type NodeState, type Snapshot } from './contracts';
import { Cameras } from './Cameras';
import { CpuChart } from './Charts';
import { coverage } from './coverage';
import { CoveragePanel, Overview } from './CoveragePanel';
import { fixtureSource, type FixtureScenario } from './fixture';
import { ago, clock } from './format';
import { LiveMap } from './LiveMap';
import { monitor, type MonitorState } from './monitor';
import { Alerts, AskPanel, WhatIf } from './Operator';
import { Results } from './Results';
import { Sign, type SignWalk, type Tone } from './Sign';
import { routes, SiteMap } from './SiteMap';
import { liveSource, type DashboardSource } from './source';
import { displayStatus, telemetryStale } from './state';
import { Brand, Status } from './ui';
import './styles.css';
import './panels.css';
import './cameras.css';

const EMPTY: MonitorState = { connection: 'connecting', snapshot: null, message: null };
const DEV_PORT = '5173';
const scenarios: { value: FixtureScenario; label: string }[] = [
  { value: 'normal', label: 'Typical day' }, { value: 'no-leader', label: 'No Head' },
  { value: 'blind', label: 'Camera outage' },
  { value: 'stale', label: 'Silent laptop' }, { value: 'gap', label: 'Missing update' },
  { value: 'disconnect', label: 'Connection loss' },
];
const pages = [['watch', 'Watch'], ['cameras', 'Cameras'], ['system', 'System'], ['results', 'Results']] as const;
type Page = (typeof pages)[number][0];

function useMonitor(source: DashboardSource): MonitorState {
  const [view, setView] = useState<{ source: DashboardSource; state: MonitorState }>({ source, state: EMPTY });
  useEffect(() => monitor(source, (state) => setView({ source, state })), [source]);
  return view.source === source ? view.state : EMPTY;
}

function useNow(): number {
  const [now, setNow] = useState(Date.now());
  useEffect(() => {
    const id = setInterval(() => setNow(Date.now()), 500);
    return () => clearInterval(id);
  }, []);
  return now;
}

function useHistory(source: DashboardSource, enabled: boolean): History {
  const [history, setHistory] = useState<History>({});
  useEffect(() => {
    setHistory({});
    if (!enabled) return;
    let current = true;
    const load = () => source.history().then((value) => { if (current) setHistory(value); }, () => undefined);
    void load();
    const id = setInterval(load, 2_000);
    return () => { current = false; clearInterval(id); };
  }, [source, enabled]);
  return history;
}

/** Remember a display choice on this computer. Storage may be blocked. */
function usePreference(name: string, initial: string): [string, (value: string) => void] {
  const [value, setValue] = useState(() => { try { return localStorage.getItem(name) ?? initial; } catch { return initial; } });
  return [value, (next) => { setValue(next); try { localStorage.setItem(name, next); } catch { /* keep for this visit */ } }];
}

function beep() {
  try {
    const audio = new AudioContext();
    const tone = audio.createOscillator();
    const volume = audio.createGain();
    tone.connect(volume).connect(audio.destination);
    tone.frequency.value = 660;
    volume.gain.setValueAtTime(0.15, audio.currentTime);
    volume.gain.exponentialRampToValueAtTime(0.001, audio.currentTime + 0.5);
    tone.start();
    tone.stop(audio.currentTime + 0.5);
    tone.onended = () => void audio.close();
  } catch { /* the alert is still shown on screen */ }
}

export function headline(snapshot: Snapshot, now: number, data = coverage(snapshot, now)): { tone: Tone; title: string; detail: string; walk?: SignWalk } {
  const open = snapshot.alerts.filter((alert) => alert.status === 'missing' && !alert.review);
  const gap = data.rows.find(row => !row.verified);
  const health = gap ? `${gap.name}: ${gap.reason}.${gap.areas.length ? ` Affects ${gap.areas.join(' and ')}.` : ''}` : 'No open missing-arrival alerts.';
  if (open.length) {
    const area = open[0].hidden_area;
    const title = area ? `Someone did not arrive. Check ${area}.` : 'Someone did not arrive. Please check.';
    const old = now - open[0].timestamp_ms > 30 * 60_000 ? ` Raised ${clock(open[0].timestamp_ms, now)}.` : '';
    const detail = (open.length === 1 ? 'Verify the location with a volunteer, then record the outcome.'
      : `${open.length} open alerts in recent history. Showing the latest location.`) + old;
    const place = (id: string | null) => id && (snapshot.site?.cameras.find((camera) => camera.camera_id === id)?.name ?? id);
    const from = place(open[0].source_camera_id);
    const to = place(open[0].target_camera_id);
    return { tone: 'bad', title, detail, walk: from && to ? { from, to, progress: null } : undefined };
  }
  if (!snapshot.nodes.length) return { tone: 'warn', title: 'Waiting for laptops to join.', detail: 'Start a worker on each laptop.' };
  if (!data.head) return { tone: 'warn', title: 'Coordination unavailable.', detail: 'Check the Head before relying on arrival alerts.' };
  if (!data.rows.length) return { tone: 'warn', title: 'No cameras registered.', detail: 'Connect a camera to a worker.' };
  if (gap || data.active < snapshot.nodes.length) return { tone: 'warn', title: 'Check site coverage.', detail: gap ? health : 'Check inactive workers on System.' };
  if (!data.total) return { tone: 'warn', title: 'No routes configured.', detail: 'Arrival checks need a route between two cameras.' };
  const unchecked = snapshot.alerts.find((alert) => alert.status === 'unverifiable' && !alert.review);
  const due = routes(snapshot, now).filter((route) => route.state === 'expected' || route.state === 'late');
  if (due.length) return {
    tone: 'expected',
    title: due[0].state === 'late' ? `Waiting for arrival at ${due[0].to.name}.` : `Someone is on the way to ${due[0].to.name}.`,
    detail: due[0].state === 'late' ? 'The estimated arrival time has passed. The check is still in progress.' : health,
    walk: { from: due[0].from.name, to: due[0].to.name, progress: due[0].progress },
  };
  if (unchecked) return {
    tone: 'warn', title: unchecked.hidden_area ? `One arrival could not be checked. Look at ${unchecked.hidden_area}.` : 'One arrival could not be checked.',
    detail: 'The next camera was not working at the time. Record what you find.',
  };
  return { tone: 'good', title: 'All clear.', detail: health };
}

function NodeDetail({ node, now, source, history }: { node: NodeState | undefined; now: number; source: DashboardSource; history: History }) {
  if (!node) return <section className="panel details"><div className="empty">Choose a laptop on the map.</div></section>;
  const stale = telemetryStale(node, now);
  const memory = node.telemetry?.available_memory_bytes ?? null;
  const facts: [string, string][] = [
    ['Free memory', memory === null ? 'Unavailable' : `${(memory / 1e9).toFixed(1)} GB`],
    ['Pictures waiting', String(node.telemetry?.queue_depth ?? 'Unavailable')],
    ['Processor cores', String(node.capabilities.cpu_cores ?? 'Unavailable')],
    ['GPU', node.telemetry?.gpu_pct == null ? 'Unavailable' : `${Math.round(node.telemetry.gpu_pct)}%`],
    ['Detector', node.capabilities.models.join(', ') || 'Unavailable'],
    ['Last heartbeat', ago(node.last_seen_ms, now)],
  ];
  return <section className="panel details">
    <header className="panel-head"><div><h2>{node.node_id}</h2><p>{node.endpoint}</p></div><Status value={displayStatus(node, now)} /></header>
    <div className="detail-body">
      <CpuChart rows={history[node.node_id] ?? []} name={node.node_id} />
      <dl className="facts">{facts.map(([name, value]) => <div key={name}><dt>{name}</dt><dd>{value}</dd></div>)}</dl>
      {stale && <p className="notice">The latest reading is old.</p>}
      <WhatIf source={source} node={node.node_id} />
    </div>
  </section>;
}

function Timeline({ snapshot }: { snapshot: Snapshot }) {
  const [filter, setFilter] = useState<'all' | Activity['kind']>('all');
  const events = snapshot.activity.filter((entry) => filter === 'all' || entry.kind === filter);
  const icons: Record<Activity['kind'], React.ReactNode> = {
    decision: <GitBranch size={16} />, recovery: <RefreshCw size={16} />, membership: <Server size={16} />,
  };
  return <section className="panel timeline"><header className="panel-head"><div><h2>What happened</h2><p>Laptops joining, leaving and sharing work</p></div>
    <div className="filters" role="group" aria-label="Show">{(['all', 'decision', 'recovery', 'membership'] as const).map((kind) =>
      <button key={kind} aria-pressed={kind === filter} onClick={() => setFilter(kind)}>{kind}</button>)}</div></header>
    <div className="scroll">{events.length ? events.map((event) => <article className="timeline-event" key={event.id}>
      <span className="event-icon">{icons[event.kind]}</span><div><strong>{event.title}</strong><p>{event.detail}</p></div>
      <time dateTime={new Date(event.timestamp_ms).toISOString()}>{clock(event.timestamp_ms)}</time></article>) : <div className="empty">Nothing yet.</div>}</div>
  </section>;
}

export default function App() {
  const served = window.location.port !== DEV_PORT;
  const [mode, setMode] = useState<'fixture' | 'live'>(served ? 'live' : 'fixture');
  const [page, setPage] = useState<Page>('watch');
  const [count, setCount] = useState(4);
  const [scenario, setScenario] = useState<FixtureScenario>('normal');
  const [selected, setSelected] = useState<string | null>(null);
  const [apiInput, setApiInput] = useState(served ? window.location.origin : 'http://127.0.0.1:8765');
  const [apiUrl, setApiUrl] = useState(apiInput);
  const [sourceError, setSourceError] = useState<string | null>(null);
  const [retryKey, setRetryKey] = useState(0);
  const [theme, setTheme] = usePreference('orbit-theme', window.matchMedia('(prefers-color-scheme: dark)').matches ? 'dark' : 'light');
  const [sound, setSound] = usePreference('orbit-sound', 'off');
  const [projector, setProjector] = usePreference('orbit-projector', 'off');
  const source = useMemo(() => mode === 'fixture' ? fixtureSource(count, scenario) : liveSource(apiUrl), [mode, count, scenario, apiUrl, retryKey]);
  const state = useMonitor(source);
  const now = useNow();
  const snapshot = state.snapshot;
  const history = useHistory(source, page === 'system' && snapshot !== null);
  const node = snapshot?.nodes.find((entry) => entry.node_id === selected) ?? snapshot?.nodes[0];
  const data = snapshot && coverage(snapshot, now);
  const summary = snapshot && data && headline(snapshot, now, data);
  const paused = state.connection !== 'connected';
  const origin = mode === 'fixture' ? 'Sample' : snapshot?.camera_health.some(h => h.kind === 'synthetic') ? 'Generated input' : 'Head feed';
  const open = snapshot?.alerts.filter((alert) => alert.status === 'missing' && !alert.review) ?? [];

  const place = (id: string) => snapshot?.site?.cameras.find((camera) => camera.camera_id === id)?.name ?? id;

  useEffect(() => { document.documentElement.dataset.theme = theme; }, [theme]);
  useEffect(() => { document.documentElement.dataset.projector = projector; }, [projector]);
  useEffect(() => { document.title = `${open.length ? `(${open.length}) ` : ''}ORBIT-EDGE X | Command Center`; }, [open.length]);

  // Sound only for alerts that appear while this page is watching.
  const heard = useRef<{ source: DashboardSource; ids: Set<string> } | null>(null);
  const openIds = open.map((alert) => alert.id).join();
  useEffect(() => {
    if (!snapshot) return;
    const ids = new Set(openIds.split(',').filter(Boolean));
    if (heard.current?.source === source && sound === 'on' && [...ids].some((id) => !heard.current!.ids.has(id))) beep();
    heard.current = { source, ids };
  }, [openIds, source, sound, snapshot === null]);

  function connectLive(event: React.FormEvent) {
    event.preventDefault();
    try {
      liveSource(apiInput);
      setApiUrl(apiInput); setSourceError(null); setRetryKey((key) => key + 1);
    } catch (error) { setSourceError(error instanceof Error ? error.message : 'Invalid address'); }
  }

  const sign = snapshot && summary && <Sign updatedAt={snapshot.timestamp_ms} paused={paused} small={page !== 'watch'} {...(paused
    ? { tone: 'warn', title: 'Updates paused. Check the Head.', detail: 'Last known state only. Waiting for a fresh snapshot.' }
    : summary)} />;

  return <div className="app">
    <header className="top">
      <div className="brand"><Brand /><strong>ORBIT-EDGE X</strong></div>
      <nav aria-label="Pages">{pages.map(([id, label]) =>
        <button key={id} aria-current={page === id ? 'page' : undefined} onClick={() => { setPage(id); window.scrollTo(0, 0); }}>
          {label}{id === 'watch' && open.length > 0 && <b aria-label={`${open.length} open alerts`}>{open.length}</b>}
        </button>)}</nav>
      <div className="tools">
        <button className="input-kind" aria-label={`Data source: ${origin}. Change source`} onClick={() => document.getElementById('source')?.focus()}>{origin}</button>
        <span className="link-state"><Status value={state.connection} /></span>
        <button className="icon" aria-pressed={sound === 'on'} aria-label="Alert sound" title="Alert sound" onClick={() => { if (sound !== 'on') beep(); setSound(sound === 'on' ? 'off' : 'on'); }}>{sound === 'on' ? <Bell size={18} /> : <BellOff size={18} />}</button>
        <button className="icon" aria-pressed={projector === 'on'} aria-label="Projector size" title="Projector size" onClick={() => setProjector(projector === 'on' ? 'off' : 'on')}><Maximize size={18} /></button>
        <button className="icon" aria-label={theme === 'dark' ? 'Use light theme' : 'Use dark theme'} title="Theme" onClick={() => setTheme(theme === 'dark' ? 'light' : 'dark')}>{theme === 'dark' ? <Sun size={18} /> : <Moon size={18} />}</button>
      </div>
    </header>
    <main>
      {state.message && <div className="page"><div className="notice connection-alert" role="status"><WifiOff size={18} /> {state.message}. Trying again.</div></div>}
      {!snapshot || !summary || !data ? <section className="page waiting"><h1>Waiting for the Head</h1><p>{mode === 'live' ? `No answer yet from ${apiUrl}. Check that the Head is running.` : 'Loading sample data.'}</p></section>
        : page === 'watch' ? <>
          <div className="stage">{sign}
            {!paused && <Overview data={data} workers={snapshot.nodes.length} />}
            <SiteMap snapshot={snapshot} now={now} />
            <div className="side sheet"><Alerts alerts={snapshot.alerts} source={source} now={now} place={place} /><AskPanel source={source} place={place} /></div>
          </div>
          <div className="page">
            {!paused && <CoveragePanel data={data} inspect={id => { setSelected(id); setPage('system'); window.scrollTo(0, 0); }} />}
            <Timeline snapshot={snapshot} />
          </div>
        </> : <div className="page">{sign}
          {page === 'system' && <><div className="system"><LiveMap snapshot={snapshot} now={now} selected={node?.node_id ?? null} onSelect={setSelected} />
            <NodeDetail node={node} now={now} source={source} history={history} /></div><Timeline snapshot={snapshot} /></>}
          {page === 'cameras' && <Cameras source={source} snapshot={snapshot} now={now} place={place} />}
          {page === 'results' && <Results source={source} snapshot={snapshot} />}
        </div>}
    </main>
    <footer id="source" className="source" tabIndex={-1} aria-label="Data source">
      <span className={`mode mode-${mode}`}>{mode === 'fixture' ? 'Sample data, no real cameras' : 'Live data'}</span>
      <div className="switch" role="group" aria-label="Source"><button aria-pressed={mode === 'fixture'} onClick={() => setMode('fixture')}>Sample</button><button aria-pressed={mode === 'live'} onClick={() => setMode('live')}>Live</button></div>
      {mode === 'fixture' ? <><label>Laptops <select aria-label="Worker count" value={count} onChange={(event) => setCount(Number(event.target.value))}>{[1, 2, 3, 4, 5].map((n) => <option key={n}>{n}</option>)}</select></label>
        <label>Situation <select aria-label="Fixture scenario" value={scenario} onChange={(event) => setScenario(event.target.value as FixtureScenario)}>{scenarios.map((option) => <option key={option.value} value={option.value}>{option.label}</option>)}</select></label></>
        : <form onSubmit={connectLive}><label>Head address <input value={apiInput} onChange={(event) => setApiInput(event.target.value)} /></label><button type="submit">Connect</button>{sourceError && <small role="alert">{sourceError}</small>}</form>}
    </footer>
  </div>;
}
