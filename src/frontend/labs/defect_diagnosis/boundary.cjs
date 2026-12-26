/* Actual browser checks; no request interception or DOM/API substitutions. */
const fs = require('node:fs');
const path = require('node:path');
const crypto = require('node:crypto');
const { chromium } = require(process.env.PLAYWRIGHT_MODULE || 'playwright');
const root = path.resolve(__dirname, '../../../..');
const output = path.join(root, 'docs/experiments/frontend-defect-diagnosis-v2/results');
const ports = { before: 15115, after: 15116, instrumented: 15117 };
const digest = bytes => crypto.createHash('sha256').update(bytes).digest('hex');

async function scenario(browser, version, enabled, indexes, repeats, viewport = { width: 1920, height: 1080 }) {
  const page = await browser.newPage({ viewport });
  const entries = [], errors = [], cases = [];
  page.on('pageerror', e => errors.push(e.message));
  page.on('console', msg => {
    if (msg.text().startsWith('[privacy-navigation] ')) entries.push(JSON.parse(msg.text().slice(21)));
  });
  const base = process.env.FRONTEND_TEST_URL || `http://127.0.0.1:${ports[version]}`;
  for (let repeat = 1; repeat <= repeats; repeat++) {
    await page.goto(base + '/privacy' + (enabled ? '?navigation_diagnostics=1' : ''));
    await page.locator('.privacy-anchor a').first().waitFor();
    await page.waitForTimeout(600);
    const links = await page.locator('.privacy-anchor a').evaluateAll(nodes => nodes.map(n => n.hash));
    for (const index of indexes.map(i => i < 0 ? links.length + i : i)) {
      const start = entries.length;
      await page.locator('.privacy-anchor a').nth(index).click();
      await page.waitForTimeout(1100);
      const state = await page.evaluate(() => ({ hash: location.hash,
        current: [...document.querySelectorAll('.privacy-anchor [aria-current="true"]')].map(n => n.hash), scrollY }));
      const records = entries.slice(start);
      cases.push({ repeat, expected: links[index], ...state,
        passed: state.current.length === 1 && state.current[0] === links[index], records });
    }
  }
  const script = await page.request.get(base + '/js/pages/layout.js');
  const html = await page.request.get(base + '/privacy');
  const scriptSHA256 = digest(await script.body());
  const htmlSHA256 = digest(await html.body());
  await page.close();
  return { version, enabled, viewport, browser: browser.version(), cases, errors,
    scriptSHA256, htmlSHA256,
    diagnosticsCount: entries.length };
}

(async () => {
  const version = process.argv[2];
  if (!ports[version]) throw new Error('Use before, after or instrumented');
  fs.mkdirSync(output, { recursive: true });
  const browser = await chromium.launch({ headless: true, channel: process.env.PLAYWRIGHT_CHANNEL || 'msedge' });
  try {
    const enabled = version === 'instrumented' || process.argv.includes('--diagnostics');
    const result = await scenario(browser, version, enabled, [3, 4, -1], 3);
    const file = `${version}${enabled ? '-diagnostics' : ''}`;
    fs.writeFileSync(path.join(output, `${file}.json`), JSON.stringify(result, null, 2));
    for (const row of result.cases) {
      console.log(`${version} repeat=${row.repeat} target=${row.expected} current=${row.current} passed=${row.passed}`);
      if (enabled) console.log(JSON.stringify(row.records.filter(r => r.stage === 'settled')));
    }
    if (enabled) {
      if (result.cases.some(row => row.records.filter(r => r.stage === 'settled').length !== 1)) {
        throw new Error('Each anchor must produce exactly one settled diagnostic record');
      }
      if (result.cases.some(row => row.records.at(-1).matched !== row.passed)) {
        throw new Error('Diagnostic result must agree with the real DOM');
      }
    } else if (result.diagnosticsCount !== 0) throw new Error('Diagnostics must be disabled by default');
    if (version === 'after' && !enabled) {
      const mobile = await scenario(browser, version, false, [0, 2, -1], 1, { width: 390, height: 844 });
      fs.writeFileSync(path.join(output, 'mobile.json'), JSON.stringify(mobile, null, 2));
      if (mobile.cases.some(row => !row.passed) || mobile.errors.length) throw new Error('Mobile regression');
    }
    console.log(`Checks: ${result.cases.filter(r => r.passed).length}/${result.cases.length}; pageerrors=${result.errors.length}; diagnostics=${result.diagnosticsCount}`);
    if (result.errors.length || result.cases.some(row => !row.passed)) process.exitCode = 1;
  } finally { await browser.close(); }
})().catch(e => { console.error(e); process.exitCode = 2; });
