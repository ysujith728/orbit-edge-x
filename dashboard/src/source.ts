import {
  type Delta, type History, type Report, type SearchAnswer, type Snapshot, type Verdict, type WhatIfAnswer,
  parseDelta, parseHistory, parseReport, parseSearch, parseSnapshot, parseWhatIf,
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

export interface DashboardSource extends StateSource {
  ask(question: string): Promise<SearchAnswer>;
  whatIf(node: string): Promise<WhatIfAnswer>;
  history(): Promise<History>;
  report(): Promise<Report>;
  /** Address of the same report as a document, or null for sample data. */
  reportUrl: string | null;
  review(alertId: string, verdict: Verdict, note: string): Promise<void>;
  logMissed(note: string): Promise<void>;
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
  return {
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
