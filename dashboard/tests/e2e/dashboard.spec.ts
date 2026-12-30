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
  for (const name of ['Watch', 'System', 'Results']) {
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
