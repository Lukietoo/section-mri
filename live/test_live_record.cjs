'use strict';
const {chromium}=require('playwright');
const assert=require('node:assert/strict'), path=require('node:path'), fs=require('node:fs');
const {spawn}=require('node:child_process');
const zlib=require('node:zlib'), crypto=require('node:crypto');
const inputs=path.resolve(process.argv[2]||path.join(__dirname,'..','evaluation-input'));
const capture=process.env.SECTION_CAPTURE_DIR;
const expected={predicted_voxels:131623,reference_voxels:126609,intersection_voxels:119359,
  prediction_sha256:'45afac16d095734d1197f9d8a5e771ee5267385a2bd3858c1f6c9ee29f8459b6',
  model_sha256:'5304a90200c56e269d4f072f26da43a03cf24c138c8b74a466263a2d7a8971d7'};
const delay=ms=>new Promise(r=>setTimeout(r,ms));
(async()=>{
 const server=spawn(process.env.PYTHON||'python',[path.join(__dirname,'server.py'),'--inputs',inputs,'--port','0'],
  {env:{...process.env,PYTHONUNBUFFERED:'1',OMP_NUM_THREADS:'1',MKL_NUM_THREADS:'1',OPENBLAS_NUM_THREADS:'1'},stdio:['ignore','pipe','pipe']});
 let output='', browser;
 server.stdout.on('data',b=>{output+=b;process.stdout.write(b)});
 server.stderr.on('data',b=>{process.stderr.write(b)});
 try{
  let base;
  for(let i=0;i<300;i++){
   const m=output.match(/Section research viewer: (http:\/\/127\.0\.0\.1:\d+)/);if(m){base=m[1];break;}
   assert.equal(server.exitCode,null,'Server exited before binding');await delay(100);
  }
  assert.ok(base,'Server never started');
  browser=await chromium.launch({executablePath:process.env.CHROMIUM||'/usr/bin/chromium',headless:true,args:['--no-sandbox','--disable-gpu','--disable-dev-shm-usage']});
  const browserRequests=[], pageErrors=[];
  const ctx=await browser.newContext({viewport:{width:1440,height:900},deviceScaleFactor:1,recordVideo:{dir:path.resolve('live-recordings'),size:{width:1440,height:900}}});
  const trace=p=>{
    p.on('pageerror',e=>pageErrors.push(e.message));
    p.on('request',req=>{if(/^https?:/.test(req.url())&&!req.url().startsWith(base+'/'))browserRequests.push(req.url())});
  };
  const p=await ctx.newPage();trace(p);
  // Capture cursor follows actual browser pointer events; no simulated state.
  await p.addInitScript(()=>document.addEventListener('DOMContentLoaded',()=>{const c=document.createElement('div');c.setAttribute('aria-hidden','true');c.style.cssText='position:fixed;left:-50px;top:-50px;width:14px;height:19px;pointer-events:none;z-index:10000;background:#fff;clip-path:polygon(0 0,0 90%,28% 65%,45% 100%,64% 91%,48% 60%,91% 60%);filter:drop-shadow(0 1px 1px black)';document.body.append(c);document.addEventListener('pointermove',e=>{c.style.left=e.clientX+'px';c.style.top=e.clientY+'px';});}));
  assert.equal((await (await ctx.request.get(base+'/status')).json()).state,'idle');
  const post=async(data,origin=base)=>ctx.request.post(base+'/analyze',{headers:{Origin:origin,'Content-Type':'application/json'},data});
  assert.equal((await post({case:'../../etc/passwd'})).status(),400);
  assert.equal((await post({case:'BRATS_075',extra:'upload'})).status(),400);
  assert.equal((await post({case:'BRATS_075'},'https://example.invalid')).status(),403);
  assert.equal((await ctx.request.get(base+'/segresnet.onnx')).status(),404);
  assert.equal((await ctx.request.get(base+'/result?id='+'0'.repeat(32))).status(),404);
  assert.equal((await (await ctx.request.get(base+'/status')).json()).state,'idle');
  await p.goto(base);
  await p.locator('.panel').first().waitFor({timeout:90_000});
  assert.equal(await p.locator('.panel').count(),3);
  assert.equal(await p.locator('#prediction').isHidden(),true);
  assert.ok(await p.evaluate(()=>!M.prediction && raw.length===N*5));
  await p.locator('#mask').click();assert.equal(await p.locator('#mask').getAttribute('aria-pressed'),'true');
  await p.locator('#mod').selectOption({index:2});assert.equal(await p.locator('#mod').inputValue(),'T1 + contrast');
  const previous=await p.locator('.slice input').first().inputValue();
  await p.getByRole('button',{name:'Next Axial slice'}).click();assert.equal(+await p.locator('.slice input').first().inputValue(),+previous+1);
  if(await p.locator('#live-study option').count()>1){
    await p.locator('#live-study').selectOption('BRATS_095');await p.waitForURL('**/?case=BRATS_095');
    await p.waitForFunction(()=>!document.querySelector('#workspace').hidden&&M.case==='BRATS_095');
    assert.ok(await p.locator('#prediction').isHidden());
    await p.locator('#live-study').selectOption('BRATS_075');await p.waitForURL('**/?case=BRATS_075');
    await p.waitForFunction(()=>!document.querySelector('#workspace').hidden&&M.case==='BRATS_075');
  }
  if(capture)await p.screenshot({path:path.join(capture,'01-source.png')});
  console.log('Source preview: actual local browser loaded all three linked planes; model output absent before Analyze.');
  await p.waitForTimeout(600);await p.locator('#analyze').click();
  await p.waitForFunction(()=>document.querySelector('#analysis-status').textContent.includes('elapsed')&&document.querySelector('#analyze').disabled,undefined,{timeout:15000});
  const running=await (await ctx.request.get(base+'/status')).json();
  assert.equal(running.state,'running');assert.equal(running.case,'BRATS_075');
  assert.equal(await p.locator('#prediction').isHidden(),true);
  assert.equal((await post({case:'BRATS_075'})).status(),409);
  if(capture)await p.screenshot({path:path.join(capture,'02-running.png')});
  console.log('Analyze: genuine CPU job active; duplicate refused; source navigator remains visible and no model mask is exposed.');
  await p.waitForURL('**/result?id=*',{timeout:960000});
  await p.waitForFunction(()=>!document.querySelector('#workspace').hidden&&M.prediction&&document.querySelector('#prediction').getAttribute('aria-pressed')==='true',undefined,{timeout:90_000});
  const done=await (await ctx.request.get(base+'/status')).json();
  assert.equal(done.state,'complete');assert.equal(done.case,'BRATS_075');assert.equal(done.id,running.id);
  assert.ok(done.elapsed_s>0&&done.metrics.predicted_voxels>=0);
  assert.equal(done.metrics.model_sha256,expected.model_sha256);
  assert.equal(done.metrics.reference_voxels,expected.reference_voxels);
  if(process.env.SECTION_EXPECT_EXACT==='1'){
    for(const key of Object.keys(expected))assert.equal(done.metrics[key],expected[key],key);
    assert.ok(Math.abs(done.metrics.dice-0.9244322934415564)<1e-12);
  }
  const check=await p.evaluate(async()=>{
    const n=N, pred=raw.slice(5*n,6*n),ref=raw.slice(4*n,5*n);
    let count=0,rcount=0,intersection=0;
    for(let i=0;i<n;i++){if(pred[i])count++;if(ref[i])rcount++;if(pred[i]&&ref[i])intersection++;}
    const hash=Array.from(new Uint8Array(await crypto.subtle.digest('SHA-256',pred)),v=>v.toString(16).padStart(2,'0')).join('');
    const pixels=views.map(v=>Array.from(v.ctx.getImageData(0,0,v.buf.width,v.buf.height).data));
    let checked=0;
    for(let a=0;a<3;a++){const v=views[a],w=v.buf.width,h=v.buf.height;
      for(let y=0;y<h;y+=5)for(let x=0;x<w;x+=5){
        const point=pos.slice();point[v.a.h]=w-1-x;point[v.a.v]=h-1-y;
        const q=idx(point),g=Math.max(0,raw[q]-.5),c=pred[q]?[110,188,230]:null;
        for(let k=0;k<3;k++)if(Math.abs(pixels[a][4*(x+w*y)+k]-(c?.[k]!==undefined?.43*g+.57*c[k]:g))>1)throw Error('Displayed mask pixel differs');
        checked++;
      }
    }
    return {count,rcount,intersection,hash,checked,case:M.case,geometry:M.orientation,sha:M.sha256};
  });
  assert.equal(check.count,done.metrics.predicted_voxels);assert.equal(check.rcount,done.metrics.reference_voxels);
  assert.equal(check.intersection,done.metrics.intersection_voxels);
  assert.equal(check.case,'BRATS_075');assert.equal(check.geometry,'RAS');
  if(process.env.SECTION_GALLERY){
    const source=fs.readFileSync(process.env.SECTION_GALLERY,'utf8');
    const m=JSON.parse(source.match(/id="meta-0"[^>]*>([^<]+)<\/script>/)[1]);
    const raw=zlib.gunzipSync(Buffer.from(source.match(/id="payload-0"[^>]*>([^<]+)<\/script>/)[1],'base64'));
    const n=m.dims.reduce((a,b)=>a*b,1);
    assert.equal(m.case,'BRATS_075');
    assert.equal(check.hash,crypto.createHash('sha256').update(raw.subarray(5*n,6*n)).digest('hex'));
    console.log('Fresh cropped browser prediction exactly equals earlier offline gallery mask bytes.');
  }
  if(capture)await p.screenshot({path:path.join(capture,'03-result.png')});
  await p.waitForTimeout(800);await p.locator('#mask').click();assert.equal(await p.locator('#mask').getAttribute('aria-pressed'),'true');
  assert.equal(await p.locator('#prediction').getAttribute('aria-pressed'),'false');await p.waitForTimeout(500);
  await p.locator('#prediction').click();assert.equal(await p.locator('#prediction').getAttribute('aria-pressed'),'true');
  assert.ok(await p.evaluate(()=>document.documentElement.scrollWidth<=innerWidth));
  assert.equal(await p.locator('#analyze').isEnabled(),true);
  await p.waitForTimeout(1200);const resultURL=p.url();
  console.log('Real inference result:',JSON.stringify(done));
  console.log('Browser overlay/source verification:',JSON.stringify(check));
  await ctx.close();
  const mobile=await browser.newContext({viewport:{width:390,height:844},isMobile:true,hasTouch:true,deviceScaleFactor:1});
  const t=await mobile.newPage();trace(t);
  await t.goto(resultURL);await t.waitForFunction(()=>!document.querySelector('#workspace').hidden&&M.prediction,undefined,{timeout:90000});
  await t.waitForFunction(()=>document.querySelector('#prediction').getAttribute('aria-pressed')==='true');
  await t.locator('#mask').tap();assert.equal(await t.locator('#mask').getAttribute('aria-pressed'),'true');
  await t.locator('#prediction').tap();assert.equal(await t.locator('#prediction').getAttribute('aria-pressed'),'true');
  await t.locator('#mod').selectOption({index:3});
  assert.equal(await t.locator('#mod').inputValue(),'T2');
  assert.ok(await t.evaluate(()=>document.documentElement.scrollWidth<=innerWidth));
  if(capture)await t.screenshot({path:path.join(capture,'04-touch.png')});
  await mobile.close();
  assert.deepEqual(browserRequests,[]);assert.deepEqual(pageErrors,[]);
  console.log('PASS: desktop real Analyze -> running -> verified model overlay; same result opened and used on 390px touch emulation; no page errors or off-host browser requests.');
 }finally{
  if(browser)await browser.close();
  server.kill('SIGINT');
  await new Promise(resolve=>{if(server.exitCode!==null)resolve();else{server.once('exit',resolve);setTimeout(()=>{server.kill('SIGKILL');resolve()},6000).unref()}});
 }
})().catch(e=>{console.error(e);process.exitCode=1});
