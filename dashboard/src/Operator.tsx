import { useEffect, useState } from 'react';
import { BellRing, Search } from 'lucide-react';
import { type Alert, type SearchAnswer, type WhatIfAnswer } from './contracts';
import { type DashboardSource } from './source';

const reasons: Record<string, string> = {
  would_move: 'would move', built_in_camera_lost: 'built-in camera is lost with the laptop',
  no_laptop_has_room: 'no other laptop can take it',
};
const verdicts: Record<string, string> = {
  no_cameras_affected: 'No cameras would be affected.', all_cameras_covered: 'Every camera would be covered.',
  some_cameras_lost: 'Some cameras would be lost.', all_cameras_lost: 'All of its cameras would be lost.',
};

function clock(ms: number): string {
  return new Date(ms).toLocaleTimeString('en-GB');
}

function message(error: unknown): string {
  return error instanceof Error ? error.message : 'Request failed';
}

export function Alerts({ alerts }: { alerts: Alert[] }) {
  return <section className="panel alerts"><header className="panel-head"><div><h2><BellRing size={18} /> Safety alerts</h2><p>People expected at a camera who were not seen</p></div></header>
    <div className="timeline-events" aria-live="polite">
      {alerts.length ? alerts.map((alert) => <article className={`alert alert-${alert.status}`} key={alert.id}>
        <div className="event-heading"><strong>{alert.title}</strong><time dateTime={new Date(alert.timestamp_ms).toISOString()}>{clock(alert.timestamp_ms)}</time></div>
        <p>{alert.detail}</p>{alert.synthetic && <small>Synthetic demo data</small>}
      </article>) : <div className="empty">No alerts.</div>}
    </div>
  </section>;
}

export function AskPanel({ source }: { source: DashboardSource }) {
  const [text, setText] = useState('red backpack last 10 minutes');
  const [answer, setAnswer] = useState<SearchAnswer | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);
  useEffect(() => { setAnswer(null); setError(null); }, [source]);

  async function submit(event: React.FormEvent) {
    event.preventDefault();
    setBusy(true); setError(null); setAnswer(null);
    try { setAnswer(await source.ask(text)); } catch (reason) { setError(message(reason)); }
    setBusy(false);
  }

  return <section className="panel ask"><header className="panel-head"><div><h2><Search size={18} /> Ask the cameras</h2><p>Each laptop searches its own records. No video is sent.</p></div></header>
    <form className="ask-form" onSubmit={submit}>
      <input aria-label="Question" value={text} maxLength={200} onChange={(event) => setText(event.target.value)} />
      <button type="submit" disabled={busy}>{busy ? 'Asking' : 'Ask'}</button>
    </form>
    {error && <p className="ask-note" role="alert">{error}</p>}
    {answer && <div className="ask-results">
      {!answer.complete && <p className="notice">Incomplete: no answer from {answer.unavailable.join(', ')}.</p>}
      {answer.ignored_words.length > 0 && <p className="ask-note">Not used: {answer.ignored_words.join(', ')}</p>}
      {answer.sightings.length ? <ul>{answer.sightings.map((item) => <li key={`${item.node_id}:${item.camera_id}:${item.local_track_id}:${item.first_seen_ms}`}>
        <strong>{item.colour ?? 'colour unknown'} {item.label}</strong><span>{item.camera_id}, last seen {clock(item.last_seen_ms)}</span>
      </li>)}</ul> : <p className="ask-note">No matching sightings on the laptops that answered.</p>}
      <p className="ask-note">{answer.answered.length} laptop(s) answered with {answer.answer_bytes} bytes of metadata.</p>
    </div>}
  </section>;
}

export function WhatIf({ source, node }: { source: DashboardSource; node: string }) {
  const [report, setReport] = useState<WhatIfAnswer | null>(null);
  const [error, setError] = useState<string | null>(null);
  useEffect(() => { setReport(null); setError(null); }, [source, node]);

  async function rehearse() {
    setError(null);
    try { setReport(await source.whatIf(node)); } catch (reason) { setError(message(reason)); }
  }

  return <div className="what-if">
    <button type="button" onClick={rehearse}>What if this laptop fails?</button>
    {error && <p className="ask-note" role="alert">{error}</p>}
    {report && report.failed_node === node && <div role="status"><strong>{verdicts[report.verdict] ?? report.verdict}</strong>
      <ul>{report.cameras.map((camera) => <li key={camera.camera_id}>{camera.camera_id}: {reasons[camera.reason] ?? camera.reason}{camera.moves_to && ` to ${camera.moves_to}`}</li>)}</ul>
      <small>Rehearsal only. Nothing was moved.</small></div>}
  </div>;
}
