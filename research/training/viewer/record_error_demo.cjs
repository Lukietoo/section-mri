const {chromium}=require('playwright'),assert=require('node:assert/strict'),path=require('node:path'),{pathToFileURL}=require('node:url');
(async()=>{
 const file=path.resolve(process.argv[2]),dir=path.resolve(process.argv[3]);
 const b=await chromium.launch({executablePath:process.env.CHROMIUM||'/usr/bin/chromium',headless:true,args:['--no-sandbox','--disable-gpu','--disable-dev-shm-usage',...(process.env.SINGLE_PROCESS?['--single-process']:[])]});
 const c=await b.newContext({viewport:{width:1440,height:900},deviceScaleFactor:1,recordVideo:{dir,size:{width:1440,height:900}}});
 try {
 const p=await c.newPage(),errors=[],requests=[];
 p.on('pageerror',e=>errors.push(e.message));p.on('request',r=>{if(/^https?:/.test(r.url()))requests.push(r.url())});
 // Capture-only cursor follows real input; it never modifies viewer state.
 await p.addInitScript(()=>{document.addEventListener('DOMContentLoaded',()=>{const c=document.createElement('div');c.setAttribute('aria-hidden','true');c.style.cssText='position:fixed;left:-50px;top:-50px;width:14px;height:19px;pointer-events:none;z-index:10000;background:#fff;clip-path:polygon(0 0,0 90%,28% 65%,45% 100%,64% 91%,48% 60%,91% 60%);filter:drop-shadow(0 1px 1px black);';document.body.append(c);document.addEventListener('pointermove',e=>{c.style.left=e.clientX+'px';c.style.top=e.clientY+'px';});});});
 await p.goto(pathToFileURL(file).href,{timeout:90000});await p.locator('.panel').first().waitFor({timeout:90000});await p.waitForTimeout(900);
 const pos=async s=>{const r=await p.locator(s).boundingBox();return {r,x:r.x+r.width/2,y:r.y+r.height/2}};
 const move=async(x,y)=>{await p.mouse.move(x,y,{steps:12});await p.waitForTimeout(180)};
 const choose=async(s,index)=>{const {x,y}=await pos(s);await move(x,y);await p.mouse.click(x,y);await p.keyboard.press('Home');for(let i=0;i<index;i++)await p.keyboard.press('ArrowDown');await p.keyboard.press('Enter');await p.waitForFunction(([selector,idx])=>document.querySelector(selector).selectedIndex===idx,[s,index]);await p.waitForTimeout(1150)};
 const slide=async(s,a,z)=>{const {r,y}=await pos(s),x=f=>r.x+7+(r.width-14)*f;await move(x(a),y);await p.mouse.down();for(let i=0;i<=22;i++){await p.mouse.move(x(a+(z-a)*i/22),y);await p.waitForTimeout(40)}await p.mouse.up();await p.waitForTimeout(400)};
 const click=async(s)=>{const {x,y}=await pos(s);await move(x,y);await p.mouse.click(x,y);await p.waitForTimeout(250)};
 await choose('#condition',1);await choose('#condition',2);await click('#errors');assert.ok(await p.locator('#error-legend').isVisible());await choose('#condition',3);assert.equal(await p.locator('#errors').getAttribute('aria-pressed'),'true');
 await choose('#condition',4);await choose('#condition',5);
 await slide('.panel.main input[type=range]',.50,.65);await slide('.panel.main input[type=range]',.65,.52);
 await choose('#condition',6);await choose('#condition',7);await choose('#mod',2);
 await slide('#opacity',.57,.33);await slide('#opacity',.33,.65);
 await choose('#condition',0);assert.ok(await p.locator('#error-legend').isHidden());await choose('#condition',1);await click('#reset');
 assert.equal(await p.locator('#condition').inputValue(),'2');assert.match(await p.locator('#score').textContent(),/Whole-tumor Dice/);
 await p.waitForTimeout(900);assert.deepEqual(errors,[]);assert.deepEqual(requests,[]);
 console.log('Actual matched-pilot viewer recorded: all eight overlay states, native selection, linked slices, modality, opacity, reset, no external requests or page errors.');
 }finally{await c.close();await b.close()}
})().catch(e=>{console.error(e);process.exitCode=1})
