/* Additional real DOM checks on the corrected public frontend. */
const fs = require('node:fs');
const path = require('node:path');
const assert = require('node:assert/strict');
const { chromium } = require(process.env.PLAYWRIGHT_MODULE || 'playwright');
(async () => {
  const browser = await chromium.launch({headless:true,channel:process.env.PLAYWRIGHT_CHANNEL || 'msedge'});
  const page = await browser.newPage({viewport:{width:1366,height:768}});
  const base = process.env.FRONTEND_TEST_URL || 'http://127.0.0.1:15096';
  const rows=[];
  const active=()=>page.locator('.privacy-anchor [aria-current="true"]').getAttribute('href');
  await page.goto(base+'/privacy#privacy-section-9');await page.waitForTimeout(1000);
  assert.equal(await active(),'#privacy-section-9');rows.push({case:'direct-hash',passed:true});
  await page.mouse.wheel(0,-100000);await page.waitForTimeout(900);
  assert.equal(await active(),'#privacy-section-1');rows.push({case:'scroll-to-top',passed:true});
  await page.locator('.site-header__nav a[href="/user-guide"]').click();
  await page.waitForURL('**/user-guide');
  await page.locator('.site-header__nav a[href="/privacy"]').click();
  await page.waitForURL('**/privacy');await page.waitForTimeout(800);
  await page.locator('.privacy-anchor a').nth(2).click();await page.waitForTimeout(900);
  assert.equal(await active(),'#privacy-section-9');rows.push({case:'navigate-away-and-back',passed:true});
  await page.setViewportSize({width:390,height:844});
  for(const index of [0,2,5]){
    await page.locator('.privacy-anchor a').nth(index).click();await page.waitForTimeout(900);
    const expected=await page.locator('.privacy-anchor a').nth(index).getAttribute('href');
    assert.equal(await active(),expected);rows.push({case:`mobile-${index}`,passed:true});
  }
  fs.writeFileSync(path.resolve(__dirname,'../../../../docs/experiments/frontend-debug-execution/results/browser-extra.json'),JSON.stringify(rows,null,2));
  console.log(rows);await browser.close();
})().catch(error=>{console.error(error);process.exit(1)});
