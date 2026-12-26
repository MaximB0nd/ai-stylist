/* Real browser regression: no request interception and no replacement DOM. */
const fs = require('node:fs');
const path = require('node:path');
const crypto = require('node:crypto');
const { chromium } = require(process.env.PLAYWRIGHT_MODULE || 'playwright');
const root = path.resolve(__dirname, '../../../..');
const output = path.join(root, 'docs/experiments/frontend-debug-execution/results');

(async () => {
  const version = process.argv[2];
  if (!['before', 'after'].includes(version)) throw new Error('Use before or after');
  const browser = await chromium.launch({ headless: true, channel: process.env.PLAYWRIGHT_CHANNEL || 'msedge' });
  const page = await browser.newPage({ viewport: { width: 1366, height: 768 } });
  const errors = [];
  page.on('pageerror', error => errors.push(error.message));
  const base = process.env.FRONTEND_TEST_URL || 'http://127.0.0.1:15095';
  const cases = [];
  for (let repeat = 1; repeat <= 3; repeat++) {
    await page.goto(base + '/privacy');
    await page.locator('.privacy-anchor a').first().waitFor();
    await page.waitForTimeout(600);
    const links = await page.locator('.privacy-anchor a').evaluateAll(nodes => nodes.map(n => n.hash));
    for (const index of [0, 2, links.length - 1]) {
      await page.locator('.privacy-anchor a').nth(index).click();
      await page.waitForTimeout(900);
      const state = await page.evaluate(() => ({ hash: location.hash, current: [...document.querySelectorAll('.privacy-anchor [aria-current="true"]')].map(n => n.hash), scrollY }));
      cases.push({ repeat, expected: links[index], ...state, passed: state.current.length === 1 && state.current[0] === links[index] });
    }
  }
  const source = await page.request.get(base + '/js/pages/layout.js');
  const result = { version, baseline: '422997977b02c4298c2d4a6bdd88e17bf3f32bea', browser: browser.version(), viewport: { width: 1366, height: 768 }, scriptSHA256: crypto.createHash('sha256').update(await source.body()).digest('hex'), cases, errors };
  fs.mkdirSync(output, { recursive: true });
  fs.writeFileSync(path.join(output, `browser-${version}.json`), JSON.stringify(result, null, 2));
  for (const row of cases) console.log(`${version} #${row.repeat} ${row.expected} -> ${row.current} pass=${row.passed}`);
  await browser.close();
  if (errors.length || cases.some(row => !row.passed)) process.exitCode = 1;
})().catch(error => { console.error(error); process.exit(1); });
