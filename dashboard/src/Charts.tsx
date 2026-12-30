import { useState } from 'react';
import { type HistoryRow } from './contracts';
import { clock } from './format';

const WIDTH = 440;
const HEIGHT = 150;
const LEFT = 40;
const TOP = 10;
const BOTTOM = 22;
export const AHEAD_MS = 5_000;

type Point = { at: number; value: number | null };

/** Missing readings break the line. They are never drawn as zero. */
export function linePath(points: Point[], x: (at: number) => number, y: (value: number) => number): string {
  let drawing = false;
  return points.map(({ at, value }) => {
    if (value === null) { drawing = false; return ''; }
    const step = `${drawing ? 'L' : 'M'}${x(at).toFixed(1)} ${y(value).toFixed(1)}`;
    drawing = true;
    return step;
  }).join('');
}

export function CpuChart({ rows, name }: { rows: HistoryRow[]; name: string }) {
  const [hover, setHover] = useState<number | null>(null);
  if (rows.length < 2) return <div className="empty">Collecting CPU readings.</div>;
  const start = rows[0].at_ms;
  const end = rows.at(-1)!.at_ms + AHEAD_MS;
  const x = (at: number) => LEFT + ((at - start) / (end - start)) * (WIDTH - LEFT - 8);
  const y = (value: number) => TOP + (1 - value / 100) * (HEIGHT - TOP - BOTTOM);
  const index = hover === null ? null : Math.min(hover, rows.length - 1);
  const row = index === null ? null : rows[index];
  const show = (value: number | null) => value === null ? 'Unavailable' : `${Math.round(value)}%`;

  function move(event: React.PointerEvent<SVGSVGElement>) {
    const box = event.currentTarget.getBoundingClientRect();
    const at = start + (((event.clientX - box.left) / box.width) * WIDTH - LEFT) / (WIDTH - LEFT - 8) * (end - start);
    setHover(rows.reduce((best, item, i) => Math.abs(item.at_ms - at) < Math.abs(rows[best].at_ms - at) ? i : best, 0));
  }

  return <figure className="chart">
    <figcaption><strong>CPU over the last {Math.max(1, Math.round((end - start) / 60_000))} min</strong>
      <span className="key key-measured">Measured</span><span className="key key-forecast">Forecast, 5 s ahead</span></figcaption>
    <div className="chart-plot">
      <svg viewBox={`0 0 ${WIDTH} ${HEIGHT}`} role="img" tabIndex={0}
        aria-label={`${name} CPU, now ${show(rows.at(-1)!.cpu_pct)}, forecast ${show(rows.at(-1)!.forecast_pct)}`}
        onPointerMove={move} onPointerLeave={() => setHover(null)} onBlur={() => setHover(null)}
        onKeyDown={(event) => {
          if (event.key !== 'ArrowLeft' && event.key !== 'ArrowRight') return;
          event.preventDefault();
          const from = index ?? rows.length - 1;
          setHover(Math.max(0, Math.min(rows.length - 1, from + (event.key === 'ArrowLeft' ? -1 : 1))));
        }}>
        {[0, 50, 100].map((tick) => <g key={tick}><line className="grid" x1={LEFT} x2={WIDTH - 8} y1={y(tick)} y2={y(tick)} />
          <text x={LEFT - 6} y={y(tick) + 4} textAnchor="end">{tick}%</text></g>)}
        <text x={LEFT} y={HEIGHT - 5}>{clock(start)}</text><text x={WIDTH - 8} y={HEIGHT - 5} textAnchor="end">{clock(end)}</text>
        <path className="line-forecast" d={linePath(rows.map((item) => ({ at: item.at_ms + AHEAD_MS, value: item.forecast_pct })), x, y)} />
        <path className="line-measured" d={linePath(rows.map((item) => ({ at: item.at_ms, value: item.cpu_pct })), x, y)} />
        {row && <><line className="crosshair" x1={x(row.at_ms)} x2={x(row.at_ms)} y1={TOP} y2={HEIGHT - BOTTOM} />
          {row.cpu_pct !== null && <circle className="dot" cx={x(row.at_ms)} cy={y(row.cpu_pct)} r="4.5" />}</>}
      </svg>
      {row && <div className={`tip ${x(row.at_ms) > WIDTH / 2 ? 'tip-left' : ''}`} style={{ left: `${(x(row.at_ms) / WIDTH) * 100}%` }}>
        <span>{clock(row.at_ms)}</span><b>{show(row.cpu_pct)}</b> measured<br /><b>{show(row.forecast_pct)}</b> forecast for 5 s later</div>}
    </div>
    <details><summary>Show readings as a table</summary><div className="table-scroll"><table><thead><tr><th>Time</th><th>CPU</th><th>Forecast</th></tr></thead>
      <tbody>{rows.slice(-20).reverse().map((item) => <tr key={item.at_ms}><td>{clock(item.at_ms)}</td><td>{show(item.cpu_pct)}</td><td>{show(item.forecast_pct)}</td></tr>)}</tbody></table></div></details>
  </figure>;
}
