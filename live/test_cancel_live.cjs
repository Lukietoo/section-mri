'use strict';
const {chromium}=require('playwright'),assert=require('node:assert/strict'),path=require('node:path'),{spawn}=require('node:child_process');
const inputs=path.resolve(process.argv[2]);
const baseline=process.env.SECTION_BASELINE_SERVER;
const delay=ms=>new Promise(r=>setTimeout(r,ms));
const launch=()=>chromium.launch({executablePath:process.env.CHROMIUM||'/usr/bin/chromium',headless:true,args:['--no-sandbox','--disable-gpu','--disable-dev-shm-usage',...(process.env.SINGLE_PROCESS?['--single-process']:[])]});
(async()=>{
 const server=spawn(process.env.PYTHON||'python',[baseline||path.join(__dirname,'server.py'),'--inputs',inputs,'--port','0'],{env:{...process.env,PYTHONUNBUFFERED:'1',OMP_NUM_THREADS:'1',MKL_NUM_THREADS:'1',OPENBLAS_NUM_THREADS:'1'},stdio:['ignore','pipe','pipe']});
 let output='',browser;
 server.stdout.on('data',b=>{output+=b;process.stdout.write(b)});server.stderr.on('data',b=>process.stderr.write(b));
 try{
  let base;for(let i=0;i<600;i++){const m=output.match(/Section research viewer: (http:\/\/127\.0\.0\.1:\d+)/);if(m){base=m[1];break}assert.equal(server.exitCode,null);await delay(100)}assert.ok(base);
  let errors=[],offhost=[];
  const trace=p=>{p.on('pageerror',e=>errors.push(e.message));p.on('request',r=>{if(/^https?:/.test(r.url())&&!r.url().startsWith(base+'/'))offhost.push(r.url())})};
  browser=await launch();const c=await browser.newContext({viewport:{width:1440,height:900},deviceScaleFactor:1}),p=await c.newPage();trace(p);
  const status=async()=>await (await c.request.get(base+'/status')).json();
  const post=(url,data,origin=base)=>c.request.post(base+url,{data,headers:{Origin:origin,'Content-Type':'application/json'}});
  await p.goto(base);await p.locator('.panel').first().waitFor({timeout:90000});
  assert.equal(await p.locator('#prediction').isHidden(),true);
  await p.locator('#analyze').click();
  await p.waitForFunction(()=>document.querySelector('#analysis-status').textContent.includes('Running SegResNet on CPU')&&document.querySelector('#analyze').disabled,undefined,{timeout:90000});
  const first=await status();assert.equal(first.state,'running');
  await delay(1200);
  if(baseline){
    assert.equal(await p.locator('#cancel').count(),0);assert.equal(await p.locator('#analyze').isDisabled(),true);
    assert.equal((await post('/cancel',{id:first.id})).status(),404);
    console.log('BEFORE: original actual running Analyze has no cancel control or endpoint; analysis buttons remain disabled.');
    return;
  }
  assert.equal((await post('/cancel',{id:first.id},'https://example.invalid')).status(),403);
  assert.equal((await post('/cancel',{id:'../../etc/passwd'})).status(),400);
  assert.equal((await post('/cancel',{id:'0'.repeat(32)})).status(),409);
  assert.equal((await status()).state,'running');
  assert.equal(await p.locator('#cancel').isVisible(),true);
  assert.equal((await post('/analyze',{case:'BRATS_075'})).status(),409);
  await p.locator('#cancel').click();
  await p.waitForFunction(()=>document.querySelector('#analysis-status').textContent.includes('Analysis cancelled')&&!document.querySelector('#analyze').disabled,undefined,{timeout:90000});
  const cancelled=await status();assert.equal(cancelled.id,first.id);assert.equal(cancelled.state,'cancelled');assert.equal(await p.locator('#cancel').isHidden(),true);
  assert.equal((await c.request.get(base+'/result?id='+first.id)).status(),404);
  assert.equal(await p.locator('#prediction').isHidden(),true);
  assert.ok(!cancelled.metrics);
  console.log('AFTER: cancelled actual CPU inference and returned to source-only viewer; cancelled result 404; elapsed',cancelled.elapsed_s);
  // Restart via actual UI, prove stale cancel ID cannot stop fresh work.
  await p.locator('#analyze').click();
  await p.waitForFunction(()=>document.querySelector('#analysis-status').textContent.includes('Running SegResNet on CPU'),undefined,{timeout:90000});
  const second=await status();assert.notEqual(second.id,first.id);assert.equal((await post('/cancel',{id:first.id})).status(),409);
  assert.equal((await status()).id,second.id);assert.equal((await status()).state,'running');
  await p.waitForURL('**/result?id=*',{timeout:960000});
  await p.waitForFunction(()=>!document.querySelector('#workspace').hidden&&M.prediction&&document.querySelector('#prediction').getAttribute('aria-pressed')==='true',undefined,{timeout:90000});
  const done=await status();assert.equal(done.id,second.id);assert.equal(done.state,'complete');
  assert.equal(done.metrics.prediction_sha256,'45afac16d095734d1197f9d8a5e771ee5267385a2bd3858c1f6c9ee29f8459b6');
  assert.equal(done.metrics.predicted_voxels,131623);assert.equal(done.metrics.reference_voxels,126609);assert.equal(done.metrics.intersection_voxels,119359);
  assert.ok(Math.abs(done.metrics.dice-0.9244322934415564)<1e-12);
  const check=await p.evaluate(()=>{let count=0,ref=0,tp=0;for(let i=0;i<N;i++){const a=raw[4*N+i],b=raw[5*N+i];ref+=a;count+=b;tp+=a&b}return {count,ref,tp}});
  assert.deepEqual(check,{count:131623,ref:126609,tp:119359});
  await p.locator('#mask').click();assert.equal(await p.locator('#mask').getAttribute('aria-pressed'),'true');
  await p.locator('#prediction').click();assert.equal(await p.locator('#prediction').getAttribute('aria-pressed'),'true');
  console.log('Restarted actual CPU inference reached the expected native mask, exact SHA and overlay counts:',JSON.stringify(done));
  await browser.close();browser=null;
  // Separate actual touch-emulated session starts and cancels another real job.
  browser=await launch();const tctx=await browser.newContext({viewport:{width:390,height:844},hasTouch:true,isMobile:true,deviceScaleFactor:1}),t=await tctx.newPage();trace(t);
  await t.goto(base);await t.locator('.panel').first().waitFor({timeout:90000});await t.locator('#analyze').tap();
  await t.waitForFunction(()=>document.querySelector('#analysis-status').textContent.includes('Running SegResNet on CPU')&&!document.querySelector('#cancel').hidden,undefined,{timeout:90000});
  await delay(1000);await t.locator('#cancel').tap();
  await t.waitForFunction(()=>document.querySelector('#analysis-status').textContent.includes('Analysis cancelled')&&!document.querySelector('#analyze').disabled,undefined,{timeout:90000});
  assert.ok(await t.evaluate(()=>document.documentElement.scrollWidth<=innerWidth));assert.equal(await t.locator('#prediction').isHidden(),true);assert.deepEqual(errors,[]);assert.deepEqual(offhost,[]);
  console.log('PASS: touch 390 actual start/cancel, no horizontal overflow/browser errors/off-host requests; desktop start/cancel/restart and stale-ID rejection.');
 }finally{
  if(browser)await browser.close();
  server.kill('SIGINT');await new Promise(resolve=>{if(server.exitCode!==null)resolve();else{server.once('exit',resolve);setTimeout(()=>{server.kill('SIGKILL');resolve()},6000).unref()}});
 }
})().catch(e=>{console.error(e);process.exitCode=1});
