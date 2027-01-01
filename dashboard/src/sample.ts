import { type Box, type GhostFrame } from './contracts';
import { type Picture } from './source';

const cloth: Record<string, string> = { red: '#c8372d', blue: '#2b62c4', green: '#2e8b57', grey: '#8a9591' };

/** A drawn scene for sample mode. No camera or person is involved. */
export function samplePicture(camera: string, at: number, progress: number, colour: string): Picture {
  const number = Number(camera.replace(/\D/g, '')) || 1;
  const x = 30 + Math.max(0, Math.min(1, progress)) * 240;
  const step = Math.sin(at / 130) * 9;
  const hue = (number * 47) % 360;
  const svg = `<svg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 320 180'><rect width='320' height='180' fill='hsl(${hue} 18% 74%)'/>
<path d='M0 118H320V180H0Z' fill='hsl(${hue} 12% 58%)'/><path d='M${40 + number * 22} 30h52v88h-52z' fill='hsl(${hue} 20% 46%)'/><path d='M190 52h86v34h-86z' fill='hsl(${hue} 30% 86%)'/>
<g stroke-linecap='round' stroke='#26302d' stroke-width='8'><path d='M${x} 122L${x - step} 156M${x} 122L${x + step} 156'/></g>
<rect x='${x - 12}' y='80' width='24' height='46' rx='9' fill='${cloth[colour] ?? cloth.grey}'/><rect x='${x - 20}' y='84' width='12' height='24' rx='4' fill='${cloth.red}' stroke='#26302d'/><circle cx='${x}' cy='67' r='10' fill='#7d5a44'/></svg>`;
  const boxes: Box[] = [
    { track_id: `${colour}-person`, label: 'person', colour, edges: [(x - 22) / 320, 53 / 180, (x + 19) / 320, 161 / 180] },
    { track_id: 'red-backpack', label: 'backpack', colour: 'red', edges: [(x - 21) / 320, 83 / 180, (x - 7) / 320, 109 / 180] },
  ];
  return { src: `data:image/svg+xml,${encodeURIComponent(svg)}`, at_ms: at, boxes, synthetic: true, release: () => undefined };
}

/** The same invented walker as body points. */
export function sampleGhost(at: number, progress: number, colour: string, track: string): GhostFrame {
  const x = (30 + progress * 240) / 320;
  const swing = Math.sin(at / 130);
  const spot = (dx: number, y: number): [number, number] => [Math.max(0, Math.min(1, x + dx)), y];
  return {
    at_ms: at, aspect: 16 / 9, synthetic: true, outlines: [],
    figures: [{ track_id: track, colour, points: [
      spot(0, 0.36), spot(-0.008, 0.35), spot(0.008, 0.35), spot(-0.016, 0.36), spot(0.016, 0.36),
      spot(-0.035, 0.46), spot(0.035, 0.46), spot(-0.045 - swing * 0.02, 0.57), spot(0.045 + swing * 0.02, 0.57),
      spot(-0.045 - swing * 0.045, 0.67), spot(0.045 - swing * 0.045, 0.67), spot(-0.022, 0.68), spot(0.022, 0.68),
      spot(-0.022 + swing * 0.03, 0.8), spot(0.022 - swing * 0.03, 0.8), spot(-0.022 + swing * 0.05, 0.92), spot(0.022 - swing * 0.05, 0.92),
    ] }],
  };
}
