const {chromium}=require('playwright'),assert=require('node:assert/strict'),fs=require('node:fs'),zlib=require('node:zlib'),crypto=require('node:crypto'),path=require('node:path'),{pathToFileURL}=require('node:url');
const file=path.resolve(process.argv[2]),html=fs.readFileSync(file,'utf8');
const m=JSON.parse(html.match(/id="meta-0"[^>]*>([^<]+)<\/script>/)[1]);
const raw=zlib.gunzipSync(Buffer.from(html.match(/id="payload-0"[^>]*>([^<]+)<\/script>/)[1],'base64'));
assert.equal(m.case,'BRATS_342');assert.equal(m.scores.length,6);assert.equal(crypto.createHash('sha256').update(raw).digest('hex'),m.sha256);
const n=m.dims.reduce((a,b)=>a*b,1);assert.equal(raw.length,n*11);
(async()=>{
 const launch=()=>chromium.launch({executablePath:process.env.CHROMIUM||'/usr/bin/chromium',headless:true,args:['--no-sandbox','--disable-gpu','--disable-dev-shm-usage',...(process.env.SINGLE_PROCESS?['--single-process']:[])]});
 for(const mobile of [false,true]){
  const br=await launch();try{
   const c=await br.newContext({viewport:mobile?{width:390,height:844}:{width:1440,height:900},hasTouch:mobile,isMobile:mobile,deviceScaleFactor:1});
   const p=await c.newPage(),errs=[],network=[];p.on('pageerror',e=>errs.push(e.message));p.on('request',r=>{if(/^https?:/.test(r.url()))network.push(r.url())});
   await p.goto(pathToFileURL(file).href,{timeout:90000});await p.locator('.panel').first().waitFor({timeout:90000});
   const act=l=>mobile?l.tap():l.click(),read=()=>p.locator('.slice input').evaluateAll(es=>es.map(e=>+e.value-1));
   assert.equal(await p.locator('#condition').inputValue(),'2');assert.ok(await p.locator('#study-picker').isHidden());assert.ok(await p.locator('#study-id').isVisible());assert.deepEqual(await read(),[m.focus[2],m.focus[1],m.focus[0]]);
   await act(p.getByRole('button',{name:'Next Axial slice'}));const locked=await read(),p0=[locked[2],locked[1],locked[0]];
   await p.locator('#mod').selectOption({index:1});
   for(let mode=0;mode<=7;mode++){
    await p.locator('#condition').selectOption(String(mode));if(mode<2){assert.ok(await p.locator('#errors').isDisabled());assert.ok(await p.locator('#error-legend').isHidden());}
    assert.deepEqual(await read(),locked);assert.equal(await p.locator('#mod').inputValue(),'T1');
    if(mode>=2)assert.ok((await p.locator('#score').textContent()).includes(m.scores[mode-2].toFixed(3)));
    else assert.ok((await p.locator('#score').textContent()).includes(mode===1?'Reference annotation':'no overlay'));
    const pixels=await p.evaluate(()=>views.map(v=>{const w=v.buf.width,h=v.buf.height,d=v.ctx.getImageData(0,0,w,h).data,out=[];for(let y=0;y<h;y+=5)for(let x=0;x<w;x+=5)for(let c=0;c<3;c++)out.push(d[4*(x+w*y)+c]);return out}));
    for(const [k,[a,b]] of [[0,[0,1]],[1,[0,2]],[2,[1,2]]]){
      const w=m.dims[a],h=m.dims[b];for(let y=0;y<h;y+=5)for(let x=0;x<w;x+=5){
        const pt=p0.slice();pt[a]=w-1-x;pt[b]=h-1-y;const q=pt[0]+m.dims[0]*(pt[1]+m.dims[1]*pt[2]),g=Math.max(0,raw[n+q]-.5);
        const color=mode&&raw[(3+mode)*n+q]?(mode===1?[255,156,65]:[110,188,230]):null;
        for(let c=0;c<3;c++)assert.ok(Math.abs(pixels[k][3*(x/5+Math.ceil(w/5)*(y/5))+c]-(color?.[c]!==undefined?.43*g+.57*color[c]:g))<=1);
      }
    }
   }
   const witnessed={overlap:0,missed:0,extra:0};
   await p.locator('#condition').selectOption('2');
   await act(p.locator('#errors'));assert.equal(await p.locator('#errors').getAttribute('aria-pressed'),'true');assert.ok(await p.locator('#error-legend').isVisible());
   for(let mode=2;mode<=7;mode++){
     await p.locator('#condition').selectOption(String(mode));assert.equal(await p.locator('#errors').getAttribute('aria-pressed'),'true');assert.deepEqual(await read(),locked);
     const pixels=await p.evaluate(()=>views.map(v=>{const w=v.buf.width,h=v.buf.height,d=v.ctx.getImageData(0,0,w,h).data,out=[];for(let y=0;y<h;y+=5)for(let x=0;x<w;x+=5)for(let c=0;c<3;c++)out.push(d[4*(x+w*y)+c]);return out}));
     for(const [k,[a,b]] of [[0,[0,1]],[1,[0,2]],[2,[1,2]]]){
       const w=m.dims[a],h=m.dims[b];
       for(let y=0;y<h;y+=5)for(let x=0;x<w;x+=5){
         const pt=p0.slice();pt[a]=w-1-x;pt[b]=h-1-y;const q=pt[0]+m.dims[0]*(pt[1]+m.dims[1]*pt[2]),g=Math.max(0,raw[n+q]-.5);
         const truth=!!raw[4*n+q],pred=!!raw[(3+mode)*n+q];const name=truth?(pred?'overlap':'missed'):(pred?'extra':null);
         const color=name==='overlap'?[157,198,178]:name==='missed'?[255,172,100]:name==='extra'?[110,188,230]:null;
         if(name)witnessed[name]++;
         for(let c=0;c<3;c++)assert.ok(Math.abs(pixels[k][3*(x/5+Math.ceil(w/5)*(y/5))+c]-(color?.[c]!==undefined?.43*g+.57*color[c]:g))<=1);
       }
     }
   }
   assert.ok(Object.values(witnessed).every(n=>n>0),JSON.stringify(witnessed));
   await p.locator('#condition').selectOption('1');assert.ok(await p.locator('#errors').isDisabled());assert.ok(await p.locator('#error-legend').isHidden());
   await p.locator('#condition').selectOption('2');assert.equal(await p.locator('#errors').getAttribute('aria-pressed'),'false');
   await act(p.locator('#errors'));assert.ok(await p.locator('#error-legend').isVisible());
   await act(p.getByRole('button',{name:'Reset view'}));assert.deepEqual(await read(),[m.focus[2],m.focus[1],m.focus[0]]);assert.equal(await p.locator('#condition').inputValue(),'2');assert.equal(await p.locator('#errors').getAttribute('aria-pressed'),'false');assert.ok(await p.locator('#error-legend').isHidden());
   assert.ok(await p.evaluate(()=>document.documentElement.scrollWidth<=innerWidth));await act(p.locator('footer summary'));assert.match(await p.locator('#credit').innerText(),/De-identified public research MRI/);assert.equal(await p.locator('footer a').filter({hasText:'Matched training protocol'}).getAttribute('href'),'https://github.com/Lukietoo/section-mri/pull/1');assert.deepEqual(errs,[]);assert.deepEqual(network,[]);
   console.log((mobile?'Touch 390':'Desktop 1440')+' fixed case, eight standard overlays and six error overlays with real canvas pixel checks passed; overlap, missed, extra, source modality, legend/reset verified.')
  }finally{await br.close()}
 }
})().catch(e=>{console.error(e);process.exitCode=1})
