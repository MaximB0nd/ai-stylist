/* Explore real native anchor transitions without changing the product. */
const fs = require('node:fs');
const path = require('node:path');
const crypto = require('node:crypto');
const { chromium } = require(process.env.PLAYWRIGHT_MODULE || 'playwright');
(async () => {
  const width=Number(process.argv[2] || 1366), height=Number(process.argv[3] || 768);
  const browser = await chromium.launch({ headless: true, channel: 'msedge' });
  try {
    const page = await browser.newPage({ viewport: { width, height } });
    const errors = [];
    page.on('pageerror', e => errors.push(e.message));
    await page.goto('http://127.0.0.1:15115/privacy');
    await page.waitForTimeout(700);
    const links = await page.locator('.privacy-anchor a').evaluateAll(nodes => nodes.map(n => n.hash));
    const cases = [];
    for (let index = 0; index < links.length; index++) {
      await page.locator('.privacy-anchor a').nth(index).click();
      await page.waitForTimeout(1100);
      const state = await page.evaluate(() => {
        const target = document.getElementById(location.hash.slice(1));
        return { hash: location.hash, current: [...document.querySelectorAll('.privacy-anchor [aria-current="true"]')].map(n=>n.hash),
          targetExists: !!target, targetTop: target?.getBoundingClientRect().top,
          offset: target ? getComputedStyle(target).scrollMarginTop : null,
          scrollY, height: innerHeight, documentHeight: document.documentElement.scrollHeight };
      });
      cases.push({ target: links[index], ...state, passed: state.current.length===1 && state.current[0]===links[index] });
    }
    const response=await page.request.get('http://127.0.0.1:15115/js/pages/layout.js');
    const result={ startedUTC:new Date().toISOString(), baseline:'2b0a1e8d63fb44310c5644e15690d8eb268be494',
      browser:browser.version(),viewport:{width,height},links,cases,errors,
      sourceSHA256:crypto.createHash('sha256').update(await response.body()).digest('hex') };
    fs.writeFileSync(path.resolve(__dirname,`../../../../docs/experiments/frontend-defect-diagnosis-v2/results/exploration-${width}x${height}.json`),JSON.stringify(result,null,2));
    console.log(JSON.stringify(result,null,2));
  } finally { await browser.close(); }
})().catch(e=>{console.error(e);process.exit(1)});
