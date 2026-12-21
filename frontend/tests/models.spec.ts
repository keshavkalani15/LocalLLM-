import { test, expect } from '@playwright/test';
import { readFileSync } from 'node:fs';
import { resolve } from 'node:path';

async function open(page: import('@playwright/test').Page) {
  const key = readFileSync(resolve('../.data/owner.key'), 'utf8').trim();
  await page.goto('/#key=' + encodeURIComponent(key));
  await page.getByRole('button', { name: 'Models', exact: true }).first().click();
}

test('model manager shows actual hardware and responsive model catalog', async ({ page }) => {
  await open(page);
  await expect(page.getByRole('heading', { name: 'Your local models' })).toBeVisible();
  await expect(page.getByLabel('System configuration')).toBeVisible();
  await expect(page.locator('.model-card')).toHaveCount(4);
  await expect(page.getByText('Qwen3 1.7B', { exact: true })).toBeVisible();
  await page.screenshot({ path: 'test-results/models-desktop.png', fullPage: true });
  const setup = await (await page.request.get('/api/model-setup')).json();
  if (!setup.runtime.available) {
    await expect(page.getByRole('button', { name: /^Download/ }).first()).toBeDisabled();
    if (!setup.runtime_installed) await expect(page.getByRole('link', { name: /Install Ollama/ })).toBeVisible();
  }
  await page.setViewportSize({ width: 390, height: 844 });
  expect(await page.evaluate(() => document.documentElement.scrollWidth <= innerWidth)).toBe(true);
  await page.screenshot({ path: 'test-results/models-mobile.png', fullPage: true });
});

test('download progress and selecting installed model (browser fixtures, no real download)', async ({ page }) => {
  let requested = false;
  let installed = false;
  const models = () => installed ? [{ name: 'qwen3:1.7b', size: 1400000000 }] : [];
  const fixture = () => ({
    hardware: { os: 'Windows fixture', cpu: 'Test CPU', logical_cores: 8, ram_total_gb: 8, ram_available_gb: 4,
      disk_free_gb: 50, disk_scope: 'Test drive', gpus: [], warnings: [] },
    runtime: { available: true, models: models(), error: null }, runtime_installed: true,
    installer_url: 'https://ollama.com/download/windows', recommended_model: 'qwen3:1.7b', notice: 'Fixture estimate', downloads: [],
    catalog: [{ name: 'qwen3:1.7b', title: 'Qwen3 1.7B', download_gb: 1.4, description: 'Browser fixture',
      recommended: true, rating: 'candidate', reasons: ['Fixture only'], source_url: 'https://ollama.com/library/qwen3:1.7b' }],
  });
  await page.route('**/api/health', route => route.fulfill({ json: { backend: 'ready', runtime: { available: true, models: models(), error: null }, tools: { ready: true, error: null } } }));
  await page.route('**/api/model-setup*', route => route.fulfill({ json: fixture() }));
  await page.route('**/api/model-downloads', async route => {
    if (route.request().method() === 'POST') {
      expect(route.request().postDataJSON()).toEqual({ model: 'qwen3:1.7b', confirmed: true });
      requested = true;
      await route.fulfill({ json: { id: 'fixture', model: 'qwen3:1.7b', status: 'downloading', phase: 'pulling test layer', total: 1000000, completed: 500000, error: null } });
    } else {
      await route.fulfill({ json: requested ? [{ id: 'fixture', model: 'qwen3:1.7b', status: installed ? 'complete' : 'downloading', phase: 'pulling test layer', total: 1000000, completed: installed ? 1000000 : 500000, error: null }] : [] });
    }
  });
  await open(page);
  await page.getByRole('button', { name: /Download/ }).click();
  await expect(page.getByRole('progressbar')).toHaveAttribute('value', '500000');
  await expect(page.getByRole('button', { name: /Cancel download/ })).toBeVisible();
  installed = true;
  await expect(page.getByRole('button', { name: /Use model/ }).first()).toBeVisible({ timeout: 10000 });
  await page.getByRole('button', { name: /Use model/ }).first().click();
  await expect(page.getByRole('combobox', { name: 'Local model' })).toHaveValue('qwen3:1.7b');
});
