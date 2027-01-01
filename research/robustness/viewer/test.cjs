const {chromium}=require('playwright');
const assert=require('node:assert/strict'),fs=require('node:fs'),zlib=require('node:zlib'),crypto=require('node:crypto'),path=require('node:path'),{pathToFileURL}=require('node:url');
const file=path.resolve(__dirname,'../../../Section-MRI-Robustness.html'),src=fs.readFileSync(file,'utf8');
const ids=JSON.parse(src.match(/id="catalog"[^>]*>([^<]+)<\/script>/)[1]);
assert.deepEqual(ids,['BRATS_157','BRATS_267','BRATS_218']);
const data=ids.map((id,i)=>{
 const m=JSON.parse(src.match(new RegExp('id="meta-'+i+'"[^>]*>([^<]+)</script>'))[1]);
 const raw=zlib.gunzipSync(Buffer.from(src.match(new RegExp('id="payload-'+i+'"[^>]*>([^<]+)</script>'))[1],'base64'));
 assert.equal(m.case,id);assert.equal(crypto.createHash('sha256').update(raw).digest('hex'),m.sha256);
 const N=m.dims.reduce((a,b)=>a*b,1);assert.equal(raw.length,N*8);
 for(let l=4;l<8;l++){let count=0;for(let j=l*N;j<(l+1)*N;j++)count+=raw[j];assert.equal(count,m.maskVoxelCounts[l-4]);}
 return {m,raw};
});
(async()=>{
 const launch=()=>chromium.launch({executablePath:process.env.CHROMIUM||'/usr/bin/chromium',headless:true,args:['--no-sandbox','--disable-gpu','--disable-dev-shm-usage',...(process.env.SINGLE_PROCESS?['--single-process']:[])]});
  for(const mobile of [false,true]){
   const br=await launch();try{
   const c=await br.newContext({viewport:mobile?{width:390,height:844}:{width:1440,height:900},isMobile:mobile,hasTouch:mobile,deviceScaleFactor:1});
   const p=await c.newPage(),errors=[],req=[];console.log('Opened '+(mobile?'touch':'desktop')+' browser');
   p.on('pageerror',e=>errors.push(e.message));p.on('request',r=>{if(/^https?:/.test(r.url()))req.push(r.url())});
   await p.goto(pathToFileURL(file).href,{timeout:90000});await p.locator('.panel').first().waitFor({timeout:90000});
   const act=locator=>mobile?locator.tap():locator.click();
   const read=()=>p.locator('.slice input').evaluateAll(es=>es.map(e=>+e.value-1));
   for(const i of [0,1,2,0]){
    const {m,raw}=data[i],N=m.dims.reduce((a,b)=>a*b,1);
    await p.locator('#study').selectOption({index:i});await p.waitForFunction(id=>document.querySelector('#study-id').textContent===id&&!document.querySelector('#workspace').hidden&&!document.querySelector('#study').disabled,ids[i],{timeout:90000});
    assert.equal(await p.locator('#condition').inputValue(),'2');assert.equal(await p.locator('#mod').inputValue(),'FLAIR');
    assert.deepEqual(await read(),[m.focus[2],m.focus[1],m.focus[0]]);
    await act(p.getByRole('button',{name:'Next Coronal slice'}));
    const locked=await read();const pos=[locked[2],locked[1],locked[0]];
    await p.locator('#mod').selectOption({index:3});assert.equal(await p.locator('#mod').inputValue(),'T2');
    for(const mode of [0,1,2,3,4,2]){
      await p.locator('#condition').selectOption(String(mode));
      assert.deepEqual(await read(),locked);assert.equal(await p.locator('#mod').inputValue(),'T2');
      if(mode>=2)assert.ok((await p.locator('#score').textContent()).includes(m.scores[mode-2].toFixed(3)));
      else assert.ok((await p.locator('#score').textContent()).includes(mode===1?'Reference annotation':'no overlay'));
      assert.equal(await p.locator('#opacity').isDisabled(),mode===0);
      const pix=await p.evaluate(()=>views.map(v=>Array.from(v.ctx.getImageData(0,0,v.buf.width,v.buf.height).data)));
      const axes=[[0,1],[0,2],[1,2]];
      for(let a=0;a<3;a++){
       const [h,v]=axes[a],w=m.dims[h],H=m.dims[v];for(let y=0;y<H;y+=4)for(let x=0;x<w;x+=4){
        const pt=pos.slice();pt[h]=w-1-x;pt[v]=H-1-y;
        const q=pt[0]+m.dims[0]*(pt[1]+m.dims[1]*pt[2]),g=Math.max(0,raw[3*N+q]-.5);
        const color=mode>0&&raw[(3+mode)*N+q]?(mode===1?[255,156,65]:[110,188,230]):null;
        for(let k=0;k<3;k++)assert.ok(Math.abs(pix[a][4*(x+w*y)+k]-(color?.[k]!==undefined?.43*g+.57*color[k]:g))<=1,JSON.stringify({case:ids[i],mode,a,x,y,k}));
       }
      }
    }
    await act(p.getByRole('button',{name:'Reset view'}));assert.equal(await p.locator('#condition').inputValue(),'2');assert.deepEqual(await read(),[m.focus[2],m.focus[1],m.focus[0]]);console.log(ids[i]+' overlay pixel checks passed');
   }
   assert.deepEqual(errors,[]);assert.deepEqual(req,[]);assert.ok(await p.evaluate(()=>document.documentElement.scrollWidth<=innerWidth));
   await p.locator('#study').selectOption({index:0});await p.waitForFunction(()=>!document.querySelector('#workspace').hidden&&!document.querySelector('#study').disabled);
   await p.locator('#condition').selectOption('3');await p.screenshot({path:path.resolve(__dirname,mobile?'touch.png':'desktop.png'),fullPage:mobile});
   console.log((mobile?'Touch 390':'Desktop 1440')+': three studies, all five overlay states, original modality preserved, linked slices, reset, exact sampled canvas pixels and recorded Dice; no network or errors.');
   }finally{await br.close()}
  }
  const br=await launch();try{
  const bad=src.replace(/(id="payload-1"[^>]*>)[^<]+/,'$1AAAA'),temp=path.resolve(__dirname,'.corrupt.html');fs.writeFileSync(temp,bad);
  try{const p=await br.newPage();await p.goto(pathToFileURL(temp).href,{timeout:90000});await p.locator('.panel').first().waitFor({timeout:90000});await p.locator('#study').selectOption({index:1});await p.getByText('Study could not be opened.',{exact:false}).waitFor({timeout:90000});assert.ok(await p.locator('#workspace').isHidden());assert.ok(await p.locator('#condition').isDisabled());await p.locator('#study').selectOption({index:2});await p.locator('.panel').first().waitFor({timeout:90000});assert.equal(await p.locator('#study-id').textContent(),ids[2]);await p.close();console.log('Corrupt case fails closed; separate valid study recovers.');}finally{fs.rmSync(temp,{force:true})}
 }finally{await br.close()}
})().catch(e=>{console.error(e);process.exitCode=1});
