// Trackpad, mouse wheel and touch behaviour in all four offline viewers, plus the Errors overlay.
const {chromium,devices}=require('playwright'),assert=require('node:assert/strict'),path=require('path'),{pathToFileURL}=require('url');
const files=['Section-MRI-Gallery.html','Section-MRI-Viewer.html','Section-MRI-Robustness.html','Section-MRI-Trained-Pilot.html'];
const slices=p=>p.locator('.slice input').evaluateAll(es=>es.map(e=>+e.value));
async function open(b,file,options){const c=await b.newContext(options),p=await c.newPage(),errors=[];p.on('pageerror',e=>errors.push(e.message));
 await p.goto(pathToFileURL(path.join(__dirname,file)).href,{timeout:90000});await p.locator('.panel').first().waitFor({timeout:90000});return {c,p,errors}}
async function desktop(b,file){const {c,p,errors}=await open(b,file,{viewport:{width:1440,height:900}}),box=await p.locator('canvas').first().boundingBox();
 await p.mouse.move(box.x+box.width/2,box.y+box.height/2);const start=(await slices(p))[0];
 await p.mouse.wheel(0,100);await p.waitForTimeout(250);assert.equal((await slices(p))[0],start+1,'one wheel notch is one slice');
 await p.mouse.wheel(0,-100);await p.waitForTimeout(250);assert.equal((await slices(p))[0],start,'and back');
 for(let i=0;i<30;i++)await p.mouse.wheel(0,4);await p.waitForTimeout(250);
 const moved=(await slices(p))[0]-start;assert.ok(moved>=2&&moved<=5,'a 120px trackpad swipe moves a few slices, got '+moved);
 assert.deepEqual(errors,[]);await c.close()}
async function phone(b,file){const {defaultBrowserType,...iphone}=devices['iPhone 13'],{c,p,errors}=await open(b,file,iphone),cdp=await c.newCDPSession(p);
 const swipe=async(x,y,dx,dy)=>{const send=(type,touchPoints)=>cdp.send('Input.dispatchTouchEvent',{type,touchPoints});await send('touchStart',[{x,y}]);
  for(let i=1;i<=10;i++){await send('touchMove',[{x:x+dx*i/10,y:y+dy*i/10}]);await p.waitForTimeout(16)}await send('touchEnd',[]);await p.waitForTimeout(300)};
 const canvas=p.locator('canvas').first();await canvas.scrollIntoViewIfNeeded();let box=await canvas.boundingBox();
 const before=await slices(p),top=await p.evaluate(()=>scrollY);
 await swipe(box.x+box.width/2,box.y+box.height*.6,4,-200);
 assert.ok(await p.evaluate(()=>scrollY)>top+100,'a vertical swipe on a scan scrolls the page');assert.deepEqual(await slices(p),before,'without moving the selected point');
 await p.evaluate(y=>scrollTo(0,y),top);await p.waitForTimeout(200);box=await canvas.boundingBox();
 await swipe(box.x+box.width/2,box.y+box.height*.6,50,3);const dragged=await slices(p);assert.notDeepEqual(dragged,before,'a sideways drag picks a point');
 await p.touchscreen.tap(box.x+box.width/2-40,box.y+box.height*.4);await p.waitForTimeout(150);assert.notDeepEqual(await slices(p),dragged,'a tap picks a point');
 const small=await p.locator('button:visible').evaluateAll(es=>es.filter(e=>{const r=e.getBoundingClientRect();return r.height<42||r.width<42}).map(e=>e.textContent));assert.deepEqual(small,[],'touch targets');
 assert.ok(await p.evaluate(()=>document.documentElement.scrollWidth<=innerWidth));assert.deepEqual(errors,[]);await c.close()}
async function errorsOverlay(b){const {c,p,errors}=await open(b,files[0],{viewport:{width:1440,height:900}}),pressed=async()=>p.evaluate(()=>['mask','prediction','errors'].filter(id=>document.getElementById(id).getAttribute('aria-pressed')==='true'));
 for(const [i,dice] of ['0.924','0.928','0.914','0.920'].entries()){ // README-EVALUATION.md
  await p.locator('#study').selectOption({index:i});await p.waitForFunction(()=>!document.querySelector('#workspace').hidden&&!document.querySelector('#study').disabled);
  assert.ok(await p.locator('#legend').isHidden());await p.locator('#mask').click();await p.locator('#errors').click();assert.deepEqual(await pressed(),['errors']);
  assert.ok((await p.locator('#legend').innerText()).includes('Dice '+dice));
  const seen=await p.evaluate(()=>{const n=N,c={hit:0,missed:0,extra:0},a=+document.querySelector('#opacity').value/100;
   for(const v of views){const d=v.ctx.getImageData(0,0,v.buf.width,v.buf.height).data;for(let y=0;y<v.buf.height;y++)for(let x=0;x<v.buf.width;x++){
    const q=pos.slice();q[v.a.h]=v.buf.width-1-x;q[v.a.v]=v.buf.height-1-y;const k=idx(q),g=Math.max(0,raw[k]-.5),r=raw[4*n+k],m=raw[5*n+k],kind=r&&m?'hit':r?'missed':m?'extra':null,
     col={hit:[157,198,178],missed:[255,172,100],extra:[110,188,230]}[kind];if(kind)c[kind]++;
    for(let j=0;j<3;j++)if(Math.abs(d[4*(x+v.buf.width*y)+j]-(col?(1-a)*g+a*col[j]:g))>1)throw Error('Wrong error colour')}}return c});
  assert.ok(seen.hit&&seen.missed&&seen.extra);
  await p.locator('#errors').click();assert.deepEqual(await pressed(),[]);assert.ok(await p.locator('#legend').isHidden());
  await p.locator('#errors').click();await p.locator('#prediction').click();assert.deepEqual(await pressed(),['prediction']);
  await p.locator('#errors').click();await p.locator('#reset').click();assert.deepEqual(await pressed(),[])}
 assert.deepEqual(errors,[]);await c.close()}
(async()=>{const b=await chromium.launch({executablePath:process.env.CHROMIUM||'/usr/bin/chromium',headless:true,args:['--no-sandbox','--disable-gpu','--disable-dev-shm-usage']});
try{for(const f of files){await desktop(b,f);await phone(b,f);console.log(f+': wheel, trackpad, swipe, drag, tap and touch targets passed.')}
await errorsOverlay(b);console.log('Errors overlay: every pixel, legend and Dice passed in all four studies.')}finally{await b.close()}})().catch(e=>{console.error(e);process.exitCode=1});
