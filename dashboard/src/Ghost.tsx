import { type GhostFigure, type GhostFrame } from './contracts';

/** COCO body points: 0 nose, 3-4 ears, 5-6 shoulders, 7-8 elbows, 9-10 wrists, 11-12 hips, 13-14 knees, 15-16 ankles. */
const LIMBS = [[5, 7, 9], [6, 8, 10], [11, 13, 15], [12, 14, 16]];
const cloth: Record<string, string> = {
  red: '#ff8a7d', orange: '#ffb066', yellow: '#ffdf70', green: '#7fe09a', blue: '#8fb8ff', purple: '#c9a8ff', pink: '#ffa8d0',
  white: '#f4f8f6', grey: '#b9c7c2', black: '#93a5a0', brown: '#d3a98a',
};
type Spot = { x: number; y: number };

/** Figure parts in drawing units, where the picture is 100 high. Parts with a hidden end are left out. */
export function parts(figure: GhostFigure, aspect: number) {
  const at = (i: number): Spot | null => {
    const point = figure.points[i];
    return point && { x: point[0] * aspect * 100, y: point[1] * 100 };
  };
  const draw = (spots: (Spot | null)[]) => {
    const known = spots.filter((spot) => spot !== null);
    return known.length < 2 ? null : `M${known.map((spot) => `${spot.x.toFixed(1)} ${spot.y.toFixed(1)}`).join('L')}`;
  };
  // Stop a limb at its first hidden joint, so a hidden elbow never joins shoulder to wrist.
  const limbs = LIMBS.map((limb) => {
    const spots = limb.map(at);
    const hidden = spots.indexOf(null);
    return draw(hidden < 0 ? spots : spots.slice(0, hidden));
  });
  const [left, right, hipLeft, hipRight] = [at(5), at(6), at(11), at(12)];
  const torso = left && right && hipLeft && hipRight ? `${draw([left, right, hipRight, hipLeft])}Z` : draw([left, right]);
  const face = [0, 3, 4].map(at).filter((spot) => spot !== null);
  const width = left && right ? Math.hypot(left.x - right.x, left.y - right.y) : 0;
  const body = left && hipLeft ? Math.hypot(left.x - hipLeft.x, left.y - hipLeft.y) : 0;
  const head = face.length ? {
    x: face.reduce((sum, spot) => sum + spot.x, 0) / face.length, y: face.reduce((sum, spot) => sum + spot.y, 0) / face.length,
    r: Math.max(1.6, width * 0.32, body * 0.2),
  } : null;
  return { limbs, torso, head, neck: head && left && right ? draw([head, { x: (left.x + right.x) / 2, y: (left.y + right.y) / 2 }]) : null };
}

/** "a1b2c3-t000003" is exact but long. People on screen need only the number. */
export const shortId = (id: string) => /(\d+)$/.exec(id)?.[1].replace(/^0+(?=\d)/, '') ?? id;

export function Ghost({ frame, alt }: { frame: GhostFrame | null; alt: string }) {
  if (!frame) return <div className="frame ghost"><span className="frame-wait">Opening</span></div>;
  const width = frame.aspect * 100;
  const letters = 4.6 * Math.min(1, frame.aspect);
  const moving = (d: string) => ({ d: `path("${d}")` }) as React.CSSProperties;
  return <div className="frame ghost">
    <svg viewBox={`0 0 ${width} 100`} fontSize={letters} role="img" aria-label={`${alt}. ${frame.figures.length} ${frame.figures.length === 1 ? 'person' : 'people'}`}>
      {frame.outlines.map((item) => <g key={`o${item.track_id}`} className="ghost-thing">
        <rect x={item.edges[0] * width} y={item.edges[1] * 100} width={(item.edges[2] - item.edges[0]) * width} height={(item.edges[3] - item.edges[1]) * 100} rx="1.5" />
        <text x={item.edges[0] * width + 1.5} y={item.edges[1] * 100 + letters + 0.6}>{item.label}</text></g>)}
      {frame.figures.map((figure, i) => {
        const { limbs, torso, head, neck } = parts(figure, frame.aspect);
        return <g key={figure.track_id ?? `new-${i}`} className="ghost-body" style={{ color: cloth[figure.colour ?? ''] ?? '#66e6d4', strokeWidth: head ? Math.max(0.9, head.r * 0.5) : 1.6 }}>
          {torso && <path className="ghost-torso" d={torso} style={moving(torso)} />}
          {[neck, ...limbs].map((d, part) => d && <path key={part} d={d} style={moving(d)} />)}
          {head && <><circle r={head.r} style={{ transform: `translate(${head.x}px, ${head.y}px)` }} />
            {figure.track_id && <text style={{ transform: `translate(${head.x}px, ${head.y - head.r - 2}px)` }} textAnchor="middle">{shortId(figure.track_id)}</text>}</>}
        </g>;
      })}
    </svg>
    {!frame.figures.length && !frame.outlines.length && <span className="ghost-empty">Nobody in view</span>}
    {frame.synthetic && <small className="generated">Generated movement</small>}
  </div>;
}
