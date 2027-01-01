'use strict';
// Actual local Chromium source preview and route guards. Never press Analyze.
const {chromium}=require('playwright'),assert=require('node:assert/strict'),path=require('node:path');
const {spawn}=require('node:child_process');
const inputs=path.resolve(process.argv[2]||'evaluation-input'),capture=process.env.SECTION_CAPTURE_DIR;
const delay=ms=>new Promise(r=>setTimeout(r,ms));
(async()=>{
 const server=spawn(process.env.PYTHON||'python',[path.join(__dirname,'server.py'),'--inputs',inputs,'--port','0'],
  {env:{...process.env,PYTHONUNBUFFERED:'1',OMP_NUM_THREADS:'1',MKL_NUM_THREADS:'1',OPENBLAS_NUM_THREADS:'1'},stdio:['ignore','pipe','pipe']});
 let out='',browser;server.stdout.on('data',d=>{out+=d;process.stdout.write(d)});server.stderr.on('data',d=>process.stderr.write(d));
 try{
  let base;
  for(let i=0;i<600;i++){
   const m=out.match(/Section research viewer: (http:\/\/127\.0\.0\.1:\d+)/);if(m){base=m[1];break;}
   assert.equal(server.exitCode,null);await delay(100);
  }
  assert.ok(base);
  browser=await chromium.launch({executablePath:process.env.CHROMIUM||'/usr/bin/chromium',headless:true,args:['--no-sandbox','--disable-gpu','--disable-dev-shm-usage']});
  const errors=[],remote=[];
  for(const [width,height,touch] of [[1440,900,false],[1280,720,false],[1024,768,false],[390,844,true]]){
   const ctx=await browser.newContext({viewport:{width,height},isMobile:touch,hasTouch:touch,deviceScaleFactor:1});
   const p=await ctx.newPage();p.on('pageerror',e=>errors.push(e.message));
   p.on('request',r=>{if(/^https?:/.test(r.url())&&!r.url().startsWith(base+'/'))remote.push(r.url())});
   await p.goto(base);await p.waitForFunction(()=>!document.querySelector('#workspace').hidden&&raw,undefined,{timeout:90000});
   assert.equal(await p.locator('.panel').count(),3);
   assert.ok(await p.locator('#prediction').isHidden());
   assert.equal(await p.locator('#analyze').isEnabled(),true);
   assert.ok(await p.evaluate(()=>M.case==='BRATS_075'&&!M.prediction&&raw.length===5*N));
   const action=l=>touch?l.tap():l.click();
   await action(p.locator('#mask'));assert.equal(await p.locator('#mask').getAttribute('aria-pressed'),'true');
   await p.locator('#mod').selectOption({index:3});assert.equal(await p.locator('#mod').inputValue(),'T2');
   const previous=await p.locator('.slice input').first().inputValue();
   await action(p.getByRole('button',{name:'Next Axial slice'}));assert.equal(+await p.locator('.slice input').first().inputValue(),+previous+1);
   await action(p.locator('#reset'));assert.equal(await p.locator('#mod').inputValue(),'FLAIR');
   assert.ok(await p.locator('#prediction').isHidden());
   const geom=await p.evaluate(()=>{
    const br=s=>document.querySelector(s).getBoundingClientRect();
    return {resetBottom:br('#reset').bottom,footerBottom:br('footer span').bottom,scrollWidth:document.documentElement.scrollWidth,innerWidth};
   });
   assert.ok(geom.scrollWidth<=width);
   if(!touch){assert.ok(geom.resetBottom<=height,JSON.stringify(geom));assert.ok(geom.footerBottom<=height,JSON.stringify(geom))}
   assert.equal((await (await ctx.request.get(base+'/status')).json()).state,'idle');
   const bad=(data,origin=base)=>ctx.request.post(base+'/analyze',{headers:{Origin:origin,'Content-Type':'application/json'},data});
   assert.equal((await bad({case:'../../etc/passwd'})).status(),400);
   assert.equal((await bad({case:'BRATS_075'},'https://example.invalid')).status(),403);
   assert.equal((await ctx.request.get(base+'/result?id='+'0'.repeat(32))).status(),404);
   assert.equal((await (await ctx.request.get(base+'/status')).json()).state,'idle');
   if(capture)await p.screenshot({path:path.join(capture,'source-only-'+width+'.png')});
   console.log('PASS recovered actual source-only browser '+width+'x'+height+' '+JSON.stringify(geom));
   await ctx.close();
  }
  assert.deepEqual(errors,[]);assert.deepEqual(remote,[]);
  console.log('PASS actual source controls and route guards across four viewports; no Analyze or ONNX inference, no page errors/off-host browser requests.');
 }finally{if(browser)await browser.close();server.kill('SIGINT')}
})().catch(e=>{console.error(e);process.exitCode=1});
