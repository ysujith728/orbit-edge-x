import { expect, test, type WebSocketRoute } from '@playwright/test';
import { fixtureSnapshot } from '../../src/fixture';

test('fixture overview scales from one to five nodes and shows unavailable GPU', async ({ page }, testInfo) => {
  await page.goto('/');
  await expect(page.getByText('Fixture data', { exact: true })).toBeVisible();
  await expect(page.getByText('edge-alpha', { exact: true }).first()).toBeVisible();
  for (const count of [1, 2, 3, 4, 5]) {
    await page.getByLabel('Worker count').selectOption(String(count));
    await expect(page.locator('.node-card')).toHaveCount(count);
    await expect(page.locator('.camera-card')).toHaveCount(count);
  }
  await page.getByRole('button', { name: /edge-bravo/ }).click();
  await expect(page.locator('.detail-body h3')).toHaveText('edge-bravo');
  await expect(page.locator('.detail-body')).toContainText('GPU utilization');
  await expect(page.locator('.detail-body')).toContainText('Unavailable');
  await page.screenshot({ path: testInfo.outputPath('desktop-overview.png'), fullPage: true });
  await page.getByRole('button', { name: 'decision', exact: true }).click();
  await expect(page.locator('.timeline-event')).toHaveCount(1);
});

test('live map shows links, an alert, search and a failure rehearsal', async ({ page }) => {
  await page.goto('/');
  await expect(page.locator('.map-lines .line-predicted')).toHaveCount(1);
  await expect(page.locator('.map-lines .line-live')).toHaveCount(6);
  await expect(page.locator('.camera-card').filter({ hasText: 'phone-1' })).toContainText('Live, 12 FPS');
  await expect(page.locator('.alerts')).toContainText('Expected arrival missed');
  await page.getByRole('button', { name: 'Ask', exact: true }).click();
  await expect(page.locator('.ask-results')).toContainText('red backpack');
  await expect(page.locator('.ask-results')).toContainText('no answer from edge-charlie');
  await page.getByRole('button', { name: 'What if this laptop fails?' }).click();
  await expect(page.locator('.what-if')).toContainText('phone-1: would move to edge-bravo');
  await page.getByRole('button', { name: /edge-bravo/ }).click();
  await expect(page.locator('.what-if [role=status]')).toHaveCount(0);
});

test('fixture failures expose stale / absent leadership and recover from gaps', async ({ page }) => {
  await page.goto('/');
  await page.getByLabel('Fixture scenario').selectOption('no-leader');
  await expect(page.locator('.head-node strong')).toHaveText('No active leader');
  await page.getByLabel('Fixture scenario').selectOption('stale');
  await expect(page.locator('.node-card').filter({ hasText: 'stale' })).toHaveCount(1);
  await page.getByLabel('Fixture scenario').selectOption('gap');
  await expect(page.getByText(/Event sequence gap/)).toBeVisible({ timeout: 5_000 });
  await expect(page.locator('.header-status .status')).toHaveText('connected', { timeout: 5_000 });
  await page.getByLabel('Fixture scenario').selectOption('disconnect');
  await expect(page.getByText(/Event stream disconnected/)).toBeVisible({ timeout: 5_000 });
  await expect(page.locator('.header-status .status')).toHaveText('connected', { timeout: 5_000 });
});

test('mobile layout contains dashboard panels without horizontal scrolling', async ({ page }, testInfo) => {
  await page.setViewportSize({ width: 390, height: 844 });
  await page.goto('/');
  await page.getByLabel('Worker count').selectOption('5');
  await expect(page.locator('.node-card')).toHaveCount(5);
  await expect(page.locator('.timeline')).toBeVisible();
  expect(await page.evaluate(() => document.documentElement.scrollWidth <= window.innerWidth)).toBe(true);
  await page.screenshot({ path: testInfo.outputPath('mobile-overview.png'), fullPage: true });
});

test('switch to live mode hides old synthetic snapshot while API is unavailable', async ({ page }) => {
  await page.route('**/v1/snapshot', (route) => route.abort());
  await page.goto('/');
  await expect(page.locator('.node-card')).toHaveCount(4);
  await page.getByRole('button', { name: 'Live API', exact: true }).click();
  await expect(page.getByText('Waiting for a snapshot')).toBeVisible();
  await expect(page.locator('.node-card')).toHaveCount(0);
  await expect(page.getByText('Fixture data', { exact: true })).toHaveCount(0);
});

test('live adapter consumes an independent mocked snapshot and ordered stream', async ({ page }) => {
  const snapshot = fixtureSnapshot(2, Date.now());
  let stream: WebSocketRoute | undefined;
  await page.route('**/v1/snapshot', (route) => route.fulfill({
    json: snapshot,
    headers: {
      'Access-Control-Allow-Origin': 'http://127.0.0.1:5173',
      'Access-Control-Allow-Credentials': 'true',
    },
  }));
  await page.routeWebSocket('**/v1/events/live', (socket) => { stream = socket; });
  await page.goto('/');
  await page.getByRole('button', { name: 'Live API', exact: true }).click();
  await expect(page.locator('.node-card')).toHaveCount(2);
  await expect(page.locator('.header-status .mode-pill')).toHaveText('Live API');
  expect(stream).toBeDefined();
  stream!.send(JSON.stringify({
    schema_version: 1, sequence: snapshot.sequence + 1, timestamp_ms: Date.now(),
    kind: 'node_remove', node_id: 'edge-bravo',
  }));
  await expect(page.locator('.node-card')).toHaveCount(1);
  await expect(page.locator('.camera-card')).toHaveCount(1);
});
