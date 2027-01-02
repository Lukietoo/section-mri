// Records media/demo.mp4 from the real gallery. Needs Playwright and ffmpeg: node record-gallery.cjs [output.mp4]
const fs=require('fs'),os=require('os'),{execFileSync}=require('child_process');
const {chromium}=require('playwright'),assert=require('node:assert/strict'),path=require('path'),{pathToFileURL}=require('url');
(async()=>{
const browser=await chromium.launch({executablePath:process.env.CHROMIUM||'/usr/bin/chromium',headless:true,args:['--no-sandbox','--disable-gpu','--disable-dev-shm-usage']});
const ctx=await browser.newContext({viewport:{width:1440,height:900},deviceScaleFactor:1});
try{
 const p=await ctx.newPage(),errs=[],network=[];p.on('pageerror',e=>errs.push(e.message));p.on('request',r=>{if(/^https?:/.test(r.url()))network.push(r.url());});
 // Capture-only cursor follows real browser pointer events. It never changes app state.
 await p.addInitScript(()=>{document.addEventListener('DOMContentLoaded',()=>{const c=document.createElement('div');c.setAttribute('aria-hidden','true');c.style.cssText='position:fixed;left:-50px;top:-50px;width:14px;height:19px;pointer-events:none;z-index:10000;background:#fff;clip-path:polygon(0 0,0 90%,28% 65%,45% 100%,64% 91%,48% 60%,91% 60%);filter:drop-shadow(0 1px 1px black);';document.body.append(c);document.addEventListener('pointermove',e=>{c.style.left=e.clientX+'px';c.style.top=e.clientY+'px';});});});
 await p.goto(pathToFileURL(path.join(__dirname,'Section-MRI-Gallery.html')).href);await p.locator('.panel').first().waitFor();await p.waitForTimeout(500);
 // Sharper than Playwright's own recorder. Frame times are kept, so playback is real speed.
 const dir=fs.mkdtempSync(path.join(os.tmpdir(),'section-demo-')),frames=[],cdp=await ctx.newCDPSession(p);
 cdp.on('Page.screencastFrame',({data,metadata,sessionId})=>{const f=path.join(dir,frames.length+'.jpg');fs.writeFileSync(f,Buffer.from(data,'base64'));frames.push([f,metadata.timestamp]);cdp.send('Page.screencastFrameAck',{sessionId}).catch(()=>{})});
 await cdp.send('Page.startScreencast',{format:'jpeg',quality:95,maxWidth:1440,maxHeight:900});await p.waitForTimeout(900);
 const pos=async sel=>{const b=await p.locator(sel).boundingBox();return {x:b.x+b.width/2,y:b.y+b.height/2,b}};
 const move=async (x,y)=>{await p.mouse.move(x,y,{steps:12});await p.waitForTimeout(160)};
 const click=async sel=>{const {x,y}=await pos(sel);await move(x,y);await p.mouse.click(x,y);await p.waitForTimeout(650)};
 const slide=async(sel,from,to)=>{const {b,y}=await pos(sel);const x=f=>b.x+7+(b.width-14)*f;await move(x(from),y);await p.mouse.down();for(let i=0;i<=24;i++){await p.mouse.move(x(from+(to-from)*i/24),y);await p.waitForTimeout(36)}await p.mouse.up();await p.waitForTimeout(450)};
 // Show the actual study controls; all actions operate the real viewer.
 const choose=async index=>{const {x,y}=await pos('#study');await move(x,y);await p.mouse.click(x,y);await p.keyboard.press('Home');for(let i=0;i<index;i++)await p.keyboard.press('ArrowDown');await p.keyboard.press('Enter');await p.waitForFunction(i=>document.querySelector('#study').selectedIndex===i&&!document.querySelector('#study').disabled&&!document.querySelector('#workspace').hidden,index,{timeout:90000});await p.waitForTimeout(450)};
 const pressed=id=>p.locator(id).getAttribute('aria-pressed'),hold=ms=>p.waitForTimeout(ms);
 const wheel=async(n,dir)=>{for(let i=0;i<n;i++){await p.mouse.wheel(0,100*dir);await hold(75)}await hold(350)};
 const point=async(fx,fy)=>{const c=await p.evaluate(([fx,fy])=>{const v=views[0],r=v.c.getBoundingClientRect(),[l,t,w,h]=v.rect;return {x:r.left+l+w*fx,y:r.top+t+h*fy}},[fx,fy]);await move(c.x,c.y);return c};
 // Scan alone: move through slices, then link the three views from one point.
 const c=await point(.38,.56);await wheel(14,1);await wheel(14,-1);
 await p.mouse.down();await p.mouse.move(c.x+45,c.y-25,{steps:18});await p.mouse.up();await hold(600);
 // Annotation, model, then where they disagree.
 await click('#mask');await hold(700);await click('#prediction');await hold(700);await click('#errors');assert.equal(await pressed('#errors'),'true');await hold(1500);
 await point(.38,.56);await wheel(16,1);await wheel(26,-1);await wheel(10,1);
 // A harder scan, where the model misses more.
 await choose(2);await click('#errors');await hold(900);await slide('.panel.main input[type=range]',.55,.40);await slide('.panel.main input[type=range]',.40,.62);
 const mod=await pos('#mod');await move(mod.x,mod.y);await p.mouse.click(mod.x,mod.y);await p.keyboard.press('Home');await p.keyboard.press('ArrowDown');await p.keyboard.press('ArrowDown');await p.keyboard.press('Enter');await hold(700);
 assert.equal(await p.locator('#mod').inputValue(),'T1 + contrast');await slide('#opacity',.57,.20);await slide('#opacity',.20,.60);
 await choose(3);await click('#errors');await hold(1600);
 const end=Date.now()/1000;await cdp.send('Page.stopScreencast');
 assert.deepEqual(errs,[]);assert.deepEqual(network,[]);
 const out=path.resolve(process.argv[2]||path.join(__dirname,'media/demo.mp4')),list=path.join(dir,'frames.txt');
 fs.writeFileSync(list,frames.map(([f,t],i)=>`file '${f}'\nduration ${Math.max(.001,(frames[i+1]?.[1]??end)-t).toFixed(4)}`).join('\n')+`\nfile '${frames.at(-1)[0]}'\n`);
 execFileSync('ffmpeg',['-v','error','-y','-f','concat','-safe','0','-i',list,'-vf','fps=25,format=yuv420p','-c:v','libx264','-crf','20','-preset','slow','-movflags','+faststart',out]);
 fs.rmSync(dir,{recursive:true});console.log(frames.length+' frames captured, wrote '+out);
}finally{await ctx.close();await browser.close()}
})().catch(e=>{console.error(e);process.exitCode=1});
