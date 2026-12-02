/* Exact interior launcher acceptance, camera interaction and owned lifetime. */
const {chromium}=require('C:/Users/Freds/AppData/Local/hermes/hermes-agent/node_modules/playwright');
const fs=require('fs'),path=require('path'),assert=require('assert'),net=require('net');
const {spawn,spawnSync}=require('child_process');
const root=path.resolve(__dirname,'../..'),out=path.join(root,'output/workshop-interior');
const delay=ms=>new Promise(r=>setTimeout(r,ms));
const read=()=>JSON.parse(fs.readFileSync(path.join(out,'review-session.json'),'utf8'));
async function until(fn,timeout=60000){const end=Date.now()+timeout;while(Date.now()<end){const v=await fn();if(v)return v;await delay(150)}throw Error('Timed out waiting for workshop-interior state')}
async function portOpen(port){return new Promise(r=>{const s=net.connect({host:'127.0.0.1',port});s.on('connect',()=>{s.destroy();r(true)});s.on('error',()=>r(false))})}
function alive(pid){const r=spawnSync('powershell.exe',['-NoProfile','-Command',`if(Get-Process -Id ${Number(pid)} -ErrorAction SilentlyContinue){exit 0}else{exit 1}`],{windowsHide:true});return r.status===0}
function stateIfFresh(before){if(!fs.existsSync(path.join(out,'review-session.json')))return false;const s=read();return s.opened_at>=before&&!s.closed_at&&s}
(async()=>{
 const expected=JSON.parse(fs.readFileSync(path.join(root,'assets/environment_3d/workshop_interior/interior_oficina.asset.json'),'utf8'));
 const results=[];
 for(const mode of ['close','crash','unchanged-reopen']){
  const endpointFile=path.join(out,'browser-profile/DevToolsActivePort');
  if(fs.existsSync(path.join(out,'review-session.json'))){const prior=read();assert(prior.closed_at,'Previous owned viewer still open');assert(!alive(prior.browser_pid));assert(!alive(prior.server_pid));assert(!(await portOpen(prior.port)));}
  if(fs.existsSync(endpointFile))fs.unlinkSync(endpointFile);
  const before=Date.now()/1000;
  const child=spawn('C:/Windows/System32/cscript.exe',['//nologo',path.join(root,'Abrir modelo Interior da oficina.vbs')],{cwd:root,windowsHide:true,env:{...process.env,G19_REVIEW_QA:'1'},stdio:'ignore'});
  let browser,state,page;
  try{
   state=await until(()=>stateIfFresh(before));
   const port=await until(async()=>{if(!fs.existsSync(endpointFile))return false;const p=fs.readFileSync(endpointFile,'utf8').trim().split(/\r?\n/)[0];return await portOpen(Number(p))&&p});
   browser=await chromium.connectOverCDP('http://127.0.0.1:'+port);
   page=await until(()=>browser.contexts().flatMap(c=>c.pages()).find(p=>p.url().includes('127.0.0.1:'+state.port)));
   await page.setViewportSize({width:1200,height:820});
   await page.reload();
   const errors=[];page.on('pageerror',e=>errors.push(String(e)));page.on('console',m=>{if(m.type()==='error')errors.push(m.text())});
   await page.waitForFunction(()=>window.__modelViewerState?.loaded,null,{timeout:60000});
   assert.equal(await page.evaluate(()=>__modelViewerState.meshes),expected.meshes);
   assert.equal(state.sha256,expected.sha256);
   const framing=[];
   if(mode==='close'){
    for(const [name,view] of [['hero','three-quarter'],['front','front'],['reverse','reverse'],['top','top']]){
     await page.evaluate(v=>__modelViewerTest.setView(v),view);await delay(450);
     const bounds=await page.evaluate(()=>{const t=__modelViewerTest,points=[];t.scene.updateMatrixWorld(true);t.scene.traverse(n=>{if(!n.isMesh||n.geometry.type==='PlaneGeometry')return;n.geometry.computeBoundingBox();const b=n.geometry.boundingBox;for(const x of [b.min.x,b.max.x])for(const y of [b.min.y,b.max.y])for(const z of [b.min.z,b.max.z]){const p=t.camera.position.clone().set(x,y,z).applyMatrix4(n.matrixWorld).project(t.camera);points.push([p.x,p.y,p.z])}});return {corners:points.length,inside:points.every(p=>p.every(Number.isFinite)&&Math.abs(p[0])<=1&&Math.abs(p[1])<=1&&p[2]>=-1&&p[2]<=1)}});
     assert(bounds.corners>0&&bounds.inside,'Model cropped in '+view);framing.push({view,...bounds});
     await page.screenshot({path:path.join(out,'browser-'+name+'.png')});
    }
    await page.evaluate(()=>__modelViewerTest.setView('front'));await delay(350);
    const beforeOrbit=await page.evaluate(()=>__modelViewerTest.camera.position.toArray());
    await page.mouse.move(400,400);await page.mouse.down();await page.mouse.move(660,460,{steps:12});await page.mouse.up();await delay(400);
    assert.notDeepEqual(await page.evaluate(()=>__modelViewerTest.camera.position.toArray()),beforeOrbit);
    const d=await page.evaluate(()=>__modelViewerTest.camera.position.distanceTo(__modelViewerTest.controls.target));
    await page.mouse.wheel(0,-250);await delay(400);
    assert(await page.evaluate(()=>__modelViewerTest.camera.position.distanceTo(__modelViewerTest.controls.target))<d);
   }
   assert.deepEqual(errors,[]);assert.deepEqual(await page.evaluate(()=>__modelViewerTest.errors),[]);
   if(mode==='crash'){
    const killed=spawnSync('C:/Windows/System32/taskkill.exe',['/PID',String(state.browser_pid),'/F','/T'],{encoding:'utf8',windowsHide:true});assert.equal(killed.status,0,killed.stderr);
   }else await page.close();
   await until(()=>read().closed_at&&read().browser_pid===state.browser_pid);
   await until(async()=>!(await portOpen(state.port)));
   await until(async()=>!(await portOpen(Number(port))));
   await until(()=>child.exitCode!==null);assert.equal(child.exitCode,0);
   assert(!alive(state.server_pid));assert(!alive(state.browser_pid));
   results.push({mode,exit_reason:read().exit_reason,listener_closed:true,supervisor_closed:true,browser_closed:true,launcher_exit:child.exitCode,sha256:state.sha256,framing});
  }catch(error){
   const evidence={mode,error:String(error),sha256:expected.sha256};
   if(page)try{evidence.url=page.url();evidence.state=await page.evaluate(()=>({status:document.querySelector('#status')?.textContent,errors:window.__modelViewerTest?.errors,loaded:window.__modelViewerState}));await page.screenshot({path:path.join(out,'browser-failed-'+mode+'.png')});}catch{}
   fs.writeFileSync(path.join(out,'browser-failed-'+mode+'.json'),JSON.stringify(evidence,null,2));throw error;
  }finally{
   if(browser)try{await browser.close()}catch{}
   if(state&&!read().closed_at)spawnSync('C:/Windows/System32/taskkill.exe',['/PID',String(state.browser_pid),'/F','/T'],{windowsHide:true});
  }
 }
 const report={model:'workshop-interior',sha256:expected.sha256,triangles:expected.triangles,meshes:expected.meshes,orbit:true,zoom:true,render_errors:[],results};
 fs.writeFileSync(path.join(out,'browser-validation.json'),JSON.stringify(report,null,2));console.log(JSON.stringify(report));
})().catch(e=>{console.error(e);process.exitCode=1});
