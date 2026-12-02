/* Real canonical cage launcher and exact owned browser lifecycle. */
const {chromium}=require('C:/Users/Freds/AppData/Local/hermes/hermes-agent/node_modules/playwright');
const fs=require('fs'),path=require('path'),assert=require('assert'),net=require('net'),crypto=require('crypto');
const {spawn,spawnSync}=require('child_process');
const root=path.resolve(__dirname,'../..'),out=path.join(root,'output/industrial-maintenance-platform/viewer');
const model=path.join(root,'assets/environment_3d/industrial_maintenance_platform/plataforma_manutencao.glb');
const delay=ms=>new Promise(r=>setTimeout(r,ms));
const read=()=>JSON.parse(fs.readFileSync(path.join(out,'review-session.json'),'utf8'));
async function until(fn,timeout=60000){const end=Date.now()+timeout;while(Date.now()<end){const value=await fn();if(value)return value;await delay(180)}throw Error('Timed out waiting for maintenance platform viewer')}
async function portOpen(port){return new Promise(r=>{const s=net.connect({host:'127.0.0.1',port});s.on('connect',()=>{s.destroy();r(true)});s.on('error',()=>r(false))})}
function alive(pid){return spawnSync('powershell.exe',['-NoProfile','-Command',`if(Get-Process -Id ${Number(pid)} -ErrorAction SilentlyContinue){exit 0}else{exit 1}`],{windowsHide:true}).status===0}
function fresh(before){if(!fs.existsSync(path.join(out,'review-session.json')))return false;const s=read();return s.opened_at>=before&&!s.closed_at&&s}
async function framing(page){return page.evaluate(()=>{const t=__modelViewerTest,pts=[];t.scene.updateMatrixWorld(true);t.camera.updateMatrixWorld(true);t.scene.traverse(n=>{if(!n.isMesh||n.geometry.type==='PlaneGeometry')return;n.geometry.computeBoundingBox();const b=n.geometry.boundingBox;for(const x of [b.min.x,b.max.x])for(const y of [b.min.y,b.max.y])for(const z of [b.min.z,b.max.z]){const p=t.camera.position.clone().set(x,y,z).applyMatrix4(n.matrixWorld).project(t.camera);pts.push([p.x,p.y,p.z])}});return {corners:pts.length,inside:pts.every(p=>p.every(Number.isFinite)&&Math.abs(p[0])<=1&&Math.abs(p[1])<=1&&p[2]>=-1&&p[2]<=1)}})}
(async()=>{
 const expected=JSON.parse(fs.readFileSync(model.replace('.glb','.asset.json'),'utf8'));
 const canonicalHash=crypto.createHash('sha256').update(fs.readFileSync(model)).digest('hex');assert.equal(expected.sha256,canonicalHash);
 fs.mkdirSync(out,{recursive:true});
 const results=[];
 for(const mode of ['close','crash','unchanged-reopen']){
  const endpoint=path.join(out,'browser-profile/DevToolsActivePort');
  if(fs.existsSync(path.join(out,'review-session.json'))){const prior=read();assert(prior.closed_at,'Prior owned viewer still open');assert(!alive(prior.browser_pid));assert(!alive(prior.server_pid));assert(!(await portOpen(prior.port)));}
  if(fs.existsSync(endpoint))fs.unlinkSync(endpoint);
  const before=Date.now()/1000;
  const child=spawn('C:/Windows/System32/cscript.exe',['//nologo',path.join(root,'Abrir modelo Plataforma de manutencao.vbs')],{cwd:root,windowsHide:true,env:{...process.env,G19_REVIEW_QA:'1'},stdio:'ignore'});
  let browser,state,page;const errors=[];
  try{
   state=await until(()=>fresh(before));assert.equal(state.sha256,canonicalHash);
   const cdpPort=await until(async()=>{if(!fs.existsSync(endpoint))return false;const p=Number(fs.readFileSync(endpoint,'utf8').trim().split(/\r?\n/)[0]);return await portOpen(p)&&p});
   browser=await chromium.connectOverCDP('http://127.0.0.1:'+cdpPort);
   page=await until(()=>browser.contexts().flatMap(c=>c.pages()).find(p=>p.url().includes('127.0.0.1:'+state.port)));
   page.on('pageerror',e=>errors.push(String(e)));page.on('console',m=>{if(m.type()==='error')errors.push(m.text())});
   await page.setViewportSize({width:1200,height:820});await page.reload();await page.waitForFunction(()=>window.__modelViewerState?.loaded,null,{timeout:60000});
   assert.equal(await page.title(),'Plataforma de manutenção');assert.equal(await page.evaluate(()=>__modelViewerState.meshes),expected.meshes);
   const fetched=await page.evaluate(async()=>{const b=await(await fetch('/asset.glb')).arrayBuffer();const d=await crypto.subtle.digest('SHA-256',b);return [...new Uint8Array(d)].map(v=>v.toString(16).padStart(2,'0')).join('')});assert.equal(fetched,canonicalHash);
   const views=[];
   if(mode==='close'){
    for(const [name,preset] of [['hero','three-quarter'],['front','front'],['reverse','reverse'],['top','top']]){
     if(name==='hero')await page.click('button[data-view="reset"]');else await page.click('button[data-view="'+preset+'"]');
     await delay(450);const f=await framing(page);assert(f.inside&&f.corners===expected.meshes*8,'Model cropped in '+preset);views.push({view:preset,...f});
     await page.screenshot({path:path.join(out,'browser-'+name+'.png')});
    }
    await page.click('button[data-view="front"]');await delay(350);const beforeOrbit=await page.evaluate(()=>__modelViewerTest.camera.position.toArray());
    await page.mouse.move(400,400);await page.mouse.down();await page.mouse.move(680,460,{steps:12});await page.mouse.up();await delay(350);assert.notDeepEqual(await page.evaluate(()=>__modelViewerTest.camera.position.toArray()),beforeOrbit);
    const d=await page.evaluate(()=>__modelViewerTest.camera.position.distanceTo(__modelViewerTest.controls.target));await page.mouse.wheel(0,-200);await delay(350);assert(await page.evaluate(()=>__modelViewerTest.camera.position.distanceTo(__modelViewerTest.controls.target))<d);
    await page.click('button[data-view="reset"]');await delay(400);assert((await framing(page)).inside,'Reset after orbit/zoom must fit');
   }
   assert.deepEqual(errors,[]);assert.deepEqual(await page.evaluate(()=>__modelViewerTest.errors),[]);
   if(mode==='crash'){const r=spawnSync('C:/Windows/System32/taskkill.exe',['/PID',String(state.browser_pid),'/F','/T'],{windowsHide:true,encoding:'utf8'});assert.equal(r.status,0,r.stderr)}else await page.close();
   await until(()=>read().closed_at&&read().browser_pid===state.browser_pid);await until(async()=>!(await portOpen(state.port)));await until(async()=>!(await portOpen(cdpPort)));await until(()=>child.exitCode!==null);assert.equal(child.exitCode,0);assert(!alive(state.browser_pid));assert(!alive(state.server_pid));
   results.push({mode,sha256:canonicalHash,views,listener_closed:true,supervisor_closed:true,browser_closed:true,launcher_exit:0});
  }catch(e){
   const receipt={mode,error:String(e),errors,sha256:canonicalHash};if(page)try{receipt.state=await page.evaluate(()=>({status:document.querySelector('#status')?.textContent,loaded:window.__modelViewerState,errors:window.__modelViewerTest?.errors}));await page.screenshot({path:path.join(out,'failed-'+mode+'.png')})}catch{}
   fs.writeFileSync(path.join(out,'failed-'+mode+'.json'),JSON.stringify(receipt,null,2));throw e;
  }finally{
   if(browser)try{await browser.close()}catch{}
   if(state&&!read().closed_at)spawnSync('C:/Windows/System32/taskkill.exe',['/PID',String(state.browser_pid),'/F','/T'],{windowsHide:true});
  }
 }
 const artifacts=Object.fromEntries(['browser-hero.png','browser-front.png','browser-reverse.png','browser-top.png'].map(n=>[n,crypto.createHash('sha256').update(fs.readFileSync(path.join(out,n))).digest('hex')]));
 const adapter_sha256=crypto.createHash('sha256').update(fs.readFileSync(path.join(__dirname,'review.py'))).digest('hex');
 const report={artifacts,adapter_sha256,id:'industrial_maintenance_platform',sha256:canonicalHash,meshes:expected.meshes,triangles:expected.triangles,orbit:true,zoom:true,reset_framing:true,errors:[],results,scope:'resource viewer only, not Godot/gameplay'};
 fs.writeFileSync(path.join(out,'browser-validation.json'),JSON.stringify(report,null,2));console.log(JSON.stringify(report));
})().catch(e=>{console.error(e);process.exitCode=1});
