/* Exercise the real hospital restroom launcher, renderer and owned-window lifetime. */
const {chromium}=require('C:/Users/Freds/AppData/Local/hermes/hermes-agent/node_modules/playwright');
const fs=require('fs'),path=require('path'),assert=require('assert'),net=require('net');
const {spawn,spawnSync}=require('child_process');
const root=path.resolve(__dirname,'../..'),out=path.join(root,'output/hospital-restroom');
const delay=ms=>new Promise(r=>setTimeout(r,ms));
const read=()=>JSON.parse(fs.readFileSync(path.join(out,'review-session.json'),'utf8'));
async function until(fn,timeout=60000){const end=Date.now()+timeout;while(Date.now()<end){const v=await fn();if(v)return v;await delay(150)}throw Error('Timed out waiting for hospital restroom review state')}
async function portOpen(port){return new Promise(r=>{const s=net.connect({host:'127.0.0.1',port});s.on('connect',()=>{s.destroy();r(true)});s.on('error',()=>r(false))})}
function alive(pid){const r=spawnSync('powershell.exe',['-NoProfile','-Command',`if(Get-Process -Id ${Number(pid)} -ErrorAction SilentlyContinue){exit 0}else{exit 1}`],{windowsHide:true});return r.status===0}
function stateIfFresh(before){if(!fs.existsSync(path.join(out,'review-session.json')))return false;const s=read();return s.opened_at>=before&&!s.closed_at&&s}
(async()=>{
 const metadata=JSON.parse(fs.readFileSync(path.join(root,'assets/environment_3d/hospital_restroom/hospital_restroom.asset.json'),'utf8'));
 const expected={sha256:metadata.sha256,meshes:metadata.authored_mesh_objects,triangles:metadata.authored_triangles};
 const results=[];
 for(const mode of ['close','crash','unchanged-reopen']){
  // Edge may leave a stale debugging-port file in its persistent profile.
  // Never disturb an already running review or its browser profile.
  if(fs.existsSync(path.join(out,'review-session.json'))){
   const previous=read();
   if(alive(previous.server_pid)||alive(previous.browser_pid)) throw Error('Review session already running; refusing to interfere');
  }
  const stalePort=path.join(out,'browser-profile','DevToolsActivePort');
  if(fs.existsSync(stalePort)) fs.unlinkSync(stalePort);
  const before=Date.now()/1000;console.log('LAUNCH',mode,before);
  const child=spawn('C:/Windows/System32/cscript.exe',['//nologo',path.join(root,'Abrir modelo Sanitario hospitalar.vbs')],{cwd:root,windowsHide:true,env:{...process.env,G19_REVIEW_QA:'1'},stdio:'ignore'});
  let browser,state;
  try{
   state=await until(()=>stateIfFresh(before));console.log('SESSION',JSON.stringify(state));
   const endpointFile=path.join(state.profile,'DevToolsActivePort');
   const port=await until(async()=>{if(!fs.existsSync(endpointFile))return false;const p=fs.readFileSync(endpointFile,'utf8').trim().split(/\r?\n/)[0];return await portOpen(Number(p))&&p});
   browser=await chromium.connectOverCDP('http://127.0.0.1:'+port);
   const page=await until(()=>browser.contexts().flatMap(c=>c.pages()).find(p=>p.url().includes('127.0.0.1:'+state.port)));
   const errors=[];page.on('pageerror',e=>errors.push(String(e)));page.on('console',m=>{if(m.type()==='error')errors.push(m.text())});
   await page.waitForFunction(()=>window.__modelViewerState?.loaded,null,{timeout:60000});
   assert.equal(await page.evaluate(()=>__modelViewerState.meshes),expected.meshes);
   assert.equal(state.sha256,expected.sha256);
   if(mode==='close'){
    await page.setViewportSize({width:1200,height:820});
    for(const [name,view] of [['hero','three-quarter'],['front','front'],['reverse','reverse'],['top','top']]){
     await page.evaluate(v=>__modelViewerTest.setView(v),view);await delay(350);
     const framing=await page.evaluate(()=>{
      const {scene,camera}=__modelViewerTest;let tested=0,outside=0;
      scene.updateMatrixWorld(true);camera.updateMatrixWorld(true);
      scene.traverse(n=>{if(!n.isMesh||n.geometry.type==='PlaneGeometry')return;
       n.geometry.computeBoundingBox();const b=n.geometry.boundingBox;
       for(const x of [b.min.x,b.max.x])for(const y of [b.min.y,b.max.y])for(const z of [b.min.z,b.max.z]){
        const p=camera.position.clone().set(x,y,z).applyMatrix4(n.matrixWorld).project(camera);tested++;
        if(Math.abs(p.x)>.99||Math.abs(p.y)>.99||p.z< -1||p.z>1)outside++;
       }
      });return {tested,outside};
     });
     assert(framing.tested>=expected.meshes*8);assert.equal(framing.outside,0,'Clipped model in '+view);
     await page.screenshot({path:path.join(out,'browser-'+name+'.png')});
    }
    await page.evaluate(()=>__modelViewerTest.setView('front'));
    const beforeOrbit=await page.evaluate(()=>__modelViewerTest.camera.position.toArray());
    await page.mouse.move(400,400);await page.mouse.down();await page.mouse.move(660,460,{steps:12});await page.mouse.up();await delay(400);
    assert.notDeepEqual(await page.evaluate(()=>__modelViewerTest.camera.position.toArray()),beforeOrbit);
    const d=await page.evaluate(()=>__modelViewerTest.camera.position.distanceTo(__modelViewerTest.controls.target));
    await page.mouse.wheel(0,-250);await delay(400);
    assert(await page.evaluate(()=>__modelViewerTest.camera.position.distanceTo(__modelViewerTest.controls.target))<d);
    assert.deepEqual(errors,[]);assert.deepEqual(await page.evaluate(()=>__modelViewerTest.errors),[]);
   }
   if(mode==='crash'){
    const killed=spawnSync('C:/Windows/System32/taskkill.exe',['/PID',String(state.browser_pid),'/F','/T'],{encoding:'utf8',windowsHide:true});
    assert.equal(killed.status,0,killed.stderr);
   }else await page.close();
   await until(()=>read().closed_at&&read().browser_pid===state.browser_pid);
   await until(async()=>!(await portOpen(state.port)));
   await until(async()=>!(await portOpen(Number(port))));
   await until(()=>child.exitCode!==null);
   assert.equal(child.exitCode,0);
   assert(!alive(state.server_pid),'Owned Python supervisor still running');
   assert(!alive(state.browser_pid),'Owned browser still running');
   results.push({mode,exit_reason:read().exit_reason,listener_closed:true,supervisor_closed:true,browser_closed:true,launcher_exit:child.exitCode,sha256:state.sha256});
  }finally{
   if(browser)try{await browser.close()}catch{}
   if(state&&!read().closed_at)spawnSync('C:/Windows/System32/taskkill.exe',['/PID',String(state.browser_pid),'/F','/T'],{windowsHide:true});
  }
 }
 const report={model:'hospital-restroom',triangles:expected.triangles,meshes:expected.meshes,orbit:true,zoom:true,render_errors:[],results};
 fs.writeFileSync(path.join(out,'browser-validation.json'),JSON.stringify(report,null,2));console.log(JSON.stringify(report));
})().catch(e=>{console.error(e);process.exitCode=1});