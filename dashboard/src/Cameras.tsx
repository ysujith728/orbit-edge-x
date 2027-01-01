import { useEffect, useRef, useState } from 'react';
import { type SearchAnswer, type Sighting, type Snapshot } from './contracts';
import { clock, message, size } from './format';
import { type DashboardSource } from './source';
import { cameraStatus, Status } from './ui';
import { ClipPlayer, GhostView, LiveView, Still, Viewing } from './Viewer';

const LONGEST_MS = 59_000;
const PER_LAPTOP = 20;
const SUGGESTIONS = ['person last 5 minutes', 'red person last 10 minutes', 'bag last 10 minutes'];

export const describe = (item: Pick<Sighting, 'colour' | 'label'>) => `${item.colour ?? 'colour unknown'} ${item.label}`;

/** A long sighting opens at its most recent minute. */
export function sightingWindow(item: Pick<Sighting, 'first_seen_ms' | 'last_seen_ms'>): [number, number] {
  const until = item.last_seen_ms + 500;
  return [Math.max(item.first_seen_ms - 500, until - LONGEST_MS), until];
}

/** Every laptop that was asked gets a row, including those with nothing and those that stayed silent. */
export function byLaptop(answer: SearchAnswer) {
  return [
    ...answer.answered.map((node) => ({ node, answered: true, found: answer.sightings.filter((item) => item.node_id === node) })),
    ...answer.unavailable.map((node) => ({ node, answered: false, found: [] as Sighting[] })),
  ].sort((a, b) => b.found.length - a.found.length || Number(b.answered) - Number(a.answered));
}

export function SightingClip({ item, source, place, onClose }: { item: Sighting; source: DashboardSource; place: (id: string) => string; onClose: () => void }) {
  const [since, until] = sightingWindow(item);
  return <Viewing title={`${describe(item)}, ${place(item.camera_id)}`} onClose={onClose}>
    <ClipPlayer source={source} camera={item.camera_id} since={since} until={until} track={item.local_track_id} alt={`${describe(item)} at ${place(item.camera_id)}`} />
    <p className="viewing-note">Sent from {item.node_id} because you opened it. A match looks similar. It does not prove this is the same person.</p>
  </Viewing>;
}

function Finder({ source, place }: { source: DashboardSource; place: (id: string) => string }) {
  const [text, setText] = useState('person last 5 minutes');
  const [answer, setAnswer] = useState<SearchAnswer | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);
  const [open, setOpen] = useState<Sighting | null>(null);
  const latest = useRef(0);
  useEffect(() => { latest.current += 1; setAnswer(null); setError(null); setOpen(null); setBusy(false); }, [source]);

  async function search(question: string) {
    const mine = ++latest.current;  // A slow answer to an earlier question must not replace this one.
    setText(question); setBusy(true); setError(null); setAnswer(null);
    try {
      const found = await source.ask(question);
      if (mine === latest.current) setAnswer(found);
    } catch (reason) { if (mine === latest.current) setError(message(reason)); }
    if (mine === latest.current) setBusy(false);
  }

  return <section className="finder" aria-label="Find in video">
    <h1>Find someone or something</h1>
    <form onSubmit={(event) => { event.preventDefault(); void search(text); }}>
      <input aria-label="What to find" value={text} maxLength={200} onChange={(event) => setText(event.target.value)} />
      <button type="submit" disabled={busy}>{busy ? 'Searching' : 'Search'}</button></form>
    <p className="finder-help">Name an object, a colour and a time. Try {SUGGESTIONS.map((item, i) =>
      <span key={item}>{i > 0 && ', '}<button type="button" onClick={() => void search(item)}>{item}</button></span>)}.</p>
    {error && <p className="notice" role="alert">{error}</p>}
    {answer && <div className="found" aria-live="polite">
      <h2>{answer.sightings.length ? `${answer.sightings.length} ${answer.sightings.length === 1 ? 'match' : 'matches'}` : 'No matches'} from {answer.answered.length} of {answer.answered.length + answer.unavailable.length} laptops</h2>
      <p>The search itself moved {size(answer.answer_bytes)} of text.{answer.ignored_words.length > 0 && ` Not understood: ${answer.ignored_words.join(', ')}.`}</p>
      {byLaptop(answer).map(({ node, answered, found }) => <section key={node} className="found-laptop" aria-label={node}>
        <h3>{node}<small>{!answered ? 'Did not answer' : found.length >= PER_LAPTOP ? `Newest ${found.length} found` : found.length ? `${found.length} found` : 'Nothing found'}</small></h3>
        {found.length > 0 && <ul>{found.map((item) => <li key={`${item.camera_id}:${item.local_track_id}:${item.first_seen_ms}`}>
          <button onClick={() => setOpen(item)}>
            <Still source={source} camera={item.camera_id} at={Math.round((Math.max(item.first_seen_ms, item.last_seen_ms - LONGEST_MS) + item.last_seen_ms) / 2)} track={item.local_track_id} alt="" />
            <strong>{describe(item)}</strong><span>{place(item.camera_id)}, {clock(item.last_seen_ms)}</span></button></li>)}</ul>}
      </section>)}
    </div>}
    {open && <SightingClip item={open} source={source} place={place} onClose={() => setOpen(null)} />}
  </section>;
}

export function Cameras({ source, snapshot, now, place }: { source: DashboardSource; snapshot: Snapshot; now: number; place: (id: string) => string }) {
  const [views, setViews] = useState<Record<string, 'ghost' | 'video'>>({});
  useEffect(() => setViews({}), [source]);
  const show = (id: string, view: 'ghost' | 'video' | null) => setViews(({ [id]: _, ...rest }) => view ? { ...rest, [id]: view } : rest);
  return <>
    <Finder source={source} place={place} />
    <section className="wall" aria-label="Live cameras"><header className="panel-head"><div><h2>Live cameras</h2>
      <p>Ghost view shows people as moving figures. The laptop sends body points and no picture. Real video is sent only while you watch it.</p></div></header>
      <div className="wall-grid">{snapshot.cameras.map(({ camera_id: id, node_id: node }) => {
        const status = cameraStatus(snapshot.cameras.find((camera) => camera.camera_id === id)!, snapshot, now);
        const view = views[id];
        return <article key={id} className="wall-camera" aria-label={place(id)}>
          {view === 'ghost' ? <GhostView source={source} camera={id} alt={`Ghost view of ${place(id)}`} />
            : view === 'video' ? <LiveView source={source} camera={id} alt={`Live view of ${place(id)}`} />
            : <div className="frame ghost">{status === 'active'
              ? <button className="wall-start" onClick={() => show(id, 'ghost')}>Watch ghost view</button>
              : <span className="frame-wait">Not available</span>}</div>}
          <footer><div><strong>{place(id)}</strong><small>{id} on {node}</small></div>
            {view ? <div className="wall-actions">{status !== 'active' && <Status value={status} />}<div className="switch" role="group" aria-label="View">
              <button aria-pressed={view === 'ghost'} onClick={() => show(id, 'ghost')}>Ghost</button><button aria-pressed={view === 'video'} onClick={() => show(id, 'video')}>Real video</button></div>
              <button className="button" onClick={() => show(id, null)}>Stop</button></div> : <Status value={status} />}</footer>
        </article>;
      })}{!snapshot.cameras.length && <p className="empty">No cameras have joined yet.</p>}</div>
    </section>
  </>;
}
