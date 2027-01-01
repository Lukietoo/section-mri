const {chromium}=require('playwright'),assert=require('node:assert/strict'),path=require('path'),{pathToFileURL}=require('url');
(async()=>{
const browser=await chromium.launch({executablePath:process.env.CHROMIUM||'/usr/bin/chromium',headless:true,args:['--no-sandbox','--disable-gpu','--disable-dev-shm-usage']});
const ctx=await browser.newContext({viewport:{width:1440,height:900},deviceScaleFactor:1,recordVideo:{dir:path.join(__dirname,'capture-gallery'),size:{width:1440,height:900}}});
try{
 const p=await ctx.newPage(),errs=[],network=[];p.on('pageerror',e=>errs.push(e.message));p.on('request',r=>{if(/^https?:/.test(r.url()))network.push(r.url());});
 // Capture-only cursor follows real browser pointer events. It never changes app state.
 await p.addInitScript(()=>{document.addEventListener('DOMContentLoaded',()=>{const c=document.createElement('div');c.setAttribute('aria-hidden','true');c.style.cssText='position:fixed;left:-50px;top:-50px;width:14px;height:19px;pointer-events:none;z-index:10000;background:#fff;clip-path:polygon(0 0,0 90%,28% 65%,45% 100%,64% 91%,48% 60%,91% 60%);filter:drop-shadow(0 1px 1px black);';document.body.append(c);document.addEventListener('pointermove',e=>{c.style.left=e.clientX+'px';c.style.top=e.clientY+'px';});});});
 await p.goto(pathToFileURL(path.join(__dirname,'Section-MRI-Gallery.html')).href);await p.locator('.panel').first().waitFor();await p.waitForTimeout(850);
 const pos=async sel=>{const b=await p.locator(sel).boundingBox();return {x:b.x+b.width/2,y:b.y+b.height/2,b}};
 const move=async (x,y)=>{await p.mouse.move(x,y,{steps:12});await p.waitForTimeout(160)};
 const click=async sel=>{const {x,y}=await pos(sel);await move(x,y);await p.mouse.click(x,y);await p.waitForTimeout(650)};
 const slide=async(sel,from,to)=>{const {b,y}=await pos(sel);const x=f=>b.x+7+(b.width-14)*f;await move(x(from),y);await p.mouse.down();for(let i=0;i<=24;i++){await p.mouse.move(x(from+(to-from)*i/24),y);await p.waitForTimeout(36)}await p.mouse.up();await p.waitForTimeout(450)};
 // Show the actual study controls; all actions operate the real viewer.
 const choose=async index=>{const {x,y}=await pos('#study');await move(x,y);await p.mouse.click(x,y);await p.keyboard.press('Home');for(let i=0;i<index;i++)await p.keyboard.press('ArrowDown');await p.keyboard.press('Enter');await p.waitForFunction(i=>document.querySelector('#study').selectedIndex===i&&!document.querySelector('#study').disabled&&!document.querySelector('#workspace').hidden,index,{timeout:90000});await p.waitForTimeout(450)};
 await click('#prediction');await slide('.panel.main input[type=range]',.48,.66);await slide('.panel.main input[type=range]',.66,.46);
 const cp=await p.evaluate(()=>{const v=views[0],r=v.c.getBoundingClientRect(),[l,t,w,h]=v.rect;return {x:r.left+l+w*.30,y:r.top+t+h*.58}});
 await move(cp.x,cp.y);await p.mouse.down();await p.mouse.move(cp.x+35,cp.y-17,{steps:15});await p.mouse.up();await p.waitForTimeout(400);
 await click('#mask');await click('#prediction');
 await choose(2);await click('#prediction');
 await slide('.panel.main input[type=range]',.48,.59);
 const mod=await pos('#mod');await move(mod.x,mod.y);await p.mouse.click(mod.x,mod.y);await p.keyboard.press('Home');await p.keyboard.press('ArrowDown');await p.keyboard.press('ArrowDown');await p.keyboard.press('Enter');await p.waitForTimeout(450);
 assert.equal(await p.locator('#mod').inputValue(),'T1 + contrast');await slide('#opacity',.57,.30);await slide('#opacity',.30,.72);
 await choose(3);await click('#prediction');await slide('.panel.main input[type=range]',.60,.72);await p.waitForTimeout(650);
 assert.deepEqual(errs,[]);assert.deepEqual(network,[]);console.log('Recorded successful actual gallery workflow with real pointer interactions, linked slices, mask comparison, sequence change, opacity and study switching.');
}finally{await ctx.close();await browser.close()}
})().catch(e=>{console.error(e);process.exitCode=1});
