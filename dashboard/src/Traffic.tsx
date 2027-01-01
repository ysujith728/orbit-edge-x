import { useState } from 'react';
import type { Report } from './contracts';
import { duration, size } from './format';

/** Decimal megabits. The central video rate is a scenario, never a wire measurement. */
export function traffic(report: Report, streams: number, mbps: number) {
  if (!report.duration_s || !Number.isInteger(streams) || streams < 1 || streams > 64 ||
      !Number.isFinite(mbps) || mbps < 0.25 || mbps > 10) return null;
  const bytes = report.totals.text_bytes;
  const video = streams * mbps * 1_000_000 * report.duration_s / 8;
  return { video, bytes, kbps: bytes * 8 / report.duration_s / 1_000, share: bytes * 100 / video };
}

export function Traffic({ report, count }: { report: Report; count: number }) {
  const [rate, setRate] = useState(2);
  const [streams, setStreams] = useState(Math.max(1, Math.min(64, count)));
  const result = traffic(report, streams, rate);
  const opened = report.totals.video_bytes;
  const max = result && Math.max(result.video, result.bytes, opened ?? 0);
  const bar = (label: string, bytes: number) => <div className="comparison">
    <span>{label}</span><b>{size(bytes)}</b>
    <div><i style={{ width: max ? bytes * 100 / max + '%' : 0, minWidth: bytes ? 1 : 0 }} /></div>
  </div>;
  return <section className="panel traffic">
    <header className="panel-head"><div><h2>What crosses the network?</h2>
      <p>Compare the Head’s incoming metadata with continuous video over the same {duration(report.duration_s)}.</p></div>
      <span className="tag">Scenario model</span></header>
    <div className="traffic-body">
      <div><label>Continuous streams
        <select value={streams} onChange={e => setStreams(Number(e.target.value))}>
          {Array.from({ length: 64 }, (_, i) => <option key={i}>{i + 1}</option>)}
        </select></label>
        <label htmlFor="rate">Video per stream <b>{rate} Mbps</b></label>
        <input id="rate" type="range" min="0.25" max="10" step="0.25" value={rate} onChange={e => setRate(Number(e.target.value))} />
        <small>Adjust the model locally. Camera settings stay unchanged.</small>
      </div>
      {result ? <div>
        {bar('Video to one server (modelled)', result.video)}
        {opened !== null && bar('Video and ghost views opened (counted)', opened)}
        {bar('Metadata to the Head (counted)', result.bytes)}
        <p aria-live="polite">Metadata averaged <b>{result.kbps.toFixed(2)} kbps</b>, {result.share > 0 && result.share < .01 ? '<0.01' : result.share.toFixed(2)}% of modelled video bytes.</p>
      </div> : <p>Waiting for a nonzero run duration.</p>}
    </div>
    <p>Payload only. The counter covers stream updates and track request bodies. Phone-to-worker video, protocol overhead and other traffic are excluded. Measure interface bytes separately.</p>
  </section>;
}
