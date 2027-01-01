import { expect, test, type Page, type WebSocketRoute } from '@playwright/test';
import { fixtureSnapshot } from '../../src/fixture';

const open = (page: Page, name: string) => page.getByRole('navigation').getByRole('button', { name }).click();
const noSideScroll = (page: Page) => page.evaluate(() => document.documentElement.scrollWidth <= window.innerWidth);
const cors = { 'Access-Control-Allow-Origin': 'http://127.0.0.1:5173', 'Access-Control-Allow-Credentials': 'true' };

test('a full queue keeps one review visible and a new arrival cannot steal its draft', async ({ page }) => {
  await page.setViewportSize({ width: 1366, height: 768 });
  const snapshot = fixtureSnapshot(2, Date.now());
  const alert = snapshot.alerts[0];
  snapshot.alerts = Array.from({ length: 100 }, (_, i) => ({
    ...alert, id: 'event-' + i, timestamp_ms: alert.timestamp_ms - i * 1000,
  }));
  let stream: WebSocketRoute | undefined;
  await page.route('**/v1/snapshot', route => route.fulfill({ json: snapshot, headers: cors }));
  await page.routeWebSocket('**/v1/events/live', socket => { stream = socket; });
  await page.goto('/');
  await page.getByRole('button', { name: 'Live', exact: true }).click();
  const queue = page.getByLabel('Choose alert');
  await expect(queue.locator('option')).toHaveCount(100);
  await expect(page.locator('.alert')).toHaveCount(1);
  await expect(page.locator('.next-arrival')).toBeVisible();
  await expect(page.getByLabel('Question')).toBeInViewport({ ratio: 1 });
  await page.getByLabel('Note', { exact: true }).fill('Checking downstairs');
  stream!.send(JSON.stringify({
    schema_version: 1, sequence: snapshot.sequence + 1, timestamp_ms: Date.now(),
    kind: 'alert', alert: { ...alert, id: 'incoming', timestamp_ms: Date.now() },
  }));
  await expect(queue.locator('option').first()).toHaveAttribute('value', 'incoming');
  await expect(queue).toHaveValue('event-0');
  await page.getByText('View latest open alert').click();
  await expect(page.getByLabel('Note', { exact: true })).toHaveValue('');
  await page.getByRole('button', { name: 'Next alert' }).click();
  await expect(page.getByLabel('Note', { exact: true })).toHaveValue('Checking downstairs');
});

test('five cameras and every route label remain separate in projector and phone layouts', async ({ page }) => {
  await page.goto('/');
  await page.getByLabel('Worker count').selectOption('5');
  await page.getByLabel('Projector size').click();
  await expect(page.locator('.spot')).toHaveCount(5);
  await expect(page.locator('.route-list .area')).toHaveCount(3);
  for (const width of [1280, 1100, 768, 390, 320]) {
    await page.setViewportSize({ width, height: 768 });
    expect(await noSideScroll(page), String(width)).toBe(true);
    const overlaps = await page.locator('.spot, .area').evaluateAll(items => {
      const rects = items.map(item => item.getBoundingClientRect());
      return rects.some((r, i) => rects.slice(0, i).some(s =>
        r.left < s.right && r.right > s.left && r.top < s.bottom && r.bottom > s.top));
    });
    expect(overlaps, String(width)).toBe(false);
  }
});

test('a blind destination flags coverage and drills down to its worker', async ({ page }, info) => {
  await page.goto('/');
  await page.getByLabel('Worker count').selectOption('2');
  await page.getByLabel('Fixture scenario').selectOption('blind');
  await expect(page.locator('.area-unverifiable')).toContainText('Check camera coverage');
  await expect(page.locator('.overview')).toContainText('Routes with both feeds0 / 1');
  await expect(page.locator('.alert-missing')).toHaveCount(0);
  await page.evaluate(() => window.scrollTo(0, 0));
  await page.screenshot({ path: info.outputPath('outage.png'), fullPage: true });
  await page.getByRole('button', { name: /First gap/ }).click();
  await expect(page.locator('.path-row.gap')).toBeFocused();
  await page.keyboard.press('Enter');
  await expect(page.locator('.details h2')).toHaveText('edge-bravo');
});

test('video assumptions change only the model and survive report refresh', async ({ page }, info) => {
  await page.goto('/');
  await open(page, 'Results');
  await page.getByLabel('Continuous streams').selectOption('2');
  await page.getByRole('slider').press('Home');
  await expect(page.locator('.comparison').first()).toContainText('116.3 MB');
  await expect(page.locator('.comparison').last()).toContainText('1.3 MB');
  await page.evaluate(() => window.scrollTo(0, 0));
  await page.screenshot({ path: info.outputPath('results.png'), fullPage: true });
  await page.getByRole('button', { name: 'Record a missed case' }).click();
  await expect(page.locator('.results')).toContainText('8 caught, 2 missed');
  await expect(page.locator('.comparison').first()).toContainText('116.3 MB');
});

test('the watch page says what to do and shows where', async ({ page }, info) => {
  await page.goto('/');
  await expect(page.getByText('Sample data, no real cameras')).toBeVisible();
  await expect(page.getByRole('heading', { level: 1 })).toHaveText('Someone did not arrive. Check Service lane.');
  await expect(page.locator('.area-missing')).toContainText('Service lane');
  await expect(page.locator('.spot')).toHaveCount(4);
  await expect(page).toHaveTitle(/^\(1\) ORBIT/);
  await page.screenshot({ path: info.outputPath('watch.png'), fullPage: true });
});

test('reviewing an alert clears it and changes the score', async ({ page }) => {
  await page.goto('/');
  await page.getByLabel('Note').fill('Sat on a bench');
  await page.getByRole('button', { name: 'Really did not arrive' }).click();
  await expect(page.locator('.verdict')).toHaveText('Really did not arrive: Sat on a bench');
  await expect(page.locator('.area-missing')).toHaveCount(0);
  await expect(page).toHaveTitle(/^ORBIT/);
  await open(page, 'Results');
  await expect(page.locator('.results')).toContainText('9 real, 1 false');
  await page.getByRole('button', { name: 'Record a missed case' }).click();
  await expect(page.locator('.results')).toContainText('9 caught, 2 missed');
  await expect(page.locator('.results')).toContainText('not evidence from real cameras');
});

test('search names a laptop that did not answer', async ({ page }) => {
  await page.goto('/');
  await page.getByRole('button', { name: 'Ask', exact: true }).click();
  await expect(page.locator('.ask-results')).toContainText('red backpack');
  await expect(page.locator('.ask-results')).toContainText('no answer from edge-charlie');
});

test('a search shows pictures from each laptop and opens the clip', async ({ page }) => {
  await page.goto('/');
  await open(page, 'Cameras');
  await page.getByRole('button', { name: 'Search', exact: true }).click();
  await expect(page.locator('.found > h2')).toHaveText('3 matches from 3 of 4 laptops');
  await expect(page.getByRole('region', { name: 'edge-delta' })).toContainText('Nothing found');
  await expect(page.getByRole('region', { name: 'edge-charlie' })).toContainText('Did not answer');
  const match = page.getByRole('region', { name: 'edge-bravo' }).getByRole('button');
  await expect(match.locator('img')).toBeVisible();
  await match.click();
  const clip = page.getByRole('dialog');
  await expect(clip.locator('.box:not(.box-other)')).toHaveText('red person');
  await expect.poll(() => clip.getByLabel('Clip position').inputValue().then(Number)).toBeGreaterThan(2);
  await clip.getByRole('button', { name: 'Pause clip' }).click();
  await page.keyboard.press('Escape');
  await expect(clip).toHaveCount(0);
});

test('a new alert under the pointer never receives the verdict meant for the old one', async ({ page }) => {
  const snapshot = fixtureSnapshot(2, Date.now());
  let stream: WebSocketRoute | undefined;
  const reviewed: string[] = [];
  await page.route('**/v1/snapshot', (route) => route.fulfill({ json: snapshot, headers: cors }));
  await page.route('**/v1/alerts/**', (route) => {
    if (route.request().method() === 'OPTIONS') return route.fulfill({ status: 204, headers: { ...cors, 'Access-Control-Allow-Headers': 'Content-Type' } });
    reviewed.push(new URL(route.request().url()).pathname);
    return route.fulfill({ json: {}, headers: cors });
  });
  await page.routeWebSocket('**/v1/events/live', (socket) => { stream = socket; });
  await page.goto('/');
  await page.getByRole('button', { name: 'Live', exact: true }).click();
  const queue = page.getByLabel('Choose alert');
  await expect(queue).toHaveValue('fixture-alert');
  const arrive = (id: string, step: number) => stream!.send(JSON.stringify({
    schema_version: 1, sequence: snapshot.sequence + step, timestamp_ms: Date.now(), kind: 'alert', alert: { ...snapshot.alerts[0], id, timestamp_ms: Date.now() },
  }));
  // Touch: nothing hovers first, so the fresh card ignores an immediate tap.
  arrive('second', 1);
  await expect(queue).toHaveValue('second');
  await page.getByRole('button', { name: 'False alarm' }).dispatchEvent('click');
  await page.waitForTimeout(200);
  expect(reviewed).toEqual([]);
  // Mouse: resting on the card keeps it in place.
  await page.locator('.alert').hover();
  arrive('third', 2);
  await expect(queue.locator('option')).toHaveCount(3);
  await expect(queue).toHaveValue('second');
  await page.waitForTimeout(900);
  await page.getByRole('button', { name: 'False alarm' }).click();
  await expect.poll(() => reviewed).toEqual(['/v1/alerts/second/review']);
});

test('camera cards never overlap on System with long names at projector size', async ({ page }) => {
  const snapshot = fixtureSnapshot(2, Date.now());
  snapshot.site!.cameras[1].name = 'Open air auditorium stage entrance';
  await page.route('**/v1/snapshot', (route) => route.fulfill({ json: snapshot, headers: cors }));
  await page.routeWebSocket('**/v1/events/live', () => undefined);
  await page.goto('/');
  await page.getByRole('button', { name: 'Live', exact: true }).click();
  await open(page, 'System');
  await page.getByRole('button', { name: 'Projector size' }).click();
  for (const width of [1920, 1366, 1280]) {
    await page.setViewportSize({ width, height: 768 });
    const [first, second] = await page.locator('.camera-card').evaluateAll((cards) => cards.map((card) => card.getBoundingClientRect().toJSON()));
    expect(first.bottom, String(width)).toBeLessThanOrEqual(second.top);
  }
});

test('live cameras open as ghosts and real video needs a second choice', async ({ page }) => {
  await page.goto('/');
  await open(page, 'Cameras');
  const gate = page.getByRole('article', { name: 'Main gate' });
  await expect(page.locator('.wall :is(img, svg[role=img])')).toHaveCount(0);
  await expect(page.getByRole('article', { name: 'Food court' })).toContainText('Not available');
  await gate.getByRole('button', { name: 'Watch ghost view' }).click();
  await expect(gate.getByRole('img', { name: 'Ghost view of Main gate. 1 person' })).toBeVisible();
  await expect(gate.locator('img')).toHaveCount(0);
  const arm = gate.locator('.ghost-body path').nth(2);
  const before = await arm.getAttribute('d');
  await expect.poll(() => arm.getAttribute('d')).not.toBe(before);
  await expect(gate.locator('.live-rate')).toContainText('a second of body points, no picture');
  await gate.getByRole('button', { name: 'Real video' }).click();
  const view = gate.getByAltText('Live view of Main gate');
  const first = await view.getAttribute('src');
  await expect.poll(() => view.getAttribute('src')).not.toBe(first);
  await gate.getByRole('button', { name: 'Stop' }).click();
  await expect(page.locator('.wall :is(img, svg[role=img])')).toHaveCount(0);
});

test('a missed arrival shows the last clip beside the next camera', async ({ page }) => {
  await page.goto('/');
  await page.getByRole('button', { name: 'See what the cameras saw' }).click();
  const view = page.getByRole('dialog');
  await expect(view.getByAltText('Last clip from Main gate')).toBeVisible();
  await expect(view.getByAltText('Live view of Stage entrance')).toBeVisible();
  await view.getByRole('button', { name: 'Close' }).click();
  await expect(view).toHaveCount(0);
});

test('the system page scales from one to five laptops with details and a rehearsal', async ({ page }) => {
  await page.goto('/');
  await open(page, 'System');
  for (const count of [1, 2, 3, 4, 5]) {
    await page.getByLabel('Worker count').selectOption(String(count));
    await expect(page.locator('.node-card')).toHaveCount(count);
    await expect(page.locator('.camera-card')).toHaveCount(count);
  }
  await page.getByRole('button', { name: /edge-bravo/ }).click();
  await expect(page.locator('.details h2')).toHaveText('edge-bravo');
  await expect(page.locator('.facts')).toContainText('GPUUnavailable');
  await page.locator('.chart svg').hover();
  await expect(page.locator('.tip')).toContainText('forecast for 5 s later');
  await page.getByRole('button', { name: 'What if this laptop fails?' }).click();
  await expect(page.locator('.what-if')).toContainText('would move to edge-alpha');
  await page.getByRole('button', { name: 'decision', exact: true }).click();
  await expect(page.locator('.timeline-event')).toHaveCount(1);
});

test('failures are visible and the page recovers', async ({ page }) => {
  await page.goto('/');
  await open(page, 'System');
  await page.getByLabel('Fixture scenario').selectOption('no-leader');
  await expect(page.locator('.head-node strong')).toHaveText('No active leader');
  await page.getByLabel('Fixture scenario').selectOption('stale');
  await expect(page.locator('.node-card').filter({ hasText: 'stale' })).toHaveCount(1);
  for (const [scenario, text] of [['gap', /Event sequence gap/], ['disconnect', /Event stream disconnected/]] as const) {
    await page.getByLabel('Fixture scenario').selectOption(scenario);
    await expect(page.getByText(text)).toBeVisible({ timeout: 5_000 });
    await expect(page.locator('.link-state')).toHaveText('connected', { timeout: 5_000 });
  }
});

test('every page fits a phone, in both themes and at projector size', async ({ page }) => {
  await page.setViewportSize({ width: 390, height: 844 });
  await page.goto('/');
  await page.getByLabel('Worker count').selectOption('5');
  for (const name of ['Watch', 'Cameras', 'System', 'Results']) {
    await open(page, name);
    expect(await noSideScroll(page), name).toBe(true);
  }
  const theme = () => page.evaluate(() => document.documentElement.dataset.theme);
  const before = await theme();
  await page.getByRole('button', { name: /Use (light|dark) theme/ }).click();
  expect(await theme()).not.toBe(before);
  await page.reload();
  expect(await theme()).not.toBe(before);
  await page.setViewportSize({ width: 1280, height: 720 });
  await page.getByRole('button', { name: 'Projector size' }).click();
  expect(await noSideScroll(page)).toBe(true);
});

test('the sign keeps its words whole on a small projector', async ({ page }) => {
  await page.goto('/');
  await page.getByRole('button', { name: 'Projector size' }).click();
  await page.evaluate(() => document.fonts.ready);
  for (const width of [1920, 1280, 1024, 800]) {
    await page.setViewportSize({ width, height: 720 });
    const title = await page.getByRole('heading', { level: 1 }).evaluate((element) => {
      const box = element.getBoundingClientRect();
      return { lines: Math.round(box.height / parseFloat(getComputedStyle(element).lineHeight)), width: box.width };
    });
    expect(title.lines, String(width)).toBeLessThanOrEqual(3);
    expect(title.width, String(width)).toBeGreaterThan(240);
    const plates = await page.locator('.overview > div').evaluateAll((items) => items.every((item) => item.scrollWidth <= item.clientWidth + 1));
    expect(plates, String(width)).toBe(true);
  }
});

test('live mode never shows sample data while the Head is away', async ({ page }) => {
  await page.route('**/v1/snapshot', (route) => route.abort());
  await page.goto('/');
  await expect(page.locator('.spot')).toHaveCount(4);
  await page.getByRole('button', { name: 'Live', exact: true }).click();
  await expect(page.getByText('Waiting for the Head')).toBeVisible();
  await expect(page.locator('.spot')).toHaveCount(0);
  await expect(page.getByText('Sample data, no real cameras')).toHaveCount(0);
});

test('live updates arrive in order and a review is sent to the Head', async ({ page }) => {
  const snapshot = fixtureSnapshot(2, Date.now());
  let stream: WebSocketRoute | undefined;
  let sent: unknown;
  await page.route('**/v1/snapshot', (route) => route.fulfill({ json: snapshot, headers: cors }));
  await page.route('**/v1/alerts/**', (route) => {
    if (route.request().method() === 'OPTIONS') return route.fulfill({ status: 204, headers: { ...cors, 'Access-Control-Allow-Headers': 'Content-Type' } });
    sent = route.request().postDataJSON();
    return route.fulfill({ json: {}, headers: cors });
  });
  await page.routeWebSocket('**/v1/events/live', (socket) => { stream = socket; });
  await page.goto('/');
  await page.getByRole('button', { name: 'Live', exact: true }).click();
  await expect(page.locator('.spot')).toHaveCount(2);
  await page.getByRole('button', { name: 'False alarm' }).click();
  await expect.poll(() => sent).toEqual({ verdict: 'false_alarm', note: '' });
  stream!.send(JSON.stringify({
    schema_version: 1, sequence: snapshot.sequence + 1, timestamp_ms: Date.now(), kind: 'node_remove', node_id: 'edge-bravo',
  }));
  await expect(page.locator('.spot')).toHaveCount(1);
});
