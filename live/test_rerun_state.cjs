'use strict';
const {chromium}=require('playwright'),assert=require('node:assert/strict'),path=require('node:path'),{spawn}=require('node:child_process');
const inputs=path.resolve(process.argv[2]),before=process.env.SECTION_BEFORE_SERVER;
const delay=ms=>new Promise(r=>setTimeout(r,ms));
(async()=>{
 const server=spawn(process.env.PYTHON||'python',[before||path.join(__dirname,'server.py'),'--inputs',inputs,'--port','0'],{env:{...process.env,PYTHONUNBUFFERED:'1',OMP_NUM_THREADS:'1',MKL_NUM_THREADS:'1',OPENBLAS_NUM_THREADS:'1'},stdio:['ignore','pipe','pipe']});
 let output='',browser;server.stdout.on('data',b=>{output+=b;process.stdout.write(b)});server.stderr.on('data',b=>process.stderr.write(b));
 try{
  let base;for(let i=0;i<600;i++){let m=output.match(/Section research viewer: (http:\/\/127\.0\.0\.1:\d+)/);if(m){base=m[1];break}assert.equal(server.exitCode,null);await delay(100)}assert.ok(base);
  browser=await chromium.launch({executablePath:process.env.CHROMIUM||'/usr/bin/chromium',headless:true,args:['--no-sandbox','--disable-gpu','--disable-dev-shm-usage',...(process.env.SINGLE_PROCESS?['--single-process']:[])]});
  const c=await browser.newContext({viewport:{width:1280,height:720}}),p=await c.newPage(),errors=[],offhost=[];p.on('pageerror',e=>errors.push(e.message));p.on('request',r=>{if(/^https?:/.test(r.url())&&!r.url().startsWith(base+'/'))offhost.push(r.url())});
  const status=async()=>await (await c.request.get(base+'/status')).json();
  await p.goto(base);await p.locator('.panel').first().waitFor({timeout:90000});await p.locator('#analyze').click();
  await p.waitForURL('**/result?id=*',{timeout:960000});await p.waitForFunction(()=>!document.querySelector('#workspace').hidden&&M.prediction&&document.querySelector('#prediction').getAttribute('aria-pressed')==='true',undefined,{timeout:90000});
  const old=await status();assert.equal(old.state,'complete');assert.equal(old.metrics.prediction_sha256,'45afac16d095734d1197f9d8a5e771ee5267385a2bd3858c1f6c9ee29f8459b6');
  const resultURL=p.url();assert.ok((await p.locator('#result-summary').textContent()).includes('Current run'));
  await p.locator('#analyze').click();
  if(before){
    await p.waitForFunction(()=>document.querySelector('#analysis-status').textContent.includes('elapsed')&&document.querySelector('#analyze').disabled,undefined,{timeout:90000});
    assert.ok(p.url().includes('/result?id='));assert.equal(await p.locator('#prediction').isVisible(),true);assert.ok((await p.locator('#result-summary').textContent()).includes('Current run'));
    console.log('BEFORE: a real second Analyze starts but stale model mask and Current run label remain visible on the previous result page.');
    await p.locator('#cancel').click();await p.waitForFunction(()=>document.querySelector('#analysis-status').textContent.includes('Analysis cancelled'));
    assert.equal(await p.locator('#prediction').isVisible(),true);assert.ok((await p.locator('#result-summary').textContent()).includes('Current run'));
    console.log('BEFORE: after real cancellation, previous result remains mislabeled Current run.');return;
  }
  await p.waitForURL('**/?case=BRATS_075',{timeout:90000});
  await p.waitForFunction(()=>!document.querySelector('#workspace').hidden&&!M.prediction&&document.querySelector('#analysis-status').textContent.includes('elapsed'),undefined,{timeout:90000});
  const next=await status();assert.notEqual(next.id,old.id);assert.equal(next.state,'running');
  assert.ok(await p.locator('#prediction').isHidden());assert.equal(await p.locator('#result-summary').count(),0);
  await p.locator('#cancel').click();await p.waitForFunction(()=>document.querySelector('#analysis-status').textContent.includes('Analysis cancelled')&&!document.querySelector('#analyze').disabled,undefined,{timeout:90000});
  assert.equal((await status()).state,'cancelled');assert.ok(await p.locator('#prediction').isHidden());assert.equal((await c.request.get(resultURL)).status(),404);assert.equal((await c.request.get(base+'/result?id='+next.id)).status(),404);
  assert.deepEqual(errors,[]);assert.deepEqual(offhost,[]);
  console.log('AFTER: completed actual CPU result, rerun switches to clean original MRI, second actual run cancelled; neither stale nor cancelled result URL is returned; no false current result or score.');
 }finally{if(browser)await browser.close();server.kill('SIGINT');await new Promise(r=>{if(server.exitCode!==null)r();else{server.once('exit',r);setTimeout(()=>{server.kill('SIGKILL');r()},6000).unref()}})}
})().catch(e=>{console.error(e);process.exitCode=1});
