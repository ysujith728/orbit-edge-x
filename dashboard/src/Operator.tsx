import { useEffect, useRef, useState } from 'react';
import { ChevronLeft, ChevronRight } from 'lucide-react';
import { type Alert, type SearchAnswer, type Sighting, type Verdict, type WhatIfAnswer } from './contracts';
import { ago, clock, message } from './format';
import { type DashboardSource } from './source';
import { describe, SightingClip } from './Cameras';
import { ClipPlayer, LiveView, Still, Viewing } from './Viewer';

const reasons: Record<string, string> = {
  would_move: 'would move', built_in_camera_lost: 'built-in camera is lost with the laptop',
  no_laptop_has_room: 'no other laptop can take it',
};
const verdicts: Record<string, string> = {
  no_cameras_affected: 'No cameras would be affected.', all_cameras_covered: 'Every camera would be covered.',
  some_cameras_lost: 'Some cameras would be lost.', all_cameras_lost: 'All of its cameras would be lost.',
};

const SETTLE_MS = 900;
const verdictText: Record<Verdict, string> = { real: 'Really did not arrive', false_alarm: 'False alarm', unclear: 'Not sure' };

function AlertCard({ alert, source, now, note, onNote, pin, place, replaced }: {
  replaced: boolean; place: (id: string) => string; alert: Alert; source: DashboardSource; now: number; note: string; onNote: (text: string) => void; pin: () => void;
}) {
  const [error, setError] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);
  const [seeing, setSeeing] = useState(false);
  const { source_camera_id: from, target_camera_id: to, left_at_ms: left } = alert;

  async function review(verdict: Verdict) {
    if (replaced && Date.now() - shownAt < SETTLE_MS) return;
    pin();
    setBusy(true); setError(null);
    try { await source.review(alert.id, verdict, note); } catch (reason) { setError(message(reason)); }
    setBusy(false);
  }

  // A card that has just replaced another ignores clicks that were meant for the old one.
  const [shownAt] = useState(() => Date.now());
  const asks = !alert.review;
  return <article className={`alert alert-${alert.review ? 'reviewed' : alert.status}`} onPointerEnter={pin} onFocusCapture={pin}>
    <div className="alert-head"><strong>{alert.title}</strong><time dateTime={new Date(alert.timestamp_ms).toISOString()}>{ago(alert.timestamp_ms, now)}</time></div>
    <p>{alert.detail}</p>
    {from && to && left !== null && <button className="button alert-see" onClick={() => { pin(); setSeeing(true); }}>See what the cameras saw</button>}
    {seeing && from && to && left !== null && <Viewing title={alert.hidden_area ? `Last seen before ${alert.hidden_area}` : 'Last seen'} onClose={() => setSeeing(false)}>
      <div className="compare">
        <section><h3>Last seen at {place(from)}</h3><ClipPlayer source={source} camera={from} since={left - 6_000} until={left + 2_000} alt={`Last clip from ${place(from)}`} /></section>
        <section><h3>{place(to)} now</h3><LiveView source={source} camera={to} alt={`Live view of ${place(to)}`} /></section>
      </div>
      <p className="viewing-note">The clip shows everyone in view at that time. Use it to know who to look for.</p>
    </Viewing>}
    {asks && <><input aria-label="Note" value={note} maxLength={200} placeholder="Add a note before reviewing (optional)" onFocus={pin} onChange={(event) => onNote(event.target.value)} />
      <div className="verdicts" role="group" aria-label="What did you find?" onFocus={pin}>{(Object.keys(verdictText) as Verdict[]).map((verdict) =>
      <button key={verdict} disabled={busy} onClick={() => review(verdict)}>{verdictText[verdict]}</button>)}</div>
    </>}
    {alert.review && <p className="verdict"><b>{verdictText[alert.review.verdict]}</b>{alert.review.note && `: ${alert.review.note}`}</p>}
    {error && <small role="alert">{error}</small>}
    {alert.synthetic && <small>Generated event</small>}
  </article>;
}

export function Alerts({ alerts, source, now, place }: { place: (id: string) => string; alerts: Alert[]; source: DashboardSource; now: number }) {
  const [selected, select] = useState<string | null>(null);
  const [notes, setNotes] = useState(new Map<string, string>());
  // Use IDs so an incoming alert cannot redirect an in-progress review.
  const waiting = (alert: Alert) => !alert.review && alert.status === 'missing';
  const open = alerts.filter(waiting);
  const ordered = [...open, ...alerts.filter((alert) => !waiting(alert))];
  const index = Math.max(0, ordered.findIndex(alert => alert.id === selected));
  const current = ordered[index];
  const shownBefore = useRef<string | null>(null);
  useEffect(() => { shownBefore.current = current?.id ?? null; }, [current?.id]);
  useEffect(() => {
    if (selected && !alerts.some(a => a.id === selected)) select(null);
    setNotes(old => {
      if (!old.size) return old;
      const keep = new Set(alerts.filter(a => !a.review).map(a => a.id));
      return new Map([...old].filter(([id]) => keep.has(id)));
    });
  }, [alerts, selected]);
  return <section className="panel alerts" aria-label="Arrival reviews">
    <header className="panel-head"><h2>Arrival reviews</h2>
      <span className="queue-count">{open.length} open, {ordered.length} recent</span></header>
    {current ? <>
      <div className="queue-controls">
        <select aria-label="Choose alert" value={current.id} onChange={e => select(e.target.value)}>
          {ordered.map((item, i) => <option key={item.id} value={item.id}>
            {i + 1}. {clock(item.timestamp_ms)}, {item.hidden_area || item.title}, {item.review ? 'Reviewed' : item.status.replaceAll('_', ' ')}
          </option>)}
        </select>
        <button className="icon" aria-label="Previous alert" disabled={index === 0} onClick={() => select(ordered[index - 1].id)}><ChevronLeft size={17} /></button>
        <button className="icon" aria-label="Next alert" disabled={index === ordered.length - 1} onClick={() => select(ordered[index + 1].id)}><ChevronRight size={17} /></button>
      </div>
      <AlertCard key={current.id} replaced={selected === null && shownBefore.current !== null && shownBefore.current !== current.id} place={place} alert={current} source={source} now={now} note={notes.get(current.id) ?? ''}
        pin={() => select(current.id)} onNote={value => setNotes(old => new Map(old).set(current.id, value))} />
      {selected && open.length > 0 && <button className="follow" onClick={() => select(null)}>
        {index > 0 ? 'View latest open alert' : 'Follow new alerts'}</button>}
    </> : <div className="empty">No alerts to review.</div>}
  </section>;
}

export function AskPanel({ source, place }: { source: DashboardSource; place: (id: string) => string }) {
  const [open, setOpen] = useState<Sighting | null>(null);
  const [text, setText] = useState('red backpack last 10 minutes');
  const [answer, setAnswer] = useState<SearchAnswer | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);
  useEffect(() => { setAnswer(null); setError(null); setOpen(null); }, [source]);

  async function submit(event: React.FormEvent) {
    event.preventDefault();
    setBusy(true); setError(null); setAnswer(null);
    try { setAnswer(await source.ask(text)); } catch (reason) { setError(message(reason)); }
    setBusy(false);
  }

  return <section className="panel ask"><header className="panel-head"><h2>Ask the cameras</h2></header>
    <form className="ask-form" onSubmit={submit}>
      <input aria-label="Question" value={text} maxLength={200} onChange={(event) => setText(event.target.value)} />
      <button type="submit" disabled={busy}>{busy ? 'Asking' : 'Ask'}</button>
    </form>
    {error && <p className="ask-note" role="alert">{error}</p>}
    {answer && <div className="ask-results">
      {!answer.complete && <p className="notice">Incomplete: no answer from {answer.unavailable.join(', ')}.</p>}
      {answer.ignored_words.length > 0 && <p className="ask-note">Not used: {answer.ignored_words.join(', ')}</p>}
      <p className="ask-note">{answer.answered.length} laptop(s) answered with {answer.answer_bytes} bytes of metadata.</p>
      {answer.sightings.length ? <ul tabIndex={0} aria-label="Matching sightings">{answer.sightings.map((item) => <li key={`${item.node_id}:${item.camera_id}:${item.local_track_id}:${item.first_seen_ms}`}>
        <button onClick={() => setOpen(item)}><Still source={source} camera={item.camera_id} at={Math.round(item.last_seen_ms - Math.min(1_000, (item.last_seen_ms - item.first_seen_ms) / 2))} track={item.local_track_id} alt="" />
          <div><strong>{describe(item)}</strong><span>{place(item.camera_id)}, last seen {clock(item.last_seen_ms)}</span></div></button>
      </li>)}</ul> : <p className="ask-note">No matching sightings on the laptops that answered.</p>}
    </div>}
    {open && <SightingClip item={open} source={source} place={place} onClose={() => setOpen(null)} />}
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
