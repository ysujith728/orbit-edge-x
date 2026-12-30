import { ArrowUpRight, Camera, CheckCircle2, Cpu, Network, Route, TriangleAlert } from 'lucide-react';
import type { Coverage } from './coverage';
import { percent } from './ui';

export function Overview({ data, workers }: { data: Coverage; workers: number }) {
  const indicators = [
    [Camera, 'Verified feeds', data.live, data.rows.length],
    [Cpu, 'Active workers', data.active, workers],
    [Route, 'Routes with both feeds', data.ready, data.total],
    [Network, 'Head', data.head, null],
  ] as const;
  return <section className="overview panel" aria-label="Coverage summary">
    {indicators.map(([Icon, label, value, total]) => {
      const caution = total === null ? !value : !total || value !== total;
      return <div key={label} className={caution ? 'attention' : ''}>
        <Icon size={19} aria-hidden="true" /><div><span>{label}</span>
          <strong>{total === null ? value ?? 'Unavailable' : total ? <>{value}<small> / {total}</small></> : 'None'}</strong>
        </div></div>;
    })}
  </section>;
}

export function CoveragePanel({ data, inspect }: { data: Coverage; inspect: (id: string) => void }) {
  const [first] = data.rows.filter(row => !row.verified);
  return <section className="panel coverage" aria-label="Edge paths">
    <header className="panel-head"><div><h2>Edge paths</h2>
      <p>Video reaches the worker. The Head receives metadata. Select a path to inspect its worker.</p></div>
      {first && <button className="button" onClick={() => document.getElementById('gap')?.focus()}>First gap · {first.name}</button>}
    </header>
    {data.rows.map(row => <button key={row.id} id={row === first ? 'gap' : undefined} className={'path-row' + (row.verified ? '' : ' gap')}
      aria-disabled={!row.node} onClick={() => row.node && inspect(row.node.node_id)}>
      <span>{row.verified ? <CheckCircle2 size={18} /> : <TriangleAlert size={18} />}
        <span><b>{row.name}</b><small>{row.id}</small></span></span>
      <span><small>Stream</small>{row.fps === null ? 'Unavailable' : row.fps + ' FPS'}</span>
      <span><small>{row.node?.node_id ?? 'No worker'}</small>CPU {percent(row.cpu)}</span>
      <span><small>Head RTT</small>{row.rtt === null ? 'Unavailable' : row.rtt + ' ms'}</span>
      <span><b>{row.reason ?? 'Feed verified'}</b><small>{row.areas.join(' · ') || 'No mapped route'}</small></span>
      {row.node && <ArrowUpRight size={18} aria-hidden="true" />}
    </button>)}
    {!data.rows.length && <p className="empty">No feeds configured or registered.</p>}
  </section>;
}
