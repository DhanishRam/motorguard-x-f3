// Optional headless smoke test with a fresh Playwright context. No user profile.
import {spawn} from 'node:child_process';
import {createRequire} from 'node:module';
import {once} from 'node:events';
import assert from 'node:assert/strict';
const {chromium}=createRequire(import.meta.url)(process.env.PLAYWRIGHT_PACKAGE||'playwright');
const child=spawn(process.execPath,['service/bridge.mjs'],{env:{...process.env,MGX_MEMORY:'1',MGX_ARM:'1',MGX_PORT:'47875'},windowsHide:true,stdio:['ignore','pipe','inherit']});
let browser;
try{
 await Promise.race([once(child.stdout,'data'),once(child,'exit').then(()=>{throw Error('startup')})]);
 browser=await chromium.launch({channel:process.env.MGX_BROWSER||'chrome',headless:true});
 const page=await browser.newPage({viewport:{width:1280,height:900}});
 const errors=[];page.on('pageerror',e=>{console.error(e.message);errors.push(e.message)});
 page.on('console',e=>{if(e.type()==='error')console.error(e.text())});
 page.setDefaultTimeout(10000);
 await page.goto('http://127.0.0.1:47875/');
 await page.waitForFunction(()=>['S1','T3'].every(k=>
    document.getElementById('link'+k).textContent.includes('Frame')&&
    /[1-9][0-9]* acknowledged/.test(document.getElementById('stats'+k).textContent)&&
    document.getElementById('arm'+k).textContent.includes(k+' HOLD')),null,{timeout:30000});
 await page.waitForFunction(()=>!document.querySelector('#start').disabled);
 if(process.env.MGX_PREVIEW)await page.screenshot({path:process.env.MGX_PREVIEW});
 for(const board of ['S1','T3']){
   await page.uncheck('#power');
   await page.waitForFunction(k=>document.getElementById('arm'+k).textContent.includes('NO SUPPLY SIGNAL')&&
     document.getElementById('arm'+(k==='S1'?'T3':'S1')).textContent.includes('SUPPLY SENSED'),board);
   await page.check('#power');
   await page.waitForFunction(k=>document.getElementById('arm'+k).textContent.includes('SUPPLY SENSED'),board);
   await page.click('[data-op="select"]');
   await page.waitForFunction(k=>!document.getElementById('name').textContent.includes(k),board);
 }
 console.log('PASS both app supply toggles → ARM input → USART2 → RX USART1 display → browser, panel independence');
 await page.click('#link');
 await page.waitForFunction(()=>document.getElementById('linkS1').textContent.includes('No fresh data')&&
   document.getElementById('linkT3').textContent.includes('No fresh data'));
 await page.click('#link');
 await page.waitForFunction(()=>['S1','T3'].every(k=>document.getElementById('link'+k).textContent.includes('Frame')));
 console.log('PASS browser S1 + T3 → RX frames, receipts, disconnect/reconnect and both ARM HMI streams');
 await page.waitForFunction(()=>!document.querySelector('#start').disabled);
 await page.locator('#context summary').click();
 await page.locator('#example').click();await page.locator('#assess').click();
 assert.deepEqual(await page.locator('#advisories li').evaluateAll(xs=>xs.map(x=>x.value)),[37,44,54]);
 await page.locator('#readings').fill('{"panel":"T3","earthDeviceTrip":true}');
 await page.locator('#assess').click();
 assert.equal(await page.locator('#advisories li').count(),0);
 await page.locator('#example').click();await page.locator('#assess').click();
 await page.locator('#context summary').click();
 await page.locator('#start').click();
 await page.locator('[data-op="confirm"]').click();
 await page.waitForFunction(()=>document.getElementById('status').textContent.includes('Running'));
 await page.waitForFunction(()=>document.getElementById('job').textContent.includes('After stop'));
 await page.waitForFunction(()=>document.getElementById('status').textContent.includes('Electrical idle · isolation unverified'));
 await page.locator('#lang').selectOption('1');
 assert.match(await page.locator('#status').textContent(),/बिजली अलग होने की पुष्टि नहीं/);
 await page.setViewportSize({width:360,height:740});
 await page.locator('[data-op="select"]').click();
 await page.waitForFunction(()=>document.getElementById('name').textContent.includes('T3'));
 await page.locator('#lang').selectOption('0');
 await page.locator('[data-op="local"]').click();
 await page.waitForFunction(()=>document.getElementById('status').textContent.includes('Running'));
 await page.locator('#issue').selectOption('partialCurrent');
 const test=page.locator('[data-op="ctTest"]'),reset=page.locator('[data-op="reset"]');
 await test.waitFor({state:'visible'});
 assert.equal(await reset.isDisabled(),true);
 await page.waitForFunction(()=>document.getElementById('alerts').textContent.includes('Unequal phase presence'));
 await test.click();
 await page.waitForFunction(()=>document.getElementById('status').textContent.includes('State unknown'));
 assert.equal(await reset.isDisabled(),true);
 await page.locator('#issue').selectOption('normal');
 await page.waitForFunction(()=>document.getElementById('issue').value==='normal');
 await test.click();
 await test.waitFor({state:'hidden'});
 assert.equal(await reset.isDisabled(),false);
 assert.equal(await page.locator('#start').isDisabled(),true);
 await reset.click();
 await page.waitForFunction(()=>!document.getElementById('alerts').textContent.includes('Unequal phase presence'));
 assert.match(await page.locator('#status').textContent(),/Electrical idle · isolation unverified/);
 await page.locator('#lang').selectOption('1');
 await page.locator('#q2').selectOption('missing');
 await page.waitForFunction(()=>document.getElementById('alerts').textContent.includes('टंकी'));
 assert.equal(await page.evaluate(()=>document.documentElement.scrollWidth>innerWidth),false);
 assert.equal(await page.locator('#advisories li').count(),0);
 assert.match(await page.locator('#sourceStatus').textContent(),/expired/);
 console.log('PASS supplemental site review, energy, water balance, seasonal limit, wrong panel and expiration');
 assert.deepEqual(errors,[]);
 console.log('PASS isolated headless browser, English review + litre completion, Hindi, T3 partial-current interlock and reference check before reset, missing tank, 360 px layout');
}finally{await browser?.close();child.kill()}


