/* Real direct hashes, repeated clicks, history and manual scrolling after the fix. */
const fs=require('node:fs');
const path=require('node:path');
const assert=require('node:assert/strict');
const {chromium}=require(process.env.PLAYWRIGHT_MODULE||'playwright');
(async()=>{
 const browser=await chromium.launch({headless:true,channel:process.env.PLAYWRIGHT_CHANNEL||'msedge'});
 try{
  const page=await browser.newPage({viewport:{width:1920,height:1080}});
  const base='http://127.0.0.1:15116',rows=[],errors=[];
  page.on('pageerror',e=>errors.push(e.message));
  const current=()=>page.locator('.privacy-anchor [aria-current="true"]').getAttribute('href');
  const record=async(name,want)=>{
   await page.waitForTimeout(1000);
   const actual=await current();rows.push({case:name,expected:want,actual,passed:actual===want});
   assert.equal(actual,want,name);
  };
  await page.goto(base+'/privacy#privacy-section-17');await record('direct-hash-17','#privacy-section-17');
  await page.locator('.privacy-anchor a[href="#privacy-section-13"]').click();
  await record('same-bottom-new-anchor-13','#privacy-section-13');
  await page.locator('.privacy-anchor a[href="#privacy-section-13"]').click();
  await record('repeat-same-anchor-13','#privacy-section-13');
  await page.mouse.wheel(0,-100000);await record('manual-wheel-top','#privacy-section-1');
  await page.mouse.wheel(0,100000);await record('manual-wheel-bottom','#privacy-section-21');
  await page.locator('.privacy-anchor a[href="#privacy-section-17"]').click();
  await record('anchor-after-manual-scroll','#privacy-section-17');
  await page.locator('body').click({position:{x:1200,y:500}});
  await page.keyboard.press('End');await record('manual-key-end','#privacy-section-21');
  await page.setViewportSize({width:1366,height:768});
  await page.goto(base+'/privacy');await page.waitForTimeout(500);
  for(const id of [1,4,9,13,17,21]){
   await page.locator(`.privacy-anchor a[href="#privacy-section-${id}"]`).click();
   await record(`standard-viewport-${id}`,`#privacy-section-${id}`);
  }
  await page.locator('.site-header__nav a[href="/user-guide"]').click();
  await page.waitForURL('**/user-guide');
  await page.locator('.site-header__nav a[href="/privacy"]').click();
  await page.waitForURL('**/privacy');
  await page.locator('.privacy-anchor a[href="#privacy-section-17"]').click();
  await record('navigate-away-and-back','#privacy-section-17');
  assert.deepEqual(errors,[]);
  fs.writeFileSync(path.resolve(__dirname,'../../../../docs/experiments/frontend-defect-diagnosis-v2/results/extra.json'),JSON.stringify({cases:rows,errors},null,2));
  console.log(rows);console.log('Extra checks:',rows.length,'pageerrors:',errors.length);
 }finally{await browser.close();}
})().catch(e=>{console.error(e);process.exit(1)});
