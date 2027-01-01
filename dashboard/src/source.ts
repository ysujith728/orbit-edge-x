import {
  type Box, type ClipIndex, type ClipLink, type Delta, type GhostFrame, type History, type Report, type SearchAnswer, type Snapshot, type Verdict, type WhatIfAnswer,
  parseBoxes, parseClipIndex, parseClipLink, parseDelta, parseGhost, parseHistory, parseReport, parseSearch, parseSnapshot, parseWhatIf,
} from './contracts';

export interface StreamHandlers {
  open: () => void;
  delta: (delta: Delta) => void;
  close: () => void;
  error: (message: string) => void;
}

/** What the live connection needs; operator questions are separate. */
export interface StateSource {
  snapshot(signal: AbortSignal): Promise<Snapshot>;
  stream(handlers: StreamHandlers): () => void;
}

export interface Picture { src: string; at_ms: number; boxes: Box[]; synthetic: boolean; release: () => void }
export interface Reel extends ClipIndex { picture(at: number): Promise<Picture> }

/** `bytes` is what the laptop sent for this update. */
export type Feed<T> = () => Promise<{ value: T; bytes: number } | null>;

export interface DashboardSource extends StateSource {
  ask(question: string): Promise<SearchAnswer>;
  whatIf(node: string): Promise<WhatIfAnswer>;
  history(): Promise<History>;
  report(): Promise<Report>;
  /** Address of the same report as a document, or null for sample data. */
  reportUrl: string | null;
  review(alertId: string, verdict: Verdict, note: string): Promise<void>;
  logMissed(note: string): Promise<void>;
  /** Kept pictures of one camera, sent straight from its laptop. At most one minute. */
  clip(camera: string, since: number, until: number): Promise<Reel>;
  /** Each returns a function that fetches what is newest, or null when nothing has changed. */
  live(camera: string): Promise<Feed<Picture>>;
  ghost(camera: string): Promise<Feed<GhostFrame>>;
}

export function liveSource(baseUrl: string): DashboardSource {
  const base = new URL(baseUrl);
  if (!['http:', 'https:'].includes(base.protocol) || base.username || base.password ||
      base.pathname !== '/' || base.search || base.hash) {
    throw new Error('Enter an HTTP(S) API origin without credentials');
  }
  async function question(path: string, name?: string, value = ''): Promise<unknown> {
    const url = new URL(path, base);
    if (name) url.searchParams.set(name, value);
    return result(await fetch(url, { credentials: 'include', cache: 'no-store' }));
  }
  async function act(path: string, body: object): Promise<void> {
    await result(await fetch(new URL(path, base), {
      method: 'POST', credentials: 'include', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify(body),
    }));
  }
  async function result(reply: Response): Promise<unknown> {
    if (!reply.ok) throw new Error((await reply.text()).slice(0, 200) || `Request failed (${reply.status})`);
    return reply.json();
  }
  async function link(camera: string, window: { live: 'video' | 'ghost' } | { since: string; until: string }): Promise<ClipLink> {
    const url = new URL('/v1/clips/link', base);
    url.search = new URLSearchParams({ camera, ...window }).toString();
    return parseClipLink(await result(await fetch(url, { credentials: 'include', cache: 'no-store' })));
  }
  /** Ask the laptop itself. Its address came from the Head and the link is already signed. */
  async function fromLaptop(url: string, node: string): Promise<Response> {
    const reply = await fetch(url, { credentials: 'omit', cache: 'no-store', signal: AbortSignal.timeout(5_000) })
      .catch(() => { throw new Error(`No video from ${node}. Check that it is on this network and video is turned on`); });
    if (reply.status === 404) throw new Error('No picture from this camera right now');
    if (reply.status === 501) throw new Error(`Ghost view is off on ${node}. It needs the pose model`);
    if (!reply.ok) throw new Error(`${node} refused the picture (${reply.status})`);
    return reply;
  }
  async function picture(url: string, node: string): Promise<Picture> {
    return show(await fromLaptop(url, node));
  }
  async function show(reply: Response): Promise<Picture> {
    const boxes = parseBoxes(JSON.parse(reply.headers.get('X-Orbit-Boxes') ?? '[]'));
    const src = URL.createObjectURL(await reply.blob());
    return {
      src, boxes, at_ms: Number(reply.headers.get('X-Orbit-At')), synthetic: reply.headers.get('X-Orbit-Synthetic') === 'true',
      release: () => URL.revokeObjectURL(src),
    };
  }
  /** Renews its link while somebody watches, and asks only for what is newer than the last update. */
  async function feed<T extends { at_ms: number }>(camera: string, live: 'video' | 'ghost', read: (reply: Response) => Promise<T>): Promise<Feed<T>> {
    let open = await link(camera, { live });
    let renewAt = Date.now() + 40_000;
    let after = 0;
    return async () => {
      if (Date.now() > renewAt) { open = await link(camera, { live }); renewAt = Date.now() + 40_000; }
      const reply = await fromLaptop(`${live === 'ghost' ? open.ghost_url : open.picture_url}&after=${after}`, open.node_id);
      if (reply.status === 204) return null;
      const bytes = (await reply.clone().arrayBuffer()).byteLength;
      const value = await read(reply);
      after = value.at_ms;
      return { value, bytes };
    };
  }
  return {
    live: (camera) => feed(camera, 'video', show),
    ghost: (camera) => feed(camera, 'ghost', async (reply) => parseGhost(await reply.json())),
    async clip(camera, since, until) {
      const open = await link(camera, { since: String(Math.max(0, Math.floor(since))), until: String(Math.ceil(until)) });
      const index = parseClipIndex(await (await fromLaptop(open.index_url!, open.node_id)).json());
      return { ...index, picture: (at) => picture(`${open.picture_url}&at=${at}`, open.node_id) };
    },
    async ask(text) { return parseSearch(await question('/v1/ask', 'q', text)); },
    async history() { return parseHistory(await question('/v1/history')); },
    async report() { return parseReport(await question('/v1/report')); },
    reportUrl: new URL('/v1/report?format=markdown', base).href,
    async review(id, verdict, note) { await act(`/v1/alerts/${encodeURIComponent(id)}/review`, { verdict, note }); },
    async logMissed(note) { await act('/v1/alerts/missed', { note }); },
    async whatIf(node) { return parseWhatIf(await question('/v1/what-if', 'node', node)); },
    async snapshot(signal) {
      const reply = await fetch(new URL('/v1/snapshot', base), {
        credentials: 'include', signal, cache: 'no-store',
      });
      if (!reply.ok) throw new Error(`Snapshot request failed (${reply.status})`);
      return parseSnapshot(await reply.json());
    },
    stream(handlers) {
      const url = new URL('/v1/events/live', base);
      url.protocol = base.protocol === 'https:' ? 'wss:' : 'ws:';
      const socket = new WebSocket(url);
      socket.onopen = handlers.open;
      socket.onmessage = (message) => {
        try {
          handlers.delta(parseDelta(JSON.parse(String(message.data))));
        } catch {
          handlers.error('Invalid event received');
        }
      };
      socket.onclose = handlers.close;
      socket.onerror = () => handlers.error('Live event stream unavailable');
      return () => {
        socket.onopen = socket.onmessage = socket.onclose = socket.onerror = null;
        socket.close();
      };
    },
  };
}
