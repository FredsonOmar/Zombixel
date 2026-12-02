/* Real three-model batch launcher acceptance. No engine or gameplay execution. */
const {chromium}=require('C:/Users/Freds/AppData/Local/hermes/hermes-agent/node_modules/playwright');
const fs=require('fs'),path=require('path'),assert=require('assert'),net=require('net'),crypto=require('crypto');
const {spawn,spawnSync}=require('child_process');
const root=path.resolve(__dirname,'../..'),out=path.join(root,'output/workshop-service-batch');
const delay=ms=>new Promise(r=>setTimeout(r,ms));
const read=()=>JSON.parse(fs.readFileSync(path.join(out,'review-session.json'),'utf8'));
async function until(fn,timeout=60000){const end=Date.now()+timeout;while(Date.now()<end){const v=await fn();if(v)return v;await delay(200)}throw Error('Timed out waiting for workshop service batch')}
async function portOpen(port){return new Promise(r=>{const s=net.connect({host:'127.0.0.1',port});s.on('connect',()=>{s.destroy();r(true)});s.on('error',()=>r(false))})}
function alive(pid){const r=spawnSync('powershell.exe',['-NoProfile','-Command',`if(Get-Process -Id ${Number(pid)} -ErrorAction SilentlyContinue){exit 0}else{exit 1}`],{windowsHide:true});return r.status===0}
function fresh(before){if(!fs.existsSync(path.join(out,'review-session.json')))return false;const s=read();return s.opened_at>=before&&!s.closed_at&&s}
async function frame(page){return page.evaluate(()=>{const t=__modelViewerTest,points=[];t.scene.updateMatrixWorld(true);t.camera.updateMatrixWorld(true);t.scene.traverse(n=>{if(!n.isMesh||n.geometry.type==='PlaneGeometry')return;n.geometry.computeBoundingBox();const b=n.geometry.boundingBox;for(const x of [b.min.x,b.max.x])for(const y of [b.min.y,b.max.y])for(const z of [b.min.z,b.max.z]){const p=t.camera.position.clone().set(x,y,z).applyMatrix4(n.matrixWorld).project(t.camera);points.push([p.x,p.y,p.z])}});return {corners:points.length,inside:points.every(p=>p.every(Number.isFinite)&&Math.abs(p[0])<=1&&Math.abs(p[1])<=1&&p[2]>=-1&&p[2]<=1)}})}
(async()=>{
 const manifest=JSON.parse(fs.readFileSync(path.join(root,'tools/workshop_service_batch/manifest.json'),'utf8'));
 const expected=manifest.items.map(i=>({...i,...JSON.parse(fs.readFileSync(path.join(root,'assets/environment_3d/workshop_service_batch',i.stem+'.asset.json'),'utf8'))}));
 const results=[];
 for(const mode of ['close','crash','unchanged-reopen']){
  const ep=path.join(out,'browser-profile/DevToolsActivePort');
  if(fs.existsSync(path.join(out,'review-session.json'))){const p=read();assert(p.closed_at);assert(!alive(p.browser_pid));assert(!alive(p.server_pid));assert(!(await portOpen(p.port)));}
  if(fs.existsSync(ep))fs.unlinkSync(ep);
  const before=Date.now()/1000;
  const child=spawn('C:/Windows/System32/cscript.exe',['//nologo',path.join(root,'Abrir modelos Complementos da oficina.vbs')],{cwd:root,windowsHide:true,env:{...process.env,G19_REVIEW_QA:'1'},stdio:'ignore'});
  let browser,state,page;const errors=[];
  try{
   state=await until(()=>fresh(before));
   const port=await until(async()=>{if(!fs.existsSync(ep))return false;const p=Number(fs.readFileSync(ep,'utf8').trim().split(/\r?\n/)[0]);return await portOpen(p)&&p});
   browser=await chromium.connectOverCDP('http://127.0.0.1:'+port);
   page=await until(()=>browser.contexts().flatMap(c=>c.pages()).find(p=>p.url().includes('127.0.0.1:'+state.port)));
   page.on('pageerror',e=>errors.push(String(e)));page.on('console',m=>{if(m.type()==='error')errors.push(m.text())});
   await page.setViewportSize({width:1200,height:820});await page.reload();
   await page.waitForFunction(()=>window.__modelViewerState?.loaded&&window.__modelViewerTest?.selectModel,null,{timeout:60000});
   const selected=[];
   for(const [index,item] of expected.entries()){
    await page.click('button[data-model="'+item.id+'"]');
    await page.waitForFunction(id=>window.__modelViewerState?.slug===id&&window.__modelViewerState?.loaded,item.id,{timeout:60000});
    await delay(300);assert.equal(await page.evaluate(()=>__modelViewerState.meshes),item.meshes);
    const actualHash=await page.evaluate(async url=>{const raw=await(await fetch(url)).arrayBuffer();const digest=await crypto.subtle.digest('SHA-256',raw);return [...new Uint8Array(digest)].map(v=>v.toString(16).padStart(2,'0')).join('')},'/models/'+item.id+'.glb');assert.equal(actualHash,item.sha256);
    const framings=[];
    if(mode==='close'){
     for(const view of ['three-quarter','front','reverse','top']){
      await page.evaluate(v=>__modelViewerTest.setView(v),view);await delay(350);const f=await frame(page);assert(f.inside&&f.corners>0,'Cropping '+item.id+' '+view);framings.push({view,...f});
      await page.screenshot({path:path.join(out,item.id+'-browser-'+view+'.png')});
     }
     const beforeOrbit=await page.evaluate(()=>__modelViewerTest.camera.position.toArray());
     await page.mouse.move(420,380);await page.mouse.down();await page.mouse.move(640,440,{steps:12});await page.mouse.up();await delay(350);assert.notDeepEqual(await page.evaluate(()=>__modelViewerTest.camera.position.toArray()),beforeOrbit);
     const d=await page.evaluate(()=>__modelViewerTest.camera.position.distanceTo(__modelViewerTest.controls.target));await page.mouse.wheel(0,-180);await delay(350);assert(await page.evaluate(()=>__modelViewerTest.camera.position.distanceTo(__modelViewerTest.controls.target))<d);
    }
    selected.push({id:item.id,sha256:item.sha256,meshes:item.meshes,framings});
   }
   // Return from an orbited/zoomed last model to the first and require a fit.
   await page.click('button[data-model="'+expected[0].id+'"]');await page.waitForFunction(id=>__modelViewerState.slug===id,expected[0].id);await delay(350);assert((await frame(page)).inside);
   assert.deepEqual(errors,[]);assert.deepEqual(await page.evaluate(()=>__modelViewerTest.errors),[]);
   if(mode==='crash'){const r=spawnSync('C:/Windows/System32/taskkill.exe',['/PID',String(state.browser_pid),'/F','/T'],{windowsHide:true,encoding:'utf8'});assert.equal(r.status,0,r.stderr)}else await page.close();
   await until(()=>read().closed_at&&read().browser_pid===state.browser_pid);await until(async()=>!(await portOpen(state.port)));await until(async()=>!(await portOpen(port)));await until(()=>child.exitCode!==null);assert.equal(child.exitCode,0);assert(!alive(state.browser_pid));assert(!alive(state.server_pid));
   results.push({mode,batch_sha256:state.sha256,selected,listener_closed:true,browser_closed:true,supervisor_closed:true,launcher_exit:0});
  }catch(e){
   const receipt={mode,error:String(e),errors};if(page)try{receipt.url=page.url();receipt.state=await page.evaluate(()=>({status:document.querySelector('#status')?.textContent,loaded:window.__modelViewerState,errors:window.__modelViewerTest?.errors}));await page.screenshot({path:path.join(out,'failed-'+mode+'.png')})}catch{}
   fs.mkdirSync(out,{recursive:true});fs.writeFileSync(path.join(out,'failed-'+mode+'.json'),JSON.stringify(receipt,null,2));throw e;
  }finally{
   if(browser)try{await browser.close()}catch{}
   if(state&&!read().closed_at)spawnSync('C:/Windows/System32/taskkill.exe',['/PID',String(state.browser_pid),'/F','/T'],{windowsHide:true});
  }
 }
 const report={scope:'resource viewer, not gameplay',items:expected.map(i=>({id:i.id,sha256:i.sha256,meshes:i.meshes,triangles:i.triangles})),orbit:true,zoom:true,errors:[],results};
 fs.writeFileSync(path.join(out,'browser-validation.json'),JSON.stringify(report,null,2));console.log(JSON.stringify(report));
})().catch(e=>{console.error(e);process.exitCode=1});
