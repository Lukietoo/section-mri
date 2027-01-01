const {chromium}=require('playwright'),assert=require('node:assert/strict'),fs=require('fs'),path=require('path'),crypto=require('crypto'),zlib=require('zlib'),{pathToFileURL}=require('url');
const dims=[7,9,11],spacing=[2,3,4],focus=[3,4,5],N=dims.reduce((a,b)=>a*b),at=([x,y,z])=>x+dims[0]*(y+dims[1]*z);
const raw=Buffer.alloc(N*3);for(let z=0;z<dims[2];z++)for(let y=0;y<dims[1];y++)for(let x=0;x<dims[0];x++)raw[at([x,y,z])]=x+7*y+13*z;
const R=[6,4,5],L=[0,4,5],A=[3,8,5],P=[3,0,5],S=[3,4,10],I=[3,4,0];
for(const point of [R,A,S])raw[N+at(point)]=1;for(const point of [L,P,I])raw[2*N+at(point)]=1;
const meta={dims,spacing,focus,modalities:['Phantom'],case:'asymmetric synthetic RAS test',orientation:'RAS',attribution:'Synthetic test only',creditNote:'',prediction:{note:'Synthetic test only'},sha256:crypto.createHash('sha256').update(raw).digest('hex')};
const template=fs.readFileSync(path.join(__dirname,'viewer.template.html'),'utf8');
const file=path.join(__dirname,'.orientation-test.html');fs.writeFileSync(file,template.replace('__META__',JSON.stringify(meta)).replace('__PAYLOAD__',zlib.gzipSync(raw).toString('base64')));
(async()=>{const b=await chromium.launch({headless:true,executablePath:process.env.CHROMIUM||'/usr/bin/chromium',args:['--no-sandbox','--disable-gpu','--disable-dev-shm-usage']});
try{
 for (const mobile of [false,true]) {
 const ctx=await b.newContext({viewport:mobile?{width:390,height:844}:{width:1440,height:900},isMobile:mobile,hasTouch:mobile,deviceScaleFactor:1}),p=await ctx.newPage(),errs=[],requests=[];p.on('pageerror',e=>errs.push(e.message));p.on('request',r=>{if(/^https?:/.test(r.url()))requests.push(r.url());});
 if (mobile) await p.addInitScript(()=>{Object.defineProperty(Uint8Array,'fromBase64',{value:undefined,configurable:true})});
 await p.goto(pathToFileURL(file).href);await p.locator('.panel').first().waitFor();
 const action=l=>mobile?l.tap():l.click(),vals=()=>p.locator('.slice input').evaluateAll(es=>es.map(e=>+e.value-1));
 const axes=[[0,1,2],[0,2,1],[1,2,0]];
 const markerLabels=await p.locator('.panel').evaluateAll(es=>es.map(e=>['north','south','west','east'].map(c=>e.querySelector('.'+c).textContent)));
 assert.deepEqual(markerLabels,[['A','P','R','L'],['S','I','R','L'],['S','I','A','P']]);
 // At default W/L, independent x/y/z coded intensity and anisotropic display proportions in actual app.
 const aspect=await p.evaluate(()=>views.map(v=>v.rect[2]/v.rect[3]));
 axes.forEach(([h,v],i)=>assert.ok(Math.abs(aspect[i]-(dims[h]*spacing[h])/(dims[v]*spacing[v]))<1e-6));
 async function verify(mask){
  const px=await p.evaluate(()=>views.map(v=>Array.from(v.ctx.getImageData(0,0,v.buf.width,v.buf.height).data)));
  axes.forEach(([h,v],k)=>{for(let y=0;y<dims[v];y++)for(let x=0;x<dims[h];x++){
   const point=[...focus];point[h]=dims[h]-1-x;point[v]=dims[v]-1-y;const q=at(point),g=Math.max(0,raw[q]-.5);
   const color=mask===1&&raw[N+q]?[255,156,65]:mask===2&&raw[2*N+q]?[110,188,230]:null;
   for(let i=0;i<3;i++){const exp=color?.[i]!==undefined?.43*g+.57*color[i]:g;assert.ok(Math.abs(px[k][4*(x+dims[h]*y)+i]-exp)<=1)}
  }});
 }
 await verify(0);await action(p.locator('#mask'));await verify(1);await action(p.locator('#prediction'));await verify(2);
 async function pick(view,point){
  const c=p.locator('canvas').nth(view);await c.scrollIntoViewIfNeeded();const r=await c.boundingBox(),[l,t,dw,dh]=await p.evaluate(i=>views[i].rect,view),[h,v]=axes[view],x=r.x+l+(dims[h]-point[h]-.5)*dw/dims[h],y=r.y+t+(dims[v]-point[v]-.5)*dh/dims[v];
  if(mobile)await p.touchscreen.tap(x,y);else await p.mouse.click(x,y);
 }
 await pick(0,R);assert.deepEqual(await vals(),[5,4,6]);await pick(0,L);assert.deepEqual(await vals(),[5,4,0]);await action(p.locator('#reset'));
 await pick(2,A);assert.deepEqual(await vals(),[5,8,3]);await pick(2,P);assert.deepEqual(await vals(),[5,0,3]);await action(p.locator('#reset'));
 await pick(1,S);assert.deepEqual(await vals(),[10,4,3]);await pick(1,I);assert.deepEqual(await vals(),[0,4,3]);
 assert.deepEqual(errs,[]);assert.deepEqual(requests,[]);await ctx.close();console.log((mobile?'Touch':'Desktop')+': asymmetric six RAS landmarks; pixel-by-pixel masks, orientation labels, spacing, linked picks passed.');
 }
}finally{await b.close();fs.rmSync(file,{force:true})}})().catch(e=>{console.error(e);process.exitCode=1})
