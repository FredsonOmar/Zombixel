/* Adapted from the verified hospital-entrance launcher acceptance harness. */
const {chromium}=require('C:/Users/Freds/AppData/Local/hermes/hermes-agent/node_modules/playwright');
const fs=require('fs'),path=require('path'),assert=require('assert'),net=require('net');
const {spawn,spawnSync}=require('child_process');
const root=path.resolve(__dirname,'../..'),out=path.join(root,'output/hospital-nursing-station');
const delay=ms=>new Promise(r=>setTimeout(r,ms));
const read=()=>JSON.parse(fs.readFileSync(path.join(out,'review-session.json'),'utf8'));
async function until(fn,timeout=60000){const end=Date.now()+timeout;while(Date.now()<end){const v=await fn();if(v)return v;await delay(150)}throw Error('Timed out waiting for nursing review state')}
async function portOpen(port){return new Promise(r=>{const s=net.connect({host:'127.0.0.1',port});s.setTimeout(800,()=>{s.destroy();r(false)});s.on('connect',()=>{s.destroy();r(true)});s.on('error',()=>r(false))})}
function identity(pid){
 const r=spawnSync('powershell.exe',['-NoProfile','-Command',`$p=Get-CimInstance Win32_Process -Filter 'ProcessId = ${Number(pid)}'; if($p){$p | Select-Object ProcessId,CreationDate,ExecutablePath,CommandLine | ConvertTo-Json -Compress}`],{windowsHide:true,encoding:'utf8'});
 if(r.status!==0)throw Error('Process identity query failed: '+r.stderr);
 return r.stdout.trim()?JSON.parse(r.stdout):null;
}
function sameProcess(old){const now=identity(old.ProcessId);return !!now&&now.CreationDate===old.CreationDate&&now.ExecutablePath===old.ExecutablePath&&now.CommandLine===old.CommandLine}
const safeIdentity=p=>({pid:p.ProcessId,creation:p.CreationDate,executable:p.ExecutablePath});
const snapshot=p=>({size:fs.statSync(p).size,mtimeMs:fs.statSync(p).mtimeMs,sha256:require('crypto').createHash('sha256').update(fs.readFileSync(p)).digest('hex')});
(async()=>{
 const probe=spawnSync('python',['-c',"import json; from tools.hospital_nursing_station.review import prepare; print(json.dumps(prepare()[3]))"],{cwd:root,encoding:'utf8',windowsHide:true});
 assert.equal(probe.status,0,probe.stderr);const expected=JSON.parse(probe.stdout);
 const modelPath=path.join(root,'assets/environment_3d/hospital_nursing_station/hospital_nursing_station.glb');
 const results=[];let stableModel,stablePage;
 for(const mode of ['close','crash','unchanged-reopen']){
  const before=Date.now()/1000;
  const child=spawn('C:/Windows/System32/cscript.exe',['//nologo',path.join(root,'Abrir modelo Sala de enfermagem.vbs')],{cwd:root,windowsHide:true,env:{...process.env,G19_REVIEW_QA:'1'},stdio:'ignore'});
  let browser,state,serverId,browserId;
  try{
   state=await until(()=>{if(!fs.existsSync(path.join(out,'review-session.json')))return false;const s=read();return s.opened_at>=before&&!s.closed_at&&s});
   serverId=identity(state.server_pid);browserId=identity(state.browser_pid);
   assert(serverId&&browserId);assert(serverId.CommandLine.includes('hospital_nursing_station')&&browserId.CommandLine.includes(state.profile));
   const endpoint=path.join(state.profile,'DevToolsActivePort');
   const port=await until(async()=>{if(!fs.existsSync(endpoint)||fs.statSync(endpoint).mtimeMs<before*1000-1000)return false;const p=Number(fs.readFileSync(endpoint,'utf8').trim().split(/\r?\n/)[0]);return await portOpen(p)&&p});
   browser=await chromium.connectOverCDP('http://127.0.0.1:'+port,{timeout:30000});
   const page=await until(()=>browser.contexts().flatMap(c=>c.pages()).find(p=>p.url().includes('127.0.0.1:'+state.port)));
   const errors=[];page.on('pageerror',e=>errors.push(String(e)));page.on('console',m=>{if(m.type()==='error')errors.push(m.text())});
   await page.waitForFunction(()=>window.__modelViewerState?.loaded,null,{timeout:60000});
   assert.equal(await page.evaluate(()=>__modelViewerState.meshes),expected.meshes);assert.equal(state.sha256,expected.sha256);
   const modelNow=snapshot(modelPath),pageNow=snapshot(path.join(out,'review.html'));
   if(stableModel){assert.deepEqual(modelNow,stableModel);assert.deepEqual(pageNow,stablePage)}else{stableModel=modelNow;stablePage=pageNow}
   if(mode==='close'){
    await page.setViewportSize({width:1200,height:820});
    for(const [name,view] of [['hero','three-quarter'],['front','front'],['reverse','reverse'],['top','top']]){
     await page.evaluate(v=>__modelViewerTest.setView(v),view);await delay(350);await page.screenshot({path:path.join(out,'browser-'+name+'.png')});
    }
    await page.evaluate(()=>__modelViewerTest.setView('front'));
    const pos=await page.evaluate(()=>__modelViewerTest.camera.position.toArray());
    await page.mouse.move(400,400);await page.mouse.down();await page.mouse.move(650,455,{steps:12});await page.mouse.up();await delay(400);
    assert.notDeepEqual(await page.evaluate(()=>__modelViewerTest.camera.position.toArray()),pos);
    const d=await page.evaluate(()=>__modelViewerTest.camera.position.distanceTo(__modelViewerTest.controls.target));
    await page.mouse.wheel(0,-250);await delay(400);assert(await page.evaluate(()=>__modelViewerTest.camera.position.distanceTo(__modelViewerTest.controls.target))<d);
    assert.deepEqual(errors,[]);assert.deepEqual(await page.evaluate(()=>__modelViewerTest.errors),[]);
   }
   if(mode==='crash'){
    assert(sameProcess(browserId));const killed=spawnSync('C:/Windows/System32/taskkill.exe',['/PID',String(state.browser_pid),'/F','/T'],{encoding:'utf8',windowsHide:true});assert.equal(killed.status,0,killed.stderr);
   }else await page.close();
   await until(()=>read().closed_at&&read().browser_pid===state.browser_pid);
   await until(async()=>!(await portOpen(state.port)));await until(async()=>!(await portOpen(port)));
   await until(()=>child.exitCode!==null);assert.equal(child.exitCode,0);
   await until(()=>!sameProcess(serverId));await until(()=>!sameProcess(browserId));
   results.push({mode,exit_reason:read().exit_reason,listener_closed:true,supervisor_closed:true,browser_closed:true,server_identity:safeIdentity(serverId),browser_identity:safeIdentity(browserId),launcher_exit:child.exitCode,sha256:state.sha256});
  }finally{
   if(browser)try{await browser.close()}catch{}
   if(state&&browserId&&!read().closed_at&&sameProcess(browserId))spawnSync('C:/Windows/System32/taskkill.exe',['/PID',String(state.browser_pid),'/F','/T'],{windowsHide:true});
  }
 }
 const report={model:'hospital-nursing-station',meshes:expected.meshes,orbit:true,zoom:true,render_errors:[],unchanged_model:stableModel,unchanged_page:stablePage,results};
 fs.writeFileSync(path.join(out,'browser-validation.json'),JSON.stringify(report,null,2));console.log(JSON.stringify(report));
})().catch(e=>{console.error(e);process.exitCode=1});
