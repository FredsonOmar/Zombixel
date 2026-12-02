/* Exercise the real footbridge launcher, renderer and owned-window lifetime. */
const {chromium}=require('C:/Users/Freds/AppData/Local/hermes/hermes-agent/node_modules/playwright');
const fs=require('fs'),path=require('path'),assert=require('assert'),net=require('net');
const {spawn,spawnSync}=require('child_process');
const root=path.resolve(__dirname,'../..'),out=path.join(root,'output/telecom-lattice-mast');
const delay=ms=>new Promise(r=>setTimeout(r,ms));
const read=()=>JSON.parse(fs.readFileSync(path.join(root,'output/telecom-lattice-mast/viewer_runtime/review-session.json'),'utf8'));
async function until(fn,timeout=60000){const end=Date.now()+timeout;while(Date.now()<end){const v=await fn();if(v)return v;await delay(150)}throw Error('Timed out waiting for cabin review state')}
async function portOpen(port){return new Promise(r=>{const s=net.connect({host:'127.0.0.1',port});s.on('connect',()=>{s.destroy();r(true)});s.on('error',()=>r(false))})}
function alive(pid){const r=spawnSync('powershell.exe',['-NoProfile','-Command',`if(Get-Process -Id ${Number(pid)} -ErrorAction SilentlyContinue){exit 0}else{exit 1}`],{windowsHide:true});return r.status===0}
function stateIfFresh(before){if(!fs.existsSync(path.join(root,'output/telecom-lattice-mast/viewer_runtime/review-session.json')))return false;const s=read();return s.opened_at>=before&&!s.closed_at&&s}
function endpointSnapshot(file){try{const s=fs.statSync(file);return {signature:[s.ino,s.birthtimeMs,s.mtimeMs,s.size].join(':'),text:fs.readFileSync(file,'utf8')}}catch(e){if(e.code==='ENOENT')return null;throw e}}
(async()=>{
 const fixture=process.env.MAST_QA_FOOTBRIDGE==='1';
 const model=fixture?'assets/environment_3d/pedestrian_footbridge/passarela_metalica.glb':'assets/environment_3d/telecom_lattice_mast/mastro_telecom.glb';
 const raw=fs.readFileSync(path.join(root,model));
 const expected={sha256:require('crypto').createHash('sha256').update(raw).digest('hex'),meshes:JSON.parse(fs.readFileSync(path.join(root,model.replace(/\.glb$/,'.asset.json')),'utf8')).meshes};
 const results=[];
 for(const mode of ['close','crash','unchanged-reopen']){
  // Require a new endpoint identity rather than trusting a stale live port.
  const stale=path.join(out,'viewer_runtime','browser-profile','DevToolsActivePort');
  const previousEndpoint=endpointSnapshot(stale);
  const before=Date.now()/1000;console.log('LAUNCH',mode,before);
  const child=spawn('C:/Windows/System32/cscript.exe',['//nologo',path.join(root,'Abrir modelo Mastro de telecom.vbs')],{cwd:root,windowsHide:true,env:{...process.env,G19_REVIEW_QA:'1',MAST_QA_FOOTBRIDGE:process.env.MAST_QA_FOOTBRIDGE||'0'},stdio:'ignore'});
  let browser,state;
  try{
   state=await until(()=>stateIfFresh(before));console.log('SESSION',JSON.stringify(state));
   const endpointFile=path.join(state.profile,'DevToolsActivePort');
   const port=await until(async()=>{const fresh=endpointSnapshot(endpointFile);if(!fresh||(previousEndpoint&&fresh.signature===previousEndpoint.signature&&fresh.text===previousEndpoint.text))return false;const [p,browserPath]=fresh.text.trim().split(/\r?\n/);if(!/^\d+$/.test(p)||!browserPath?.startsWith('/devtools/browser/'))return false;return await portOpen(Number(p))&&p});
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
   await until(()=>!alive(state.server_pid));
   await until(()=>!alive(state.browser_pid));
   results.push({mode,exit_reason:read().exit_reason,listener_closed:true,supervisor_closed:true,browser_closed:true,launcher_exit:child.exitCode,sha256:state.sha256});
  }catch(e){
   const diag={mode,error:String(e),stack:e.stack,state, url:browser?.contexts().flatMap(c=>c.pages()).map(p=>p.url())};
   fs.writeFileSync(path.join(out,'browser-failure.json'),JSON.stringify(diag,null,2));
   if(browser)for(const p of browser.contexts().flatMap(c=>c.pages()))try{await p.screenshot({path:path.join(out,'browser-failure.png'),timeout:5000})}catch{}
   throw e;
  }finally{
   if(browser)try{await browser.close()}catch{}
   if(state&&!read().closed_at)spawnSync('C:/Windows/System32/taskkill.exe',['/PID',String(state.browser_pid),'/F','/T'],{windowsHide:true});
  }
 }
 const report={model,fixture,orbit:true,zoom:true,render_errors:[],results};
 fs.writeFileSync(path.join(out,'browser-validation.json'),JSON.stringify(report,null,2));console.log(JSON.stringify(report));
})().catch(e=>{console.error(e);process.exitCode=1});