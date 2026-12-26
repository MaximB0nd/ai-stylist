/* Capture actual Chromium debugger pauses on the unmodified product module. */
const fs = require('node:fs');
const path = require('node:path');
const { chromium } = require(process.env.PLAYWRIGHT_MODULE || 'playwright');
const root = path.resolve(__dirname, '../../../..');
const output = path.join(root, 'docs/experiments/frontend-debug-execution/results');

(async () => {
  fs.mkdirSync(output, { recursive: true });
  const browser = await chromium.launch({ headless: true, channel: process.env.PLAYWRIGHT_CHANNEL || 'msedge' });
  const page = await browser.newPage({ viewport: { width: 1366, height: 768 } });
  const session = await page.context().newCDPSession(page);
  const scripts = new Map();
  session.on('Debugger.scriptParsed', event => scripts.set(event.scriptId, event.url));
  await session.send('Debugger.enable');
  const source = fs.readFileSync(path.join(root, '.venv/sofia-pz05-private/before/src/frontend/public/js/pages/layout.js'), 'utf8');
  const lineNumber = source.split(/\r?\n/).findIndex(line => line.includes('for (const { link, section } of sections)'));
  const pauses = [];
  let mode = 'entry';
  session.on('Debugger.paused', async event => {
    try {
      const frame = event.callFrames[0];
      const state = await session.send('Debugger.evaluateOnCallFrame', {
        callFrameId: frame.callFrameId,
        expression: '({sectionId,hash:location.hash,scrollY,height:innerHeight,sections:sections.map(({section})=>({id:section.id,top:section.getBoundingClientRect().top,scrollMarginTop:getComputedStyle(section).scrollMarginTop}))})',
        returnByValue: true,
      });
      let entries = null;
      if (event.callFrames[1]) {
        entries = await session.send('Debugger.evaluateOnCallFrame', {
          callFrameId: event.callFrames[1].callFrameId,
          expression: 'typeof entries === "undefined" ? null : entries.map(e=>({id:e.target.id,visible:e.isIntersecting,top:e.boundingClientRect.top,rootTop:e.rootBounds?.top,rootBottom:e.rootBounds?.bottom}))',
          returnByValue: true,
        });
      }
      pauses.push({ mode, frames: event.callFrames.map(f => ({ function: f.functionName || '(callback)', url: scripts.get(f.location.scriptId), line: f.location.lineNumber + 1 })), state: state.result.value, entries: entries?.result?.value });
    } finally { await session.send('Debugger.resume'); }
  });
  const breakpoint = await session.send('Debugger.setBreakpointByUrl', { urlRegex: '.*/js/pages/layout\\.js(?:\\?.*)?$', lineNumber });
  await page.goto(process.env.FRONTEND_TEST_URL || 'http://127.0.0.1:15095/privacy');
  await page.waitForTimeout(1000);
  await session.send('Debugger.removeBreakpoint', { breakpointId: breakpoint.breakpointId });
  mode = 'conditional';
  await session.send('Debugger.setBreakpointByUrl', {
    urlRegex: '.*/js/pages/layout\\.js(?:\\?.*)?$', lineNumber,
    condition: 'location.hash === "#privacy-section-1" && sectionId !== "privacy-section-1"',
  });
  await page.locator('.privacy-anchor a').first().click();
  await page.waitForTimeout(1200);
  const result = { baseline: '422997977b02c4298c2d4a6bdd88e17bf3f32bea', browser: browser.version(), breakpointLine: lineNumber + 1, pauses };
  fs.writeFileSync(path.join(output, 'browser-debugger.json'), JSON.stringify(result, null, 2));
  console.log(JSON.stringify(result, null, 2));
  await browser.close();
})().catch(error => { console.error(error); process.exit(1); });
