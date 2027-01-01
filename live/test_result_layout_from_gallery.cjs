'use strict';
// Layout-only verification with the earlier static gallery's byte-identical BRATS_075
// volume. Explicitly label as a fixture, remove live script and never run Analyze.
const {chromium}=require('playwright'),assert=require('node:assert/strict'),path=require('node:path'),fs=require('node:fs'),os=require('node:os');
const {spawnSync}=require('node:child_process'),{pathToFileURL}=require('node:url');
const gallery=path.resolve(process.argv[2]||'Section-MRI-Gallery.html'),capture=process.env.SECTION_CAPTURE_DIR;
const py=`
import sys,json,re,base64,gzip,hashlib
from pathlib import Path
sys.path.insert(0,sys.argv[1])
from server import page
gallery=Path(sys.argv[2]).read_text()
meta=json.loads(re.search(r'id="meta-0"[^>]*>([^<]+)</script>',gallery).group(1))
encoded=re.search(r'id="payload-0"[^>]*>([^<]+)</script>',gallery).group(1)
raw=gzip.decompress(base64.b64decode(encoded))
assert meta['case']=='BRATS_075' and hashlib.sha256(raw).hexdigest()=='bef9e07b9a2986ef44d7741d3b803b8302d2924731bf3d7f8be8b90eb19df032'
n=meta['dims'][0]*meta['dims'][1]*meta['dims'][2]
assert hashlib.sha256(raw[5*n:]).hexdigest()=='89f5c1df97adb1524b33b8ac7be67610fec09db7aac421bd5d4b5e381a11e2d6'
txt=page(meta,encoded,('BRATS_075',),'1'*32).decode()
txt=txt.replace('Research MRI · local CPU inference','Research MRI · layout-only fixture')
txt=txt.replace('Locally computed</p>','Stored mask · layout test</p>').replace('Current run:','Stored prediction:')
txt=txt.replace('<button id="analyze">Analyze again</button>','<button id="analyze" disabled>Analyze (fixture)</button>')
txt=txt.replace('<script src="/live.js" data-result="'+('1'*32)+'"></script>','')
Path(sys.argv[3]).write_text(txt)
print('Layout fixture exact historical packed and mask SHA verified, no inference.')
`;
(async()=>{
 const temp=fs.mkdtempSync(path.join(os.tmpdir(),'section-layout-only-')),f=path.join(temp,'fixture.html');
 let b;
 try{
  const proc=spawnSync(process.env.PYTHON||'python',['-c',py,__dirname,gallery,f],{env:{...process.env,OPENBLAS_NUM_THREADS:'1'},encoding:'utf8'});
  if(proc.status!==0)throw Error(proc.stderr||proc.stdout);console.log(proc.stdout.trim());
  b=await chromium.launch({executablePath:process.env.CHROMIUM||'/usr/bin/chromium',headless:true,args:['--no-sandbox','--disable-gpu','--disable-dev-shm-usage']});
  for(const [width,height] of [[1440,900],[1280,720],[1024,768]]){
   const p=await b.newPage({viewport:{width,height}});await p.goto(pathToFileURL(f).href);
   await p.waitForFunction(()=>!document.querySelector('#workspace').hidden&&document.querySelector('#prediction').getAttribute('aria-pressed')==='true');
   const geom=await p.evaluate(()=>{
    const br=s=>document.querySelector(s).getBoundingClientRect();
    return {resetBottom:br('#reset').bottom,footerBottom:br('footer span').bottom,scrollWidth:document.documentElement.scrollWidth,innerWidth};
   });
   assert.ok(geom.resetBottom<=height&&geom.footerBottom<=height&&geom.scrollWidth<=width,JSON.stringify(geom));
   assert.equal(await p.locator('#analyze').isDisabled(),true);
   if(capture)await p.screenshot({path:path.join(capture,'layout-only-static-mask-'+width+'.png')});
   console.log('PASS layout-only stored mask '+width+'x'+height+' '+JSON.stringify(geom));await p.close();
  }
 }finally{if(b)await b.close();fs.rmSync(temp,{recursive:true,force:true})}
})().catch(e=>{console.error(e);process.exitCode=1});
