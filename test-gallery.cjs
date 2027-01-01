const {chromium}=require('playwright'),assert=require('node:assert/strict'),fs=require('fs'),zlib=require('zlib'),crypto=require('crypto'),{pathToFileURL}=require('url'),path=require('path');
const file=path.join(__dirname,'Section-MRI-Gallery.html'),src=fs.readFileSync(file,'utf8'),ids=JSON.parse(src.match(/id="catalog"[^>]*>([^<]+)<\/script>/)[1]);assert.deepEqual(ids,['BRATS_075','BRATS_095','BRATS_156','BRATS_238']);
const data=ids.map((id,i)=>{const m=JSON.parse(src.match(new RegExp('id="meta-'+i+'"[^>]*>([^<]+)</script>'))[1]),raw=zlib.gunzipSync(Buffer.from(src.match(new RegExp('id="payload-'+i+'"[^>]*>([^<]+)</script>'))[1],'base64'));assert.equal(m.case,id);assert.equal(crypto.createHash('sha256').update(raw).digest('hex'),m.sha256);assert.equal(raw.length,m.dims.reduce((a,b)=>a*b)*6);return {m,raw}});
(async()=>{const br=await chromium.launch({executablePath:process.env.CHROMIUM||'/usr/bin/chromium',headless:true,args:['--no-sandbox','--disable-gpu','--disable-dev-shm-usage']});
try{for(const mobile of [false,true]){
 const c=await br.newContext({viewport:mobile?{width:390,height:844}:{width:1440,height:900},isMobile:mobile,hasTouch:mobile,deviceScaleFactor:1}),p=await c.newPage(),errors=[],req=[];p.on('pageerror',e=>errors.push(e.message));p.on('request',r=>{if(/^https?:/.test(r.url()))req.push(r.url())});
 await p.goto(pathToFileURL(file).href,{timeout:90000});await p.locator('.panel').first().waitFor({timeout:90000});
 const action=l=>mobile?l.tap():l.click(),read=()=>p.locator('.slice input').evaluateAll(es=>es.map(e=>+e.value-1)),axes=[[0,1,2],[0,2,1],[1,2,0]];
 for(const i of [0,1,2,3,0]){
  const {m,raw}=data[i],n=m.dims.reduce((a,b)=>a*b,1);
  await p.locator('#study').selectOption({index:i});await p.waitForFunction(id=>document.querySelector('#study-id').textContent===id&&!document.querySelector('#workspace').hidden&&!document.querySelector('#study').disabled,ids[i],{timeout:90000});
  assert.equal(await p.locator('#mod').inputValue(),'FLAIR');assert.equal(await p.locator('#prediction').getAttribute('aria-pressed'),'false');assert.equal(await p.locator('#mask').getAttribute('aria-pressed'),'false');assert.equal(await p.locator('#opacity').inputValue(),'57');assert.deepEqual(await read(),[m.focus[2],m.focus[1],m.focus[0]]);
  const check=async mode=>{
   const pix=await p.evaluate(()=>views.map(v=>Array.from(v.ctx.getImageData(0,0,v.buf.width,v.buf.height).data)));
   for(let a=0;a<3;a++){const [h,v]=axes[a],w=m.dims[h],H=m.dims[v];for(let y=0;y<H;y+=5)for(let x=0;x<w;x+=5){
    const pt=m.focus.slice();pt[h]=w-1-x;pt[v]=H-1-y;const q=pt[0]+m.dims[0]*(pt[1]+m.dims[1]*pt[2]),g=Math.max(0,raw[q]-.5),color=mode===4&&raw[4*n+q]?[255,156,65]:mode===5&&raw[5*n+q]?[110,188,230]:null;
    for(let k=0;k<3;k++)assert.ok(Math.abs(pix[a][4*(x+w*y)+k]-(color?.[k]!==undefined?.43*g+.57*color[k]:g))<=1);
   }}
  };
  await check(0);await action(p.locator('#prediction'));await check(5);await action(p.locator('#mask'));await check(4);await action(p.getByRole('button',{name:'Next Axial slice'}));assert.equal((await read())[0],Math.min(m.dims[2]-1,m.focus[2]+1));await p.locator('#mod').selectOption({index:2});assert.equal(await p.locator('#mod').inputValue(),'T1 + contrast');assert.equal(await p.locator('.panel').count(),3);
 }
 assert.deepEqual(errors,[]);assert.deepEqual(req,[]);assert.ok(await p.evaluate(()=>document.documentElement.scrollWidth<=innerWidth));await c.close();console.log((mobile?'Touch390':'Desktop1440')+': all four studies plus return to first; correct source pixels, mask mapping, reset, slices and sequence; offline; passed.');
}
const bad=src.replace(/(id="payload-1"[^>]*>)[^<]+/,'$1AAAA');const temp=path.join(__dirname,'.bad-gallery.html');fs.writeFileSync(temp,bad);
try{const p=await br.newPage();await p.goto(pathToFileURL(temp).href,{timeout:90000});await p.locator('.panel').first().waitFor({timeout:90000});
await p.locator('#study').selectOption({index:1});await p.getByText('Study could not be opened.',{exact:false}).waitFor({timeout:90000});assert.ok(await p.locator('#workspace').isHidden());assert.ok(await p.locator('#mask').isDisabled());
await p.locator('#study').selectOption({index:2});await p.locator('.panel').first().waitFor({timeout:90000});assert.ok(await p.locator('#workspace').isVisible());assert.equal(await p.locator('#study-id').textContent(),ids[2]);console.log('One corrupt case fails closed and a separate valid case recovers.');await p.close()}finally{fs.rmSync(temp,{force:true})}
}finally{await br.close()}})().catch(e=>{console.error(e);process.exitCode=1});
