import { useEffect, useState } from 'react';
import { type Alert, type SearchAnswer, type Verdict, type WhatIfAnswer } from './contracts';
import { ago, clock, message } from './format';
import { type DashboardSource } from './source';

const reasons: Record<string, string> = {
  would_move: 'would move', built_in_camera_lost: 'built-in camera is lost with the laptop',
  no_laptop_has_room: 'no other laptop can take it',
};
const verdicts: Record<string, string> = {
  no_cameras_affected: 'No cameras would be affected.', all_cameras_covered: 'Every camera would be covered.',
  some_cameras_lost: 'Some cameras would be lost.', all_cameras_lost: 'All of its cameras would be lost.',
};

const verdictText: Record<Verdict, string> = { real: 'Really did not arrive', false_alarm: 'False alarm', unclear: 'Not sure' };

function AlertCard({ alert, source, now }: { alert: Alert; source: DashboardSource; now: number }) {
  const [note, setNote] = useState('');
  const [error, setError] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);

  async function review(verdict: Verdict) {
    setBusy(true); setError(null);
    try { await source.review(alert.id, verdict, note); } catch (reason) { setError(message(reason)); }
    setBusy(false);
  }

  const asks = !alert.review && alert.status !== 'unverifiable';
  return <article className={`alert alert-${alert.review ? 'reviewed' : alert.status}`}>
    <div className="alert-head"><strong>{alert.title}</strong><time dateTime={new Date(alert.timestamp_ms).toISOString()}>{ago(alert.timestamp_ms, now)}</time></div>
    <p>{alert.detail}</p>
    {asks && <><div className="verdicts" role="group" aria-label="What did you find?">{(Object.keys(verdictText) as Verdict[]).map((verdict) =>
      <button key={verdict} disabled={busy} onClick={() => review(verdict)}>{verdictText[verdict]}</button>)}</div>
      <input aria-label="Note" value={note} maxLength={200} placeholder="Add a note first (optional)" onChange={(event) => setNote(event.target.value)} /></>}
    {alert.review && <p className="verdict"><b>{verdictText[alert.review.verdict]}</b>{alert.review.note && `: ${alert.review.note}`}</p>}
    {error && <small role="alert">{error}</small>}
    {alert.synthetic && <small>From generated pictures</small>}
  </article>;
}

export function Alerts({ alerts, source, now }: { alerts: Alert[]; source: DashboardSource; now: number }) {
  // Unanswered alerts stay on top until someone says what they found.
  const waiting = (alert: Alert) => !alert.review && alert.status === 'missing';
  const ordered = [...alerts.filter(waiting), ...alerts.filter((alert) => !waiting(alert))];
  return <section className="panel alerts"><header className="panel-head"><div><h2>Alerts</h2><p>Check the place, then say what you found.</p></div></header>
    <div className="scroll">{ordered.length ? ordered.map((alert) => <AlertCard key={alert.id} alert={alert} source={source} now={now} />) : <div className="empty">No alerts.</div>}</div>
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

  return <section className="panel ask"><header className="panel-head"><div><h2>Ask the cameras</h2><p>Each laptop searches its own records. No video is sent.</p></div></header>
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
