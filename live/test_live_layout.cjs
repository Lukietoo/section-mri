'use strict';
// Layout-only regression: reuse the independently saved, byte-identical BRATS_075
// prediction from the earlier evaluation. The real Analyze flow is test_live.cjs.
// Never present this harness as a live inference run.
const {chromium}=require('playwright'),assert=require('node:assert/strict'),path=require('node:path');
const {spawn}=require('node:child_process');
const inputs=path.resolve(process.argv[2]||'evaluation-input');
const predictions=path.resolve(process.argv[3]||'evaluation-output');
const capture=process.env.SECTION_CAPTURE_DIR;
const py=`
import sys,time
from pathlib import Path
sys.path.insert(0,sys.argv[1])
from server import Analysis,Server,render_result
state=Analysis(Path(sys.argv[2]))
meta,encoded,metrics=render_result(Path(sys.argv[2]),Path(sys.argv[3]),'BRATS_075')
assert metrics['prediction_sha256']=='45afac16d095734d1197f9d8a5e771ee5267385a2bd3858c1f6c9ee29f8459b6'
ident='1'*32
state.result=(ident,meta,encoded)
state.job=dict(id=ident,case='BRATS_075',state='complete',stage='Layout fixture: same exact prior result',start=time.monotonic(),elapsed_s=204,metrics=metrics)
server=Server(('127.0.0.1',0),state)
print('Local layout-only test: '+server.origin,flush=True)
try:server.serve_forever()
except KeyboardInterrupt:pass
finally:server.server_close()
`;
(async()=>{
 const child=spawn(process.env.PYTHON||'python',['-u','-c',py,__dirname,inputs,predictions],
                  {env:{...process.env,OMP_NUM_THREADS:'1',MKL_NUM_THREADS:'1',OPENBLAS_NUM_THREADS:'1'},stdio:['ignore','pipe','pipe']});
 let buf='',b;
 child.stdout.on('data',d=>{buf+=d;process.stdout.write(d)});
 child.stderr.on('data',d=>process.stderr.write(d));
 try{
  let base;
  for(let i=0;i<900;i++){
   const m=buf.match(/Local layout-only test: (http:\/\/127\.0\.0\.1:\d+)/);if(m){base=m[1];break}
   assert.equal(child.exitCode,null);await new Promise(r=>setTimeout(r,100))
  }
  assert.ok(base);
  b=await chromium.launch({executablePath:process.env.CHROMIUM||'/usr/bin/chromium',headless:true,args:['--no-sandbox','--disable-gpu','--disable-dev-shm-usage']});
  for(const [width,height] of [[1440,900],[1280,720],[1024,768]]){
   const p=await b.newPage({viewport:{width,height}});
   await p.goto(base+'/result?id='+'1'.repeat(32));
   await p.waitForFunction(()=>!document.querySelector('#workspace').hidden&&document.querySelector('#prediction').getAttribute('aria-pressed')==='true');
   const geom=await p.evaluate(()=>{
    const br=s=>document.querySelector(s).getBoundingClientRect();
    return {resetBottom:br('#reset').bottom,footerBottom:br('footer span').bottom,viewHeight:innerHeight,scrollWidth:document.documentElement.scrollWidth,innerWidth};
   });
   assert.ok(geom.resetBottom<=height,JSON.stringify(geom));
   assert.ok(geom.footerBottom<=height,JSON.stringify(geom));
   assert.ok(geom.scrollWidth<=width);
   if(capture)await p.screenshot({path:path.join(capture,'layout-only-result-'+width+'.png')});
   await p.close(); console.log('PASS layout only: '+width+'x'+height+' '+JSON.stringify(geom));
  }
 }finally{if(b)await b.close();child.kill('SIGINT')}
})().catch(e=>{console.error(e);process.exitCode=1});
