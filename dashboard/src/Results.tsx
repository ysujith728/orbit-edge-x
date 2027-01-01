import { useEffect, useState } from 'react';
import { Download } from 'lucide-react';
import { type Report, type Snapshot, type Spread } from './contracts';
import { duration, message, size } from './format';
import { type DashboardSource } from './source';
import { Traffic } from './Traffic';

const cell = (value: Spread | null, unit: string) => value === null ? 'Not measured' : `${value.median} / ${value.p95} ${unit}`;
const ratio = (value: number | null) => value === null ? 'Not enough reviews' : `${Math.round(value * 100)}%`;

/** One mark per reviewed case, so a small sample looks small. */
function Tally({ good, bad }: { good: number; bad: number }) {
  if (!good && !bad || good + bad > 60) return null;
  return <span className="tally" aria-hidden="true">{Array.from({ length: good + bad }, (_, i) => <i key={i} className={i < good ? '' : 'miss'} />)}</span>;
}

/** Every expected arrival in one bar. Words and counts sit beside each colour. */
function Outcomes({ arrivals }: { arrivals: Report['arrivals'] }) {
  const parts = ([['arrived', 'Arrived', arrivals.arrived], ['late', 'Arrived late', arrivals.arrived_late], ['missing', 'Did not arrive', arrivals.missing],
    ['unsure', 'Could not be checked', arrivals.unverifiable], ['pending', 'Still walking', arrivals.pending]] as const).filter(([, , count]) => count > 0);
  const total = parts.reduce((sum, [, , count]) => sum + count, 0);
  if (!total) return null;
  return <div className="outcomes"><h3>How {total} expected {total === 1 ? 'arrival' : 'arrivals'} turned out</h3>
    <div className="outcome-bar" aria-hidden="true">{parts.map(([kind, label, count]) => <i key={kind} className={`outcome-${kind}`} style={{ flexGrow: count }} title={`${label}: ${count}`} />)}</div>
    <ul>{parts.map(([kind, label, count]) => <li key={kind} className={`outcome-${kind}`}><b>{count}</b> {label}</li>)}</ul></div>;
}

function Figure({ label, value, note, tally }: { label: string; value: string | number; note: string; tally?: [number, number] }) {
  return <div className="figure"><span>{label}</span><strong className={typeof value === 'string' && value.length > 9 ? 'wordy' : ''}>{value}</strong>{tally && <Tally good={tally[0]} bad={tally[1]} />}<small>{note}</small></div>;
}

export function Results({ source, snapshot }: { source: DashboardSource; snapshot: Snapshot }) {
  const [report, setReport] = useState<Report | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [note, setNote] = useState('');
  const [logged, setLogged] = useState(false);
  const [saving, setSaving] = useState(false);
  const [unsaved, setUnsaved] = useState<string | null>(null);

  useEffect(() => {
    let current = true;
    let timer: ReturnType<typeof setTimeout>;
    const load = async () => {
      try {
        const value = await source.report();
        if (current) { setReport(value); setError(null); }
      } catch (reason) {
        if (current) setError(message(reason));
      }
      if (current) timer = setTimeout(load, 3_000);
    };
    void load();
    return () => { current = false; clearTimeout(timer); };
  }, [source, logged]);

  async function logMissed(event: React.FormEvent) {
    event.preventDefault();
    if (saving || logged) return;
    setSaving(true); setUnsaved(null);
    try {
      await source.logMissed(note);
      setNote(''); setLogged(true);
    } catch (reason) { setUnsaved(message(reason)); }
    finally { setSaving(false); }
  }

  if (!report) return <section className="panel waiting"><h2>{error ? 'Results are unavailable' : 'Loading results'}</h2>{error && <p>{error}</p>}</section>;
  const { score, totals, arrivals } = report;
  return <div className="results">
    {report.synthetic === true && <p className="notice">These numbers come from generated pictures. They are not evidence from real cameras.</p>}
    {report.synthetic === null && <p className="notice">Input type unknown. No track records have been classified yet.</p>}
    {error && <p className="notice" role="alert">Last report retained. {error}</p>}
    <Traffic report={report} count={snapshot.cameras.length} />
    <section className="panel"><header className="panel-head"><div><h2>Can the alerts be trusted?</h2><p>Based on what people found when they checked.</p></div>
      {source.reportUrl && <a className="button" href={source.reportUrl} download="orbit-edge-report.md"><Download size={16} /> Download report</a>}</header>
      <div className="figures">
        <Figure label="Alerts that were right" value={ratio(score.precision)} note={`${score.real} real, ${score.false_alarm} false`} tally={[score.real, score.false_alarm]} />
        <Figure label="Problems it caught" value={ratio(score.recall)} note={`${score.real} caught, ${score.missed} missed`} tally={[score.real, score.missed]} />
        <Figure label="Waiting for review" value={score.unreviewed} note="Review them on the Watch page" />
        <Figure label="Arrived as expected" value={arrivals.arrived} note={`${arrivals.unverifiable} could not be checked`} />
      </div>
      <Outcomes arrivals={arrivals} />
      <form className="missed" onSubmit={logMissed}><label htmlFor="missed-note">Did someone fail to arrive without an alert?</label>
        <div><input id="missed-note" value={note} maxLength={200} placeholder="What happened (optional)" onChange={(event) => { setNote(event.target.value); setLogged(false); }} />
          <button type="submit" disabled={saving || logged}>Record a missed case</button></div>{unsaved && <p className="notice" role="alert">Not recorded. {unsaved}</p>}{logged && <small role="status">Recorded. <button type="button" onClick={() => setLogged(false)}>Start another case</button></small>}</form>
    </section>
    <section className="panel"><header className="panel-head"><div><h2>How well did the edge do its job?</h2><p>Measured over {duration(report.duration_s)}.</p></div></header>
      <div className="figures">
        <Figure label="Camera to Head" value={report.delay_ms ? `${report.delay_ms.median} ms` : 'Not measured'} note={report.delay_ms ? `95% within ${report.delay_ms.p95} ms` : 'No live records yet'} />
        <Figure label="Camera woken early by" value={report.wake_lead_ms ? `${(report.wake_lead_ms.median / 1000).toFixed(1)} s` : 'Not measured'} note={report.wake_lead_ms ? `Middle value of ${report.wake_lead_ms.samples}` : 'No predicted arrivals yet'} />
        <Figure label="Pictures analysed on laptops" value={snapshot.camera_health.length && snapshot.camera_health.every(c => c.analysed !== null) ? totals.pictures_analysed.toLocaleString('en-GB') : 'Not measured'} note="Latest worker counters. No pictures sent to the Head." />
        <Figure label="Text sent to the Head" value={size(totals.text_bytes)} note={`${totals.records.toLocaleString('en-GB')} unique, ${totals.replayed} delayed, ${totals.duplicates} duplicates`} />
      </div>
      <div className="table-scroll"><table><caption>Laptops, middle value / 95th percentile</caption><thead><tr><th>Laptop</th><th>CPU</th><th>Detection time</th><th>Head delay</th><th>Times offline</th></tr></thead>
        <tbody>{report.nodes.map((node) => <tr key={node.node_id}><th scope="row">{node.node_id}</th><td>{cell(node.cpu_pct, '%')}</td><td>{cell(node.inference_ms, 'ms')}</td><td>{cell(node.rtt_ms, 'ms')}</td><td>{node.times_offline}</td></tr>)}</tbody></table></div>
      <div className="table-scroll"><table><caption>Cameras</caption><thead><tr><th>Camera</th><th>Input</th><th>Analysed</th><th>Skipped to stay live</th><th>Reconnects</th></tr></thead>
        <tbody>{snapshot.camera_health.map((camera) => <tr key={camera.camera_id}><th scope="row">{snapshot.site?.cameras.find((place) => place.camera_id === camera.camera_id)?.name ?? camera.camera_id}</th>
          <td>{camera.kind}</td><td>{camera.analysed ?? 'Not measured'}</td><td>{camera.frames_skipped}</td><td>{camera.reconnects}</td></tr>)}</tbody></table></div>
    </section>
  </div>;
}
