/* Localize the newly observed boundary mismatch on the untouched product. */
const fs = require('node:fs');
const path = require('node:path');
const crypto = require('node:crypto');
const { chromium } = require(process.env.PLAYWRIGHT_MODULE || 'playwright');
(async () => {
 const browser = await chromium.launch({headless:true,channel:'msedge'});
 try {
  const page=await browser.newPage({viewport:{width:1920,height:1080}});
  const base='http://127.0.0.1:15115';
  const sourceResponse=await page.request.get(base+'/js/pages/layout.js');
  const source=await sourceResponse.text();
  const line=source.split(/\r?\n/).findIndex(s=>s.includes('setCurrent((current ?? sections[0]).section.id)'));
  if(line<0)throw new Error('Decision line not found');
  const session=await page.context().newCDPSession(page);
  const scripts=new Map(),pauses=[];
  await session.send('Debugger.enable');
  session.on('Debugger.scriptParsed',e=>scripts.set(e.scriptId,e.url));
  session.on('Debugger.paused',async e=>{
   try {
    const frame=e.callFrames[0];
    const evaluated=await session.send('Debugger.evaluateOnCallFrame',{
     callFrameId:frame.callFrameId,returnByValue:true,
     expression:`({atBottom,selectedId:current?.section?.id,hash:location.hash,scrollY,
      height:innerHeight,documentHeight:document.documentElement.scrollHeight,
      remainingScroll:document.documentElement.scrollHeight-innerHeight-scrollY,
      targetTop:document.getElementById(location.hash.slice(1))?.getBoundingClientRect().top,
      targetOffset:getComputedStyle(document.getElementById(location.hash.slice(1))).scrollMarginTop})`
    });
    pauses.push({frames:e.callFrames.map(f=>({function:f.functionName||'(callback)',line:f.location.lineNumber+1,url:scripts.get(f.location.scriptId)})),state:evaluated.result.value});
   } finally {await session.send('Debugger.resume');}
  });
  await page.goto(base+'/privacy');await page.waitForTimeout(700);
  await session.send('Debugger.setBreakpointByUrl',{urlRegex:'.*/js/pages/layout\\.js(?:\\?.*)?$',lineNumber:line,
   condition:'location.hash === "#privacy-section-17" && atBottom'});
  await page.locator('.privacy-anchor a[href="#privacy-section-17"]').click();
  const samples=[];
  for(const [delay,label] of [[300,300],[700,1000],[500,1500]]){
   await page.waitForTimeout(delay);
   samples.push({afterMs:label,...await page.evaluate(()=>({hash:location.hash,scrollY,
    current:[...document.querySelectorAll('.privacy-anchor [aria-current="true"]')].map(n=>n.hash)}))});
  }
  const result={recordedUTC:new Date().toISOString(),baseline:'2b0a1e8d63fb44310c5644e15690d8eb268be494',
   browser:browser.version(),viewport:{width:1920,height:1080},breakpointLine:line+1,
   sourceSHA256:crypto.createHash('sha256').update(source).digest('hex'),samples,pauses};
  if(!pauses.length)throw new Error('No actual conditional debugger pause');
  fs.writeFileSync(path.resolve(__dirname,'../../../../docs/experiments/frontend-defect-diagnosis-v2/results/trace.json'),JSON.stringify(result,null,2));
  console.log(JSON.stringify(result,null,2));
 } finally {await browser.close();}
})().catch(e=>{console.error(e);process.exit(1)});
