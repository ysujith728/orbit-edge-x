import { describe as group, expect, it } from 'vitest';
import { byLaptop, sightingWindow } from '../../src/Cameras';
import { parseBoxes, parseClipIndex, parseClipLink, parseGhost, parseReport, parseSnapshot } from '../../src/contracts';
import { parts, shortId } from '../../src/Ghost';
import { fixtureSnapshot, fixtureSource } from '../../src/fixture';

const now = 1_800_000_000_000;
const seen = { node_id: 'a', camera_id: 'phone-1', local_track_id: '1', label: 'person', colour: 'red', first_seen_ms: now - 4_000, last_seen_ms: now };

group('visual search', () => {
  it('gives every laptop a row, also when it found nothing or stayed silent', () => {
    const answer = { sightings: [seen], answered: ['b', 'a'], unavailable: ['c'], ignored_words: [], complete: false, answer_bytes: 10 };
    expect(byLaptop(answer).map(({ node, answered, found }) => [node, answered, found.length])).toEqual([['a', true, 1], ['b', true, 0], ['c', false, 0]]);
  });

  it('opens at most the last minute of a long sighting', () => {
    expect(sightingWindow(seen)).toEqual([now - 4_500, now + 500]);
    const [since, until] = sightingWindow({ ...seen, first_seen_ms: now - 900_000 });
    expect(until - since).toBe(59_000);
  });
});

group('clip messages', () => {
  it('accepts only web addresses and sane boxes', () => {
    const link = { node_id: 'a', expires_ms: now, index_url: null, ghost_url: null, picture_url: 'http://192.168.1.20:8766/v1/clips/picture?x=1' };
    expect(parseClipLink(link)).toEqual(link);
    expect(() => parseClipLink({ ...link, picture_url: 'javascript:alert(1)' })).toThrow();
    const box = { track_id: '1', label: 'person', colour: null, edges: [0.1, 0.2, 0.5, 0.9] };
    expect(parseBoxes([box])).toEqual([box]);
    expect(() => parseBoxes([{ ...box, edges: [0.5, 0.2, 0.1, 0.9] }])).toThrow();
    expect(() => parseBoxes([{ ...box, edges: [0, 0, 1.2, 1] }])).toThrow();
    expect(() => parseClipIndex({ schema_version: 2, at_ms: [], keep_ms: 1, synthetic: true })).toThrow();
  });

  it('still reads an older Head that sends neither departure time nor video bytes', async () => {
    const old = fixtureSnapshot(2, now);
    const { left_at_ms, ...alert } = old.alerts[0];
    expect(left_at_ms).toBeLessThan(now);
    expect(parseSnapshot({ ...old, alerts: [alert] }).alerts[0].left_at_ms).toBeNull();
    const report = await fixtureSource(2, 'normal').report();
    const { video_bytes, ...totals } = report.totals;
    expect(video_bytes).toBeGreaterThan(0);
    expect(parseReport({ ...report, totals }).totals.video_bytes).toBeNull();
  });
});

group('ghost view', () => {
  const whole = Array.from({ length: 17 }, (_, i) => [0.3 + (i % 2) * 0.1, i / 20] as [number, number]);
  const frame = { schema_version: 1, at_ms: now, aspect: 1.5, synthetic: false, outlines: [], figures: [{ track_id: '1', colour: 'red', points: whole }] };

  it('reads 17 points and refuses anything else', () => {
    expect(parseGhost(frame).figures[0].points).toHaveLength(17);
    const broken = (points: unknown) => () => parseGhost({ ...frame, figures: [{ track_id: null, colour: null, points }] });
    expect(broken(whole.slice(1))).toThrow();
    expect(broken([[2, 0], ...whole.slice(1)])).toThrow();
    expect(broken([[0.1], ...whole.slice(1)])).toThrow();
  });

  it('shortens a track number without losing it', () => {
    expect(['t000003', 'a1b2c3-t000120', '9f0e1d-t000007', '7', 'walker'].map(shortId)).toEqual(['3', '120', '7', '7', 'walker']);
  });

  it('never bridges a hidden joint or invents a head', () => {
    const drawn = (...hidden: number[]) => parts({ track_id: null, colour: null, points: whole.map((point, i) => hidden.includes(i) ? null : point) }, 1.5);
    expect(drawn().limbs.every(Boolean)).toBe(true);
    expect(drawn(7).limbs[0]).toBeNull();
    expect(drawn(9).limbs[0]?.match(/L/g)).toHaveLength(1);
    expect(drawn(0, 3, 4)).toMatchObject({ head: null, neck: null });
  });
});
