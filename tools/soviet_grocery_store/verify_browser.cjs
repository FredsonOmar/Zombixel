/* Exercise the real grocery launcher, viewer controls, close and crash cleanup. */
const {chromium}=require('C:/Users/Freds/AppData/Local/hermes/hermes-agent/node_modules/playwright');
const fs=require('fs'),path=require('path'),assert=require('assert'),net=require('net');
const {spawn,spawnSync}=require('child_process');
const root=path.resolve(__dirname,'../..'),out=path.join(root,'output/soviet-grocery-store');
const delay=ms=>new Promise(r=>setTimeout(r,ms));
const read=()=>JSON.parse(fs.readFileSync(path.join(out,'review-session.json'),'utf8'));
async function until(fn,timeout=60000){const end=Date.now()+timeout;while(Date.now()<end){const v=await fn();if(v)return v;await delay(150)}throw Error('Timed out waiting for grocery review')}
function portOpen(port){return new Promise(resolve=>{const s=net.connect({host:'127.0.0.1',port});s.on('connect',()=>{s.destroy();resolve(true)});s.on('error',()=>resolve(false))})}
function fresh(before){if(!fs.existsSync(path.join(out,'review-session.json')))return false;const s=read();return s.opened_at>=before&&!s.closed_at&&s}
(async()=>{
 const meta=JSON.parse(fs.readFileSync(path.join(root,'assets/environment_3d/soviet_grocery_store/soviet_grocery_store.asset.json'),'utf8'));
 const results=[];
 for(const mode of ['close','crash']){
  const before=Date.now()/1000;
  const child=spawn('C:/Windows/System32/cscript.exe',['//nologo',path.join(root,'Abrir modelo Mercearia soviética.vbs')],{cwd:root,env:{...process.env,G19_REVIEW_QA:'1'},stdio:'ignore'});
  let browser,state;
  try{
   state=await until(()=>fresh(before));
   const endpoint=path.join(state.profile,'DevToolsActivePort');
   const cdpPort=await until(async()=>{if(!fs.existsSync(endpoint))return false;const p=fs.readFileSync(endpoint,'utf8').trim().split(/\r?\n/)[0];return await portOpen(Number(p))&&Number(p)});
   browser=await chromium.connectOverCDP('http://127.0.0.1:'+cdpPort);
   const page=await until(()=>browser.contexts().flatMap(c=>c.pages()).find(p=>p.url().includes('127.0.0.1:'+state.port)));
   const errors=[];page.on('pageerror',e=>errors.push(String(e)));page.on('console',m=>{if(m.type()==='error')errors.push(m.text())});
   await page.waitForFunction(()=>window.__modelViewerState?.loaded,null,{timeout:60000});
   assert.equal(await page.evaluate(()=>__modelViewerState.meshes),meta.meshes);
   assert.equal(state.sha256,meta.sha256);
   if(mode==='close'){
    await page.setViewportSize({width:1200,height:900});
    for(const [name,view] of [['hero','three-quarter'],['front','front'],['roof','top'],['rear','reverse']]){
     await page.evaluate(v=>__modelViewerTest.setView(v),view);await delay(350);
     await page.screenshot({path:path.join(out,'browser-'+name+'.png')});
    }
    await page.evaluate(()=>__modelViewerTest.setView('front'));
    const beforeOrbit=await page.evaluate(()=>__modelViewerTest.camera.position.toArray());
    await page.mouse.move(430,400);await page.mouse.down();await page.mouse.move(690,455,{steps:12});await page.mouse.up();await delay(400);
    assert.notDeepEqual(await page.evaluate(()=>__modelViewerTest.camera.position.toArray()),beforeOrbit);
    const distance=await page.evaluate(()=>__modelViewerTest.camera.position.distanceTo(__modelViewerTest.controls.target));
    await page.mouse.wheel(0,-250);await delay(400);
    assert(await page.evaluate(()=>__modelViewerTest.camera.position.distanceTo(__modelViewerTest.controls.target))<distance);
    assert.deepEqual(errors,[]);assert.deepEqual(await page.evaluate(()=>__modelViewerTest.errors),[]);
    await page.close();
   }else{
    const killed=spawnSync('C:/Windows/System32/taskkill.exe',['/PID',String(state.browser_pid),'/F','/T'],{encoding:'utf8'});
    const remains=spawnSync('C:/Windows/System32/tasklist.exe',['/FI','PID eq '+String(state.browser_pid),'/FO','CSV','/NH'],{encoding:'utf8'});
    assert(!remains.stdout.includes('"'+String(state.browser_pid)+'"'),`Owned browser process survived forced close: ${killed.stdout} ${killed.stderr}`);
    // taskkill can return nonzero when an already-exiting child vanished during /T;
    // process absence plus the supervisor/listener readback is the lifecycle proof.
   }
   await until(()=>read().closed_at&&read().browser_pid===state.browser_pid);
   await until(async()=>!(await portOpen(state.port)));
   await until(async()=>!(await portOpen(Number(cdpPort))));
   await until(()=>child.exitCode!==null);
   assert.equal(child.exitCode,0);
   results.push({mode,exit_reason:read().exit_reason,viewer_loaded:true,sha256:state.sha256,listener_closed:true,launcher_exit:child.exitCode});
  }finally{
   if(browser)try{await browser.close()}catch{}
   if(state&&!read().closed_at)spawnSync('C:/Windows/System32/taskkill.exe',['/PID',String(state.browser_pid),'/F','/T']);
  }
 }
 const report={model:meta.id,meshes:meta.meshes,triangles:meta.triangles,orbit:true,zoom:true,render_errors:[],results};
 fs.writeFileSync(path.join(out,'browser-validation.json'),JSON.stringify(report,null,2));console.log(JSON.stringify(report));
})().catch(e=>{console.error(e);process.exitCode=1});
