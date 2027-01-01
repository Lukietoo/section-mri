const {chromium}=require('playwright'),assert=require('node:assert/strict'),path=require('node:path'),{pathToFileURL}=require('node:url');
const root=path.resolve(__dirname,'../../..');
(async()=>{
 const browser=await chromium.launch({executablePath:process.env.CHROMIUM||'/usr/bin/chromium',headless:true,args:['--no-sandbox','--disable-gpu','--disable-dev-shm-usage',...(process.env.SINGLE_PROCESS?['--single-process']:[])]});
 const ctx=await browser.newContext({viewport:{width:1440,height:900},deviceScaleFactor:1,recordVideo:{dir:path.join(root,'capture-robustness'),size:{width:1440,height:900}}});
 try{
 const p=await ctx.newPage(),errs=[],network=[];p.on('pageerror',e=>errs.push(e.message));p.on('request',r=>{if(/^https?:/.test(r.url()))network.push(r.url())});
 // Capture cursor follows the actual pointer, without changing application state.
 await p.addInitScript(()=>document.addEventListener('DOMContentLoaded',()=>{const c=document.createElement('div');c.setAttribute('aria-hidden','true');c.style.cssText='position:fixed;left:-50px;top:-50px;width:14px;height:19px;pointer-events:none;z-index:10000;background:#fff;clip-path:polygon(0 0,0 90%,28% 65%,45% 100%,64% 91%,48% 60%,91% 60%);filter:drop-shadow(0 1px 1px black);';document.body.append(c);document.addEventListener('pointermove',e=>{c.style.left=e.clientX+'px';c.style.top=e.clientY+'px'})}));
 await p.goto(pathToFileURL(path.join(root,'Section-MRI-Robustness.html')).href,{timeout:90000});await p.locator('.panel').first().waitFor({timeout:90000});await p.waitForTimeout(1000);
 const pos=async sel=>{const b=await p.locator(sel).boundingBox();return {x:b.x+b.width/2,y:b.y+b.height/2,b}};
 const move=async(x,y)=>{await p.mouse.move(x,y,{steps:16});await p.waitForTimeout(100)};
 const choose=async(sel,index)=>{let {x,y}=await pos(sel);await move(x,y);await p.mouse.click(x,y);await p.keyboard.press('Home');for(let i=0;i<index;i++)await p.keyboard.press('ArrowDown');await p.keyboard.press('Enter');await p.waitForFunction(([s,i])=>document.querySelector(s).selectedIndex===i&&!document.querySelector('#study').disabled&&!document.querySelector('#workspace').hidden,[sel,index],{timeout:90000});await p.waitForTimeout(900)};
 const slide=async(sel,from,to)=>{const {b,y}=await pos(sel),x=f=>b.x+7+(b.width-14)*f;await move(x(from),y);await p.mouse.down();for(let i=0;i<=25;i++){await p.mouse.move(x(from+(to-from)*i/25),y);await p.waitForTimeout(32)}await p.mouse.up();await p.waitForTimeout(350)};
 await choose('#condition',1);await choose('#condition',2);
 await choose('#condition',3);assert.ok((await p.locator('#score').textContent()).includes('0.055'));
 await slide('.panel.main input[type=range]',.57,.70);await slide('.panel.main input[type=range]',.70,.45);
 await choose('#condition',4);await choose('#condition',2);
 await choose('#study',1);await choose('#condition',3);await choose('#mod',3);await slide('#opacity',.57,.85);await choose('#condition',2);
 await choose('#study',2);await choose('#condition',3);assert.ok((await p.locator('#score').textContent()).includes('0.864'));await p.waitForTimeout(1200);
 assert.deepEqual(errs,[]);assert.deepEqual(network,[]);console.log('Actual recorded three-study robustness workflow completed with selection, comparison and scrolling; no errors or network.');
 }finally{await ctx.close();await browser.close()}
})().catch(e=>{console.error(e);process.exitCode=1});
