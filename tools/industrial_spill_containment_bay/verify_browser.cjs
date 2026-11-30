/* Exercise the real independent structure launcher, renderer and owned-window lifetime. */
const {chromium}=require('C:/Users/Freds/AppData/Local/hermes/hermes-agent/node_modules/playwright');
const fs=require('fs'),path=require('path'),assert=require('assert'),net=require('net');
const {spawn,spawnSync}=require('child_process');
const root=path.resolve(__dirname,'../..'),out=path.join(root,'tools/industrial_spill_containment_bay/runtime');
const delay=ms=>new Promise(r=>setTimeout(r,ms));
const read=()=>JSON.parse(fs.readFileSync(path.join(out,'review-session.json'),'utf8'));
async function until(fn,timeout=60000){const end=Date.now()+timeout;while(Date.now()<end){const v=await fn();if(v)return v;await delay(150)}throw Error('Timed out waiting for structure review state')}
async function portOpen(port){return new Promise(r=>{const s=net.connect({host:'127.0.0.1',port});s.on('connect',()=>{s.destroy();r(true)});s.on('error',()=>r(false))})}
function identity(pid){
 const r=spawnSync('powershell.exe',['-NoProfile','-Command',`$p=Get-CimInstance Win32_Process -Filter 'ProcessId = ${Number(pid)}'; if($p){$p | Select-Object ProcessId,CreationDate,ExecutablePath,CommandLine | ConvertTo-Json -Compress}`],{windowsHide:true,encoding:'utf8'});
 if(r.status!==0)throw Error('Falha consultando identidade de processo: '+r.stderr);
 return r.stdout.trim()?JSON.parse(r.stdout):null;
}
function sameProcess(original){const now=identity(original.ProcessId);return !!now&&now.CreationDate===original.CreationDate&&now.ExecutablePath===original.ExecutablePath&&now.CommandLine===original.CommandLine}
function stateIfFresh(before){if(!fs.existsSync(path.join(out,'review-session.json')))return false;const s=read();return s.opened_at>=before&&!s.closed_at&&s}
function endpointSnapshot(file){try{const s=fs.statSync(file);return {text:fs.readFileSync(file,'utf8'),ino:s.ino,birth:s.birthtimeMs,mtime:s.mtimeMs,size:s.size}}catch(e){if(e.code==='ENOENT')return null;throw e}}
function freshEndpoint(previous,current){
 if(!current||JSON.stringify(previous)===JSON.stringify(current))return false;
 const lines=current.text.trim().split(/\r?\n/),port=Number(lines[0]);
 return Number.isInteger(port)&&port>0&&port<65536&&lines[1]?.startsWith('/devtools/browser/')?port:false;
}
assert.equal(freshEndpoint(null,null),false);
const stale={text:'1234\n/devtools/browser/old',ino:1,birth:1,mtime:1,size:34};
assert.equal(freshEndpoint(stale,{...stale}),false);
assert.equal(freshEndpoint(null,{...stale,text:'1234\n'}),false);
assert.equal(freshEndpoint(stale,{...stale,text:'4321\n/devtools/browser/new',mtime:2}),4321);
(async()=>{
 const probe=spawnSync('python',['-B','-c',"import json; from tools.industrial_spill_containment_bay.review import prepare; print(json.dumps(prepare()[3]))"],{cwd:root,encoding:'utf8',windowsHide:true}); if(probe.status!==0) throw Error('Modelo indisponível ou inválido: '+probe.stderr); const expected=JSON.parse(probe.stdout);
 const results=[];
 const modelPath=path.join(root,'assets/environment_3d/industrial_spill_containment_bay/plataforma_contencao.glb');
 const snapshot=p=>({size:fs.statSync(p).size,mtimeMs:fs.statSync(p).mtimeMs,sha256:require('crypto').createHash('sha256').update(fs.readFileSync(p)).digest('hex')});
 let stableModel,stablePage;
 for(const mode of ['close','crash','unchanged-reopen']){
  const before=Date.now()/1000;
  const endpointFile=path.join(out,'browser-profile','DevToolsActivePort');
  const previousEndpoint=endpointSnapshot(endpointFile);
  const child=spawn('C:/Windows/System32/cscript.exe',['//nologo',path.join(root,'Abrir modelo Plataforma de contencao.vbs')],{cwd:root,windowsHide:true,env:{...process.env,G19_REVIEW_QA:'1'},stdio:'ignore'});
  let browser,state,serverIdentity,browserIdentity;
  try{
   state=await until(()=>stateIfFresh(before));
   serverIdentity=identity(state.server_pid); browserIdentity=identity(state.browser_pid);
   assert(serverIdentity&&browserIdentity,'Não foi possível registrar identidade dos processos');
   assert(serverIdentity.CommandLine.includes('industrial_spill_containment_bay')&&browserIdentity.CommandLine.includes(state.profile),'Processos não correspondem ao viewer próprio');
   assert.equal(endpointFile,path.join(state.profile,'DevToolsActivePort'));
   const port=await until(async()=>{const p=freshEndpoint(previousEndpoint,endpointSnapshot(endpointFile));return p&&await portOpen(p)&&p});
   browser=await chromium.connectOverCDP('http://127.0.0.1:'+port);
   const page=await until(()=>browser.contexts().flatMap(c=>c.pages()).find(p=>p.url().includes('127.0.0.1:'+state.port)));
   await page.context().route('**/*',route=>{const url=new URL(route.request().url());return ['127.0.0.1','localhost'].includes(url.hostname)||url.protocol==='blob:'?route.continue():route.abort()});
   const errors=[];page.on('pageerror',e=>errors.push(String(e)));page.on('console',m=>{if(m.type()==='error')errors.push(m.text())});
   try{await page.waitForFunction(()=>window.__modelViewerState?.loaded,null,{timeout:60000})}
   catch(error){await page.screenshot({path:path.join(out,'browser-failed.png')});console.error('VIEWER_DIAGNOSTIC',await page.evaluate(()=>({url:location.href,status:document.querySelector('#status')?.textContent,errors:window.__modelViewerTest?.errors})),errors);throw error}
   assert.equal(await page.evaluate(()=>__modelViewerState.meshes),expected.meshes);
   assert.equal(state.sha256,expected.sha256);
   const modelNow=snapshot(modelPath),pageNow=snapshot(path.join(out,'review.html'));
   if(stableModel){assert.deepEqual(modelNow,stableModel,'Modelo alterado entre aberturas');assert.deepEqual(pageNow,stablePage,'Página alterada entre aberturas sem mudança');}
   else{stableModel=modelNow;stablePage=pageNow;}
   if(mode==='close'){
    await page.setViewportSize({width:1200,height:820});
    for(const [name,view] of [['hero','three-quarter'],['front','front'],['reverse','reverse'],['top','top']]){
     await page.locator('[data-view="'+(view==='three-quarter'?'reset':view)+'"]').click();await delay(500);
     const outside=await page.evaluate(()=>{const t=__modelViewerTest;let model;t.scene.traverse(n=>{if(n.isMesh&&n.parent!==t.scene&&!model)model=n.parent});if(!model)throw Error('Missing loaded mesh subtree');while(model.parent&&model.parent!==t.scene)model=model.parent;model.updateWorldMatrix(true,true);t.camera.updateMatrixWorld();const THREEBOX=model.children.find(n=>n.isMesh);let points=[];model.traverse(n=>{if(!n.isMesh)return;const a=n.geometry.attributes.position;for(let i=0;i<a.count;i++){const p=t.camera.position.clone().set(a.getX(i),a.getY(i),a.getZ(i)).applyMatrix4(n.matrixWorld).project(t.camera);if(Math.abs(p.x)>1.001||Math.abs(p.y)>1.001||p.z< -1||p.z>1)points.push([p.x,p.y,p.z]);}});return points.slice(0,3)});assert.deepEqual(outside,[],'Geometry cropped in '+view);
     await page.screenshot({path:path.join(out,'browser-'+name+'.png')});
    }
    await page.locator('[data-view="reset"]').click();await delay(500);
   const resetPosition=await page.evaluate(()=>__modelViewerTest.camera.position.toArray());
   await page.evaluate(()=>__modelViewerTest.setView('front'));
    const beforeOrbit=await page.evaluate(()=>__modelViewerTest.camera.position.toArray());
    await page.mouse.move(400,400);await page.mouse.down();await page.mouse.move(660,460,{steps:12});await page.mouse.up();await delay(400);
    assert.notDeepEqual(await page.evaluate(()=>__modelViewerTest.camera.position.toArray()),beforeOrbit);
    const d=await page.evaluate(()=>__modelViewerTest.camera.position.distanceTo(__modelViewerTest.controls.target));
    await page.mouse.wheel(0,-250);await delay(400);
    assert(await page.evaluate(()=>__modelViewerTest.camera.position.distanceTo(__modelViewerTest.controls.target))<d);
    await page.locator('[data-view="reset"]').click();await delay(500);
   const resetAgain=await page.evaluate(()=>__modelViewerTest.camera.position.toArray());
   assert(resetAgain.every((v,i)=>Math.abs(v-resetPosition[i])<1e-5),'Reset did not restore framing after orbit/zoom');
   assert.deepEqual(errors,[]);assert.deepEqual(await page.evaluate(()=>__modelViewerTest.errors),[]);
   }
   if(mode==='crash'){
    assert(sameProcess(browserIdentity),'Identidade do navegador mudou antes do crash');
    const killed=spawnSync('C:/Windows/System32/taskkill.exe',['/PID',String(state.browser_pid),'/F','/T'],{encoding:'utf8',windowsHide:true});
    assert.equal(killed.status,0,killed.stderr);
   }else await page.close();
   await until(()=>read().closed_at&&read().browser_pid===state.browser_pid);
   await until(async()=>!(await portOpen(state.port)));
   await until(async()=>!(await portOpen(Number(port))));
   await until(()=>child.exitCode!==null);
   assert.equal(child.exitCode,0);
   await until(()=>!sameProcess(serverIdentity));
   await until(()=>!sameProcess(browserIdentity));
   results.push({mode,exit_reason:read().exit_reason,listener_closed:true,supervisor_closed:true,browser_closed:true,server_identity:serverIdentity,browser_identity:browserIdentity,launcher_exit:child.exitCode,sha256:state.sha256});
  }finally{
   if(browser)try{await browser.close()}catch{}
   if(state&&browserIdentity&&!read().closed_at&&sameProcess(browserIdentity))spawnSync('C:/Windows/System32/taskkill.exe',['/PID',String(state.browser_pid),'/F','/T'],{windowsHide:true});
  }
 }
 const report={model:'industrial-spill-containment-bay',meshes:expected.meshes,orbit:true,zoom:true,render_errors:[],unchanged_model:stableModel,unchanged_page:stablePage,results};
 fs.writeFileSync(path.join(out,'browser-validation.json'),JSON.stringify(report,null,2));console.log(JSON.stringify(report));
})().catch(e=>{console.error(e);process.exitCode=1});
