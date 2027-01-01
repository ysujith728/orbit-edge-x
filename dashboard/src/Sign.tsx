import { CircleCheck, Footprints, TriangleAlert, WifiOff } from 'lucide-react';
import { clock } from './format';

export type Tone = 'good' | 'expected' | 'warn' | 'bad';
/** The walk the sign is talking about. `progress` is null once the person is overdue and unseen. */
export interface SignWalk { from: string; to: string; progress: number | null }

const icons = { good: CircleCheck, expected: Footprints, warn: TriangleAlert, bad: TriangleAlert };

function Walk({ walk, missing }: { walk: SignWalk; missing: boolean }) {
  return <div className={`walk${missing ? ' walk-missing' : ''}`}>
    <dl><div><dt>{missing ? 'Seen at' : 'Left'}</dt><dd>{walk.from}</dd></div>
      <div><dt>{missing ? 'Not seen at' : 'Going to'}</dt><dd>{walk.to}</dd></div></dl>
    <span className="walk-line" aria-hidden="true">
      {!missing && walk.progress !== null && <i style={{ left: `${walk.progress * 100}%` }} />}
    </span>
  </div>;
}

/** One sentence that says what to do, set like a road sign in the colour of its state. */
export function Sign({ tone, title, detail, walk, updatedAt, paused, small }: {
  tone: Tone; title: string; detail: string; walk?: SignWalk; updatedAt: number; paused: boolean; small: boolean;
}) {
  const Icon = paused ? WifiOff : icons[tone];
  return <div className={`sign sign-${tone}${small ? ' sign-small' : ''}`}>
    <Icon className="sign-icon" aria-hidden="true" />
    <div className="sign-text" role="status"><h1 key={title}>{title}</h1><p>{detail}</p></div>
    <div className="sign-aside">
      {walk && !small && <Walk walk={walk} missing={tone === 'bad'} />}
      <time dateTime={new Date(updatedAt).toISOString()}>Last update <b>{clock(updatedAt)}</b></time>
    </div>
  </div>;
}
