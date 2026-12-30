import { type Delta, type Snapshot, parseDelta, parseSnapshot } from './contracts';

export interface StreamHandlers {
  open: () => void;
  delta: (delta: Delta) => void;
  close: () => void;
  error: (message: string) => void;
}

export interface DashboardSource {
  snapshot(signal: AbortSignal): Promise<Snapshot>;
  stream(handlers: StreamHandlers): () => void;
}

export function liveSource(baseUrl: string): DashboardSource {
  const base = new URL(baseUrl);
  if (!['http:', 'https:'].includes(base.protocol) || base.username || base.password ||
      base.pathname !== '/' || base.search || base.hash) {
    throw new Error('Enter an HTTP(S) API origin without credentials');
  }
  return {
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
