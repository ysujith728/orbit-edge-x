import { useEffect, useRef, useState } from 'react';
import { Pause, Play, X } from 'lucide-react';
import { clock, message, size } from './format';
import { Ghost } from './Ghost';
import { type DashboardSource, type Feed, type Picture, type Reel } from './source';

const LIVE_GAP_MS = 150;
const RETRY_MS = 2_500;
const RATE_MS = 4_000;
const wait = (ms: number) => new Promise((done) => setTimeout(done, ms));

/** One picture with the laptop's own detections drawn on top. */
export function Frame({ picture, track, alt }: { picture: Picture | null; track?: string; alt: string }) {
  return <div className="frame">
    {picture ? <>
      <div className="frame-fit"><img src={picture.src} alt={alt} />
        {picture.boxes.map((box) => <span key={box.track_id} className={`box${(track ? box.track_id !== track : box.label !== 'person') ? ' box-other' : ''}`}
          style={{ left: `${box.edges[0] * 100}%`, top: `${box.edges[1] * 100}%`, width: `${(box.edges[2] - box.edges[0]) * 100}%`, height: `${(box.edges[3] - box.edges[1]) * 100}%` }}>
          <b>{[box.colour, box.label].filter(Boolean).join(' ')}</b></span>)}</div>
      {picture.synthetic && <small className="generated">Generated picture</small>}
    </> : <span className="frame-wait">Opening</span>}
  </div>;
}

/** The single picture closest to the middle of a sighting. */
export function Still({ source, camera, at, track, alt }: { source: DashboardSource; camera: string; at: number; track?: string; alt: string }) {
  const [picture, setPicture] = useState<Picture | null>(null);
  const [gone, setGone] = useState(false);
  useEffect(() => {
    let current = true;
    let shown: Picture | null = null;
    setPicture(null); setGone(false);
    source.clip(camera, at - 3_000, at + 3_000).then(async (reel) => {
      if (!reel.at_ms.length) throw new Error('no picture');
      shown = await reel.picture(at);
      if (current) setPicture(shown); else shown.release();
    }).catch(() => { if (current) setGone(true); });
    return () => { current = false; shown?.release(); };
  }, [source, camera, at]);
  return gone ? <div className="frame"><span className="frame-wait">No picture kept</span></div> : <Frame picture={picture} track={track} alt={alt} />;
}

export function ClipPlayer({ source, camera, since, until, track, alt }: {
  source: DashboardSource; camera: string; since: number; until: number; track?: string; alt: string;
}) {
  const [reel, setReel] = useState<Reel | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [index, setIndex] = useState(0);
  const [picture, setPicture] = useState<Picture | null>(null);
  const [playing, setPlaying] = useState(!window.matchMedia('(prefers-reduced-motion: reduce)').matches);
  const loaded = useRef(new Map<number, Picture>());

  useEffect(() => {
    let current = true;
    setReel(null); setError(null); setIndex(0); setPicture(null);
    source.clip(camera, since, until).then((value) => { if (current) setReel(value); }, (reason) => { if (current) setError(message(reason)); });
    const pictures = loaded.current;
    return () => { current = false; pictures.forEach((item) => item.release()); pictures.clear(); };
  }, [source, camera, since, until]);

  useEffect(() => {
    if (!reel?.at_ms.length) return;
    let current = true;
    const at = reel.at_ms[index];
    const load = async (time: number) => {
      const known = loaded.current.get(time);
      if (known) return known;
      const fresh = await reel.picture(time);
      if (!current) { fresh.release(); return fresh; }
      loaded.current.set(time, fresh);
      return fresh;
    };
    (async () => {
      const started = performance.now();
      const shown = await load(at);
      if (!current) return;
      setPicture(shown);
      if (!playing) return;
      if (index >= reel.at_ms.length - 1) { setPlaying(false); return; }
      const next = reel.at_ms[index + 1];
      await load(next);
      // Keep the walker's real pace, but do not sit through long empty gaps.
      await wait(Math.max(0, Math.min(700, next - at) - (performance.now() - started)));
      if (current) setIndex(index + 1);
    })().catch((reason) => { if (current) { setError(message(reason)); setPlaying(false); } });
    return () => { current = false; };
  }, [reel, index, playing]);

  if (error) return <div className="frame"><span className="frame-wait" role="alert">{error}</span></div>;
  if (reel && !reel.at_ms.length) return <div className="frame"><span className="frame-wait">This clip is gone. Laptops keep pictures for {Math.round(reel.keep_ms / 60_000)} minutes.</span></div>;
  const last = reel ? reel.at_ms.length - 1 : 0;
  return <div className="clip">
    <Frame picture={picture} track={track} alt={alt} />
    <div className="clip-controls">
      <button className="icon" aria-label={playing ? 'Pause clip' : 'Play clip'} disabled={!reel}
        onClick={() => { if (!playing && index >= last) setIndex(0); setPlaying(!playing); }}>{playing ? <Pause size={18} /> : <Play size={18} />}</button>
      <input type="range" aria-label="Clip position" min={0} max={last} value={index} disabled={!reel}
        onChange={(event) => { setPlaying(false); setIndex(Number(event.target.value)); }} />
      <time>{reel ? clock(reel.at_ms[index]) : ''}</time>
    </div>
  </div>;
}

/** Updates travel only while this is on screen and the tab is visible. */
function useFeed<T>(open: () => Promise<Feed<T>>, drop: (value: T) => void, key: unknown[]) {
  const [value, setValue] = useState<T | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [rate, setRate] = useState<number | null>(null);
  useEffect(() => {
    let current = true;
    let shown: T | null = null;
    const sent: { at: number; bytes: number }[] = [];
    const began = Date.now();
    setValue(null); setError(null); setRate(null);
    (async () => {
      let next: Feed<T> | null = null;
      while (current) {
        if (document.hidden) { await wait(500); continue; }
        try {
          next ??= await open();
          const update = await next();
          if (!current) { if (update) drop(update.value); return; }
          const now = Date.now();
          if (update) {
            const old = shown;
            shown = update.value;
            setValue(update.value); setError(null);
            if (old) setTimeout(() => drop(old), 500);
            sent.push({ at: now, bytes: update.bytes });
          }
          while (sent.length && now - sent[0].at > RATE_MS) sent.shift();
          if (now - began > 1_500) setRate(sent.reduce((sum, item) => sum + item.bytes, 0) / (Math.min(RATE_MS, now - began) / 1_000));
          await wait(LIVE_GAP_MS);
        } catch (reason) {
          next = null;
          if (current) { setValue(null); setRate(null); setError(message(reason)); }
          await wait(RETRY_MS);
        }
      }
    })();
    return () => { current = false; if (shown) drop(shown); };
  }, key);
  return { value, error, rate };
}

function LiveNote({ rate, what }: { rate: number | null; what: string }) {
  return <p className="live-rate">{rate === null ? 'Measuring' : <><b>{size(Math.round(rate))}</b> a second of {what}</>}</p>;
}

const Trouble = ({ text }: { text: string }) => <div className="frame"><span className="frame-wait" role="alert">{text}. Trying again.</span></div>;

export function LiveView({ source, camera, alt }: { source: DashboardSource; camera: string; alt: string }) {
  const { value, error, rate } = useFeed(() => source.live(camera), (picture) => picture.release(), [source, camera]);
  return error ? <Trouble text={error} /> : <><Frame picture={value} alt={alt} /><LiveNote rate={rate} what="real video" /></>;
}

/** Movement without a picture. The laptop sends body points and this draws them. */
export function GhostView({ source, camera, alt }: { source: DashboardSource; camera: string; alt: string }) {
  const { value, error, rate } = useFeed(() => source.ghost(camera), () => undefined, [source, camera]);
  return error ? <Trouble text={error} /> : <><Ghost frame={value} alt={alt} /><LiveNote rate={rate} what="body points, no picture" /></>;
}

export function Viewing({ title, onClose, children }: { title: string; onClose: () => void; children: React.ReactNode }) {
  const dialog = useRef<HTMLDialogElement>(null);
  useEffect(() => { dialog.current?.showModal(); }, []);
  return <dialog ref={dialog} className="viewing" aria-label={title} onClose={onClose}
    onClick={(event) => { if (event.target === dialog.current) dialog.current.close(); }}>
    <div className="viewing-body"><header><h2>{title}</h2><button className="icon" aria-label="Close" onClick={() => dialog.current?.close()}><X size={20} /></button></header>{children}</div>
  </dialog>;
}
