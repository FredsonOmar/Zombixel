/* Real launcher acceptance: exact inventory, every GLB, camera, pixels and cleanup. */
const {chromium}=require('C:/Users/Freds/AppData/Local/hermes/hermes-agent/node_modules/playwright');
const fs=require('fs'),path=require('path'),assert=require('assert'),net=require('net'),crypto=require('crypto');
const {spawn,spawnSync}=require('child_process');
const root=path.resolve(__dirname,'../..');
const out=path.join(root,'output/structure-completion-batch/viewer');
const inventoryPath=path.join(root,'output/structure-completion-batch/verified-inventory.json');
const delay=ms=>new Promise(r=>setTimeout(r,ms));
const digest=b=>crypto.createHash('sha256').update(b).digest('hex');
const read=()=>JSON.parse(fs.readFileSync(path.join(out,'review-session.json'),'utf8'));
async function until(fn,timeout=60000){const end=Date.now()+timeout;while(Date.now()<end){const v=await fn();if(v)return v;await delay(175)}throw Error('Timed out waiting for batch viewer state')}
async function portOpen(port){return new Promise(r=>{const s=net.connect({host:'127.0.0.1',port});s.setTimeout(700,()=>{s.destroy();r(false)});s.on('connect',()=>{s.destroy();r(true)});s.on('error',()=>r(false))})}
function identity(pid){const r=spawnSync('powershell.exe',['-NoProfile','-Command',`$p=Get-CimInstance Win32_Process -Filter 'ProcessId = ${Number(pid)}'; if($p){$p | Select-Object ProcessId,CreationDate,ExecutablePath,CommandLine | ConvertTo-Json -Compress}`],{windowsHide:true,encoding:'utf8'});if(r.status!==0)throw Error(r.stderr);return r.stdout.trim()?JSON.parse(r.stdout):null}
function sameProcess(old){const now=identity(old.ProcessId);return !!now&&now.CreationDate===old.CreationDate&&now.ExecutablePath===old.ExecutablePath&&now.CommandLine===old.CommandLine}
const safe=p=>({pid:p.ProcessId,creation:p.CreationDate,executable:p.ExecutablePath});
const snapshot=p=>({size:fs.statSync(p).size,mtimeMs:fs.statSync(p).mtimeMs,sha256:digest(fs.readFileSync(p))});
(async()=>{
 const inventory=JSON.parse(fs.readFileSync(inventoryPath,'utf8'));
 assert.equal(inventory.status,'verified_resource_inventory');assert.deepEqual(inventory.errors,[]);
 const rows=inventory.artifacts,ids=rows.map(r=>r.slug),expected=Object.fromEntries(rows.map(r=>[r.slug,r.sha256]));
 assert.equal(ids.length,inventory.expected_state_files);assert.equal(new Set(ids).size,ids.length);
 const probe=spawnSync('python',['-c','import json; from tools.structure_completion_batch.review import prepare; print(json.dumps(prepare()[1]))'],{cwd:root,encoding:'utf8',windowsHide:true});
 assert.equal(probe.status,0,probe.stderr);assert.deepEqual(JSON.parse(probe.stdout),expected);
 const originalModels=Object.fromEntries(rows.map(r=>[r.slug,snapshot(path.join(root,r.path))]));
 const originalPage=snapshot(path.join(out,'review.html'));
 const results=[],interactions=[];
 for(const mode of ['close','crash','unchanged-reopen']){
  const before=Date.now()/1000;
  const child=spawn('C:/Windows/System32/cscript.exe',['//nologo',path.join(root,'Abrir modelos Lote de estruturas.vbs')],{cwd:root,windowsHide:true,env:{...process.env,STRUCTURE_BATCH_REVIEW_QA:'1'},stdio:'ignore'});
  let browser,state,serverId,browserId,page;
  try{
   state=await until(()=>{if(!fs.existsSync(path.join(out,'review-session.json')))return false;const s=read();return s.opened_at>=before&&!s.closed_at&&s});
   serverId=identity(state.server_pid);browserId=identity(state.browser_pid);
   assert(serverId&&browserId&&serverId.CommandLine.includes('structure_completion_batch')&&browserId.CommandLine.includes(state.profile));
   assert.deepEqual(state.sha256,expected);
   const endpoint=path.join(state.profile,'DevToolsActivePort');
   const port=await until(async()=>{if(!fs.existsSync(endpoint)||fs.statSync(endpoint).mtimeMs<before*1000-1000)return false;const p=Number(fs.readFileSync(endpoint,'utf8').trim().split(/\r?\n/)[0]);return await portOpen(p)&&p});
   browser=await chromium.connectOverCDP('http://127.0.0.1:'+port,{timeout:30000});
   page=await until(()=>browser.contexts().flatMap(c=>c.pages()).find(p=>p.url().includes('127.0.0.1:'+state.port)));
   const errors=[],requests=[];
   page.on('pageerror',e=>errors.push(String(e)));page.on('console',m=>{if(m.type()==='error')errors.push(m.text())});
   await page.route('**/*',route=>{const u=new URL(route.request().url());if(u.hostname==='127.0.0.1'||u.protocol==='blob:'||u.protocol==='data:')return route.continue();requests.push(u.origin);return route.abort()});
   await page.waitForFunction(()=>window.__modelViewerState?.loaded&&window.__modelViewerTest,null,{timeout:60000});
   await page.setViewportSize({width:1350,height:900});
   assert.deepEqual(await page.locator('[data-model]').evaluateAll(es=>es.map(e=>e.dataset.model)),ids);
   const visit=mode==='close'?rows:[rows[0],rows[rows.length-1]];
   for(const row of visit){
    await page.locator(`[data-model="${row.slug}"]`).click();
    await page.waitForFunction(id=>window.__modelViewerState?.loaded&&window.__modelViewerState.slug===id,row.slug,{timeout:60000});
    assert.equal(await page.evaluate(()=>__modelViewerState.meshes),row.meshes,row.slug+' mesh inventory');
    if(mode==='close'){
     await delay(400);
     const framing=await page.evaluate(()=>{
      const {scene,camera,controls}=__modelViewerTest;camera.updateMatrixWorld();let maxX=0,maxY=0,points=0;
      for(const child of scene.children){if(!child.children.length||!child.getObjectByProperty('isMesh',true))continue;child.updateMatrixWorld(true);child.traverse(mesh=>{if(!mesh.isMesh)return;mesh.geometry.computeBoundingBox();const b=mesh.geometry.boundingBox;for(const x of [b.min.x,b.max.x])for(const y of [b.min.y,b.max.y])for(const z of [b.min.z,b.max.z]){const p=controls.target.clone().set(x,y,z).applyMatrix4(mesh.matrixWorld).project(camera);maxX=Math.max(maxX,Math.abs(p.x));maxY=Math.max(maxY,Math.abs(p.y));points++}})}
      return {maxX,maxY,points};
     });
     assert(framing.points>0&&framing.maxX<.98&&framing.maxY<.98,row.slug+' framing '+JSON.stringify(framing));
     const framePath=path.join(out,'browser-'+row.slug+'.png');
     const pixelsBefore=await page.locator('canvas').screenshot();
     await page.screenshot({path:framePath});
     const bounds=await page.locator('canvas').boundingBox();assert(bounds&&bounds.width>200&&bounds.height>200);
     const position=await page.evaluate(()=>__modelViewerTest.camera.position.toArray());
     await page.mouse.move(bounds.x+bounds.width*.40,bounds.y+bounds.height*.50);await page.mouse.down();await page.mouse.move(bounds.x+bounds.width*.64,bounds.y+bounds.height*.57,{steps:12});await page.mouse.up();await delay(350);
     assert.notDeepEqual(await page.evaluate(()=>__modelViewerTest.camera.position.toArray()),position,row.slug+' orbit');
     const pixelsAfter=await page.locator('canvas').screenshot();assert.notEqual(digest(pixelsBefore),digest(pixelsAfter),row.slug+' rendered orbit pixels');
     const distance=await page.evaluate(()=>__modelViewerTest.camera.position.distanceTo(__modelViewerTest.controls.target));
     await page.mouse.wheel(0,-180);await delay(350);assert(await page.evaluate(()=>__modelViewerTest.camera.position.distanceTo(__modelViewerTest.controls.target))<distance,row.slug+' zoom');
     interactions.push({slug:row.slug,sha256:row.sha256,meshes:row.meshes,framing,orbit:true,zoom:true,pixels_changed:true,screenshot:path.relative(root,framePath),screenshot_sha256:digest(fs.readFileSync(framePath))});
    }
   }
   assert.deepEqual(errors,[]);assert.deepEqual(requests,[]);assert.deepEqual(await page.evaluate(()=>__modelViewerTest.errors),[]);
   if(mode==='crash'){
    assert(sameProcess(browserId));const k=spawnSync('C:/Windows/System32/taskkill.exe',['/PID',String(state.browser_pid),'/F','/T'],{windowsHide:true,encoding:'utf8'});assert.equal(k.status,0,k.stderr);
   }else await page.close();
   await until(()=>read().closed_at&&read().browser_pid===state.browser_pid);
   await until(async()=>!(await portOpen(state.port))&&!(await portOpen(port)));
   await until(()=>child.exitCode!==null);assert.equal(child.exitCode,0);
   await until(()=>!sameProcess(serverId)&&!sameProcess(browserId));
   assert.deepEqual(snapshot(path.join(out,'review.html')),originalPage);
   for(const row of rows)assert.deepEqual(snapshot(path.join(root,row.path)),originalModels[row.slug]);
   results.push({mode,listener_closed:true,supervisor_closed:true,browser_closed:true,launcher_exit:child.exitCode,server:safe(serverId),browser:safe(browserId),exit_reason:read().exit_reason,hashes:expected});
  }catch(e){
   const failure={mode,error:String(e),recorded_at:new Date().toISOString()};
   if(page&&!page.isClosed()){
    try{failure.page=await page.evaluate(()=>({url:location.href,status:document.querySelector('#status')?.textContent,state:window.__modelViewerState,errors:window.__modelViewerTest?.errors}));await page.screenshot({path:path.join(out,'failure-'+mode+'.png')})}catch(err){failure.capture_error=String(err)}
   }
   fs.writeFileSync(path.join(out,'failed-attempt-'+Date.now()+'.json'),JSON.stringify(failure,null,2));throw e;
  }finally{
   if(browser)try{await browser.close()}catch{}
   if(state&&browserId&&!read().closed_at&&sameProcess(browserId))spawnSync('C:/Windows/System32/taskkill.exe',['/PID',String(state.browser_pid),'/F','/T'],{windowsHide:true});
  }
 }
 assert.equal(interactions.length,ids.length);
 const report={models:ids,inventory_sha256:digest(fs.readFileSync(inventoryPath)),orbit:true,zoom:true,pixels_changed:true,complete_model_framing:true,render_errors:[],non_loopback_requests:[],interactions,results,model_snapshots:originalModels,page_snapshot:originalPage};
 fs.writeFileSync(path.join(out,'browser-validation.json'),JSON.stringify(report,null,2));console.log(JSON.stringify({models:ids.length,interactions:interactions.length,modes:results.map(r=>r.mode),status:'passed'}));
})().catch(e=>{console.error(e);process.exitCode=1});
