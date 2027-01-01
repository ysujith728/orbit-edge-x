import { ArrowUpRight, CheckCircle2, TriangleAlert } from 'lucide-react';
import type { Coverage } from './coverage';
import { percent } from './ui';

export function Overview({ data, workers }: { data: Coverage; workers: number }) {
  const indicators = [
    ['Verified feeds', data.live, data.rows.length],
    ['Active workers', data.active, workers],
    ['Routes with both feeds', data.ready, data.total],
    ['Head', data.head, null],
  ] as const;
  return <section className="overview" aria-label="Coverage summary">
    {indicators.map(([label, value, total]) => {
      const caution = total === null ? !value : !total || value !== total;
      return <div key={label} className={caution ? 'attention' : ''}>
        {caution ? <TriangleAlert size={18} aria-label="Needs attention" /> : <CheckCircle2 size={18} aria-hidden="true" />}
        <span>{label}</span>
        <strong>{total === null ? value ?? 'Unavailable' : total ? <>{value}<small> / {total}</small></> : 'None'}</strong>
      </div>;
    })}
  </section>;
}

export function CoveragePanel({ data, inspect }: { data: Coverage; inspect: (id: string) => void }) {
  const [first] = data.rows.filter(row => !row.verified);
  return <section className="panel coverage" aria-label="Edge paths">
    <header className="panel-head"><div><h2>Edge paths</h2>
      <p>Video reaches the worker. The Head receives metadata. Select a path to inspect its worker.</p></div>
      {first && <button className="button" onClick={() => document.getElementById('gap')?.focus()}>First gap: {first.name}</button>}
    </header>
    {data.rows.map(row => <button key={row.id} id={row === first ? 'gap' : undefined} className={'path-row' + (row.verified ? '' : ' gap')}
      aria-disabled={!row.node} onClick={() => row.node && inspect(row.node.node_id)}>
      <span>{row.verified ? <CheckCircle2 size={18} /> : <TriangleAlert size={18} />}
        <span><b>{row.name}</b><small>{row.id}</small></span></span>
      <span className={`wire wire-video${row.verified ? '' : ' wire-out'}`}><small>Stream</small>{row.fps === null ? 'Unavailable' : row.fps + ' FPS'}</span>
      <span className="stop"><b>{row.node?.node_id ?? 'No worker'}</b><small>CPU {percent(row.cpu)}</small>
        <span className="meter-track" aria-hidden="true">{row.cpu !== null && <i className={row.cpu >= 80 ? 'meter-fill hot' : 'meter-fill'} style={{ width: `${row.cpu}%` }} />}</span></span>
      <span className={`wire wire-text${row.rtt === null ? ' wire-out' : ''}`}><small>Head RTT</small>{row.rtt === null ? 'Unavailable' : row.rtt + ' ms'}</span>
      <span className="stop stop-head"><b>{data.head ?? 'No Head'}</b><small>Head</small></span>
      <span className="finding"><b>{row.reason ?? 'Feed verified'}</b><small>{row.areas.join(', ') || 'No mapped route'}</small></span>
      {row.node && <ArrowUpRight size={18} aria-hidden="true" />}
    </button>)}
    {!data.rows.length && <p className="empty">No feeds configured or registered.</p>}
  </section>;
}
