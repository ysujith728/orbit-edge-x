import { type Connection, type Delta, type Snapshot } from './contracts';
import { applyDelta, SequenceGap } from './state';
import { type DashboardSource } from './source';

export interface MonitorState {
  connection: Connection;
  snapshot: Snapshot | null;
  message: string | null;
}

const MAX_BUFFER = 256;
const RETRY_DELAY_MS = 1_000;

/** Socket opens first; buffer until its matching snapshot is available. */
export function monitor(source: DashboardSource, publish: (state: MonitorState) => void): () => void {
  let state: MonitorState = { connection: 'connecting', snapshot: null, message: null };
  let stopped = false;
  let generation = 0;
  let buffer: Delta[] = [];
  let buffering = true;
  let disconnect: (() => void) | undefined;
  let request: AbortController | undefined;
  let retry: ReturnType<typeof setTimeout> | undefined;
  let deadline: ReturnType<typeof setTimeout> | undefined;

  function update(patch: Partial<MonitorState>) {
    if (stopped) return;
    state = { ...state, ...patch };
    publish(state);
  }

  function clearSession() {
    generation++;
    request?.abort();
    disconnect?.();
    request = undefined;
    disconnect = undefined;
    clearTimeout(deadline);
    buffer = [];
    buffering = true;
  }

  function reconnect(message: string) {
    if (stopped) return;
    clearSession();
    clearTimeout(retry);
    update({ connection: 'disconnected', message });
    retry = setTimeout(connect, RETRY_DELAY_MS);
  }

  async function synchronize(session: number) {
    if (stopped || session !== generation) return;
    request?.abort();
    request = new AbortController();
    buffering = true;
    update({ connection: state.snapshot ? 'resyncing' : 'connecting', message: null });
    try {
      let snapshot = await source.snapshot(request.signal);
      if (stopped || session !== generation) return;
      for (const delta of buffer) snapshot = applyDelta(snapshot, delta);
      buffer = [];
      buffering = false;
      clearTimeout(deadline);
      update({ connection: 'connected', snapshot, message: null });
    } catch (error) {
      if (!stopped && session === generation) reconnect(error instanceof Error ? error.message : 'Snapshot unavailable');
    }
  }

  function connect() {
    if (stopped) return;
    clearSession();
    clearTimeout(retry);
    const session = generation;
    const valid = () => !stopped && generation === session;
    let opened = false;
    update({ connection: state.snapshot ? 'resyncing' : 'connecting', message: null });
    deadline = setTimeout(() => {
      if (valid()) reconnect('Connection timed out');
    }, 8_000);
    try {
      const closeStream = source.stream({
        open: () => {
          if (valid() && !opened) {
            opened = true;
            void synchronize(session);
          }
        },
        delta: (event) => {
          if (!valid()) return;
          if (buffering) {
            buffer.push(event);
            if (buffer.length > MAX_BUFFER) reconnect('Event buffer filled; requesting a fresh snapshot');
            return;
          }
          if (!state.snapshot) return;
          try {
            update({ snapshot: applyDelta(state.snapshot, event) });
          } catch (error) {
            reconnect(error instanceof SequenceGap
              ? 'Event sequence gap; reconnecting for a fresh snapshot'
              : 'Event could not be applied; reconnecting for a fresh snapshot');
          }
        },
        close: () => { if (valid()) reconnect('Event stream disconnected'); },
        error: (message) => { if (valid()) reconnect(message); },
      });
      if (valid()) disconnect = closeStream;
      else closeStream();
    } catch (error) {
      if (valid()) reconnect(error instanceof Error ? error.message : 'Connection failed');
    }
  }

  publish(state);
  connect();
  return () => {
    stopped = true;
    clearTimeout(retry);
    clearSession();
  };
}
