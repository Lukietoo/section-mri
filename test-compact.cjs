const {chromium}=require('playwright'),{pathToFileURL}=require('url'),path=require('path'),assert=require('node:assert/strict');
(async()=>{const b=await chromium.launch({executablePath:process.env.CHROMIUM||'/usr/bin/chromium',headless:true,args:['--no-sandbox','--disable-gpu','--disable-dev-shm-usage']});
try{for(const [width,height] of [[1280,720],[1024,768],[1440,900]]){
 const p=await b.newPage({viewport:{width,height}}),errors=[],network=[];p.on('pageerror',e=>errors.push(e.message));p.on('request',r=>{if(/^https?:/.test(r.url()))network.push(r.url())});
 await p.goto(pathToFileURL(path.join(__dirname,'Section-MRI-Gallery.html')).href,{timeout:90000});await p.locator('.panel').first().waitFor({timeout:90000});
 const r=await p.evaluate(()=>Object.fromEntries(['.board','#reset','#opacity','footer > span','footer summary'].map(s=>{const {top,bottom,width,height}=document.querySelector(s).getBoundingClientRect();return [s,{top,bottom,width,height}]})));
 assert.ok(r['#reset'].bottom<=height&&r['#opacity'].bottom<=height&&r['footer > span'].bottom<=height&&r['footer summary'].bottom<=height);assert.ok(await p.evaluate(()=>document.documentElement.scrollWidth<=innerWidth));
 await p.locator('#prediction').click();await p.locator('#opacity').focus();await p.keyboard.press('Home');assert.equal(await p.locator('#ov').innerText(),'0%');await p.locator('#reset').click();assert.equal(await p.locator('#opacity').inputValue(),'57');assert.deepEqual(errors,[]);assert.deepEqual(network,[]);console.log(width+'×'+height,'controls and research disclaimer visible; actual overlay/opacity/reset passed',JSON.stringify(r));await p.close()
}}finally{await b.close()}})().catch(e=>{console.error(e);process.exitCode=1})
