/* Aceitação do launcher real: sete estados, interação e ciclo da janela. */
const {chromium}=require('C:/Users/Freds/AppData/Local/hermes/hermes-agent/node_modules/playwright');
const fs=require('fs'),path=require('path'),assert=require('assert'),net=require('net');
const {spawn,spawnSync}=require('child_process');
const root=path.resolve(__dirname,'../..'),out=path.join(root,'output/hospital-wayfinding-lighting/viewer');
const delay=ms=>new Promise(r=>setTimeout(r,ms));
const read=()=>JSON.parse(fs.readFileSync(path.join(out,'review-session.json'),'utf8'));
async function until(fn,timeout=60000){const end=Date.now()+timeout;while(Date.now()<end){const v=await fn();if(v)return v;await delay(150)}throw Error('Tempo esgotado aguardando viewer de portas')}
async function portOpen(port){return new Promise(r=>{const s=net.connect({host:'127.0.0.1',port});s.on('connect',()=>{s.destroy();r(true)});s.on('error',()=>r(false))})}
function identity(pid){const r=spawnSync('powershell.exe',['-NoProfile','-Command',`$p=Get-CimInstance Win32_Process -Filter 'ProcessId = ${Number(pid)}'; if($p){$p | Select-Object ProcessId,CreationDate,ExecutablePath,CommandLine | ConvertTo-Json -Compress}`],{windowsHide:true,encoding:'utf8'});if(r.status!==0)throw Error(r.stderr);return r.stdout.trim()?JSON.parse(r.stdout):null}
function sameProcess(original){const now=identity(original.ProcessId);return !!now&&now.CreationDate===original.CreationDate&&now.ExecutablePath===original.ExecutablePath&&now.CommandLine===original.CommandLine}
function snapshotEndpoint(file){try{const st=fs.statSync(file);return JSON.stringify([st.ino,st.birthtimeMs,st.mtimeMs,st.size,fs.readFileSync(file,'utf8')])}catch{return null}}
(async()=>{
 const probe=spawnSync('python',['-c',"import json; from tools.hospital_wayfinding_lighting.review import prepare; print(json.dumps(prepare()[1]))"],{cwd:root,encoding:'utf8',windowsHide:true});
 if(probe.status!==0)throw Error('Kit indisponível ou inválido: '+probe.stderr);
 const expected=JSON.parse(probe.stdout),ids=Object.keys(expected);const scope=JSON.parse(fs.readFileSync(path.join(__dirname,'manifest.json'),'utf8'));assert.deepEqual(ids,scope.items.flatMap(i=>i.states.map(s=>i.id+'__'+s)));
 const results=[];
 for(const mode of ['close','crash','unchanged-reopen']){
  const before=Date.now()/1000;const endpointPath=path.join(out,'browser-profile','DevToolsActivePort');const endpointBefore=snapshotEndpoint(endpointPath);
  const child=spawn('C:/Windows/System32/cscript.exe',['//nologo',path.join(root,'Abrir modelos Placas e luminarias hospitalares.vbs')],{cwd:root,windowsHide:true,env:{...process.env,HOSPITAL_WAYFINDING_REVIEW_QA:'1'},stdio:'ignore'});
  let browser,state,serverIdentity,browserIdentity,page;
  try{
   state=await until(()=>{if(!fs.existsSync(path.join(out,'review-session.json')))return false;const s=read();return s.opened_at>=before&&!s.closed_at&&s});
   serverIdentity=identity(state.server_pid);browserIdentity=identity(state.browser_pid);
   assert(serverIdentity&&browserIdentity&&serverIdentity.CommandLine.includes('hospital_wayfinding_lighting')&&browserIdentity.CommandLine.includes(state.profile),'Identidade dos processos não confere');
   assert.deepEqual(state.sha256,expected);
   const endpoint=path.join(state.profile,'DevToolsActivePort');
   const port=await until(async()=>{const snap=snapshotEndpoint(endpoint);if(!snap||snap===endpointBefore)return false;const lines=fs.readFileSync(endpoint,'utf8').trim().split(/\r?\n/);const p=Number(lines[0]);return Number.isInteger(p)&&p>0&&lines[1]?.startsWith('/devtools/browser/')&&await portOpen(p)&&p});
   browser=await chromium.connectOverCDP('http://127.0.0.1:'+port);
   page=await until(()=>browser.contexts().flatMap(c=>c.pages()).find(p=>p.url().includes('127.0.0.1:'+state.port)));
   const errors=[];page.on('pageerror',e=>errors.push(String(e)));page.on('console',m=>{if(m.type()==='error')errors.push(m.text())});
   await page.waitForFunction(()=>window.__modelViewerState?.loaded&&window.__modelViewerTest,null,{timeout:60000});
   await page.setViewportSize({width:1200,height:820});
   assert.deepEqual(await page.locator('[data-model]').evaluateAll(es=>es.map(e=>e.dataset.model)),ids);
   for(const id of ids){
    await page.locator(`[data-model="${id}"]`).click();
    await page.waitForFunction(id=>window.__modelViewerState?.loaded&&window.__modelViewerState.slug===id,id);
    assert((await page.evaluate(()=>__modelViewerState.meshes))>0);
    if(mode==='close'){
     await delay(350);
     const frame=await page.evaluate(()=>{
      const {scene,camera,controls}=__modelViewerTest;camera.updateMatrixWorld();
      let maxX=0,maxY=0,points=0;
      for(const child of scene.children){
       // GLTFLoader wraps authored root nodes in a scene group.
       if(!child.children.length||!child.getObjectByProperty('isMesh',true))continue;
       child.updateMatrixWorld(true);
       child.traverse(mesh=>{if(!mesh.isMesh)return;mesh.geometry.computeBoundingBox();const b=mesh.geometry.boundingBox;
        for(const x of [b.min.x,b.max.x])for(const y of [b.min.y,b.max.y])for(const z of [b.min.z,b.max.z]){
         const p=controls.target.clone().set(x,y,z).applyMatrix4(mesh.matrixWorld).project(camera);maxX=Math.max(maxX,Math.abs(p.x));maxY=Math.max(maxY,Math.abs(p.y));points++;
        }
       });
      }
      return {maxX,maxY,points};
     });
     assert(frame.points>0&&frame.maxX<.96&&frame.maxY<.96,id+' complete model framing '+JSON.stringify(frame));
     await delay(350);await page.screenshot({path:path.join(out,'browser-'+id+'.png')});
     const beforeOrbit=await page.evaluate(()=>__modelViewerTest.camera.position.toArray());
     await page.mouse.move(400,400);await page.mouse.down();await page.mouse.move(660,460,{steps:12});await page.mouse.up();await delay(350);
     assert.notDeepEqual(await page.evaluate(()=>__modelViewerTest.camera.position.toArray()),beforeOrbit,id+' orbit');
     const distance=await page.evaluate(()=>__modelViewerTest.camera.position.distanceTo(__modelViewerTest.controls.target));
     await page.mouse.wheel(0,-250);await delay(350);
     assert(await page.evaluate(()=>__modelViewerTest.camera.position.distanceTo(__modelViewerTest.controls.target))<distance,id+' zoom');
    }
   }
   assert.deepEqual(errors,[]);assert.deepEqual(await page.evaluate(()=>__modelViewerTest.errors),[]);
   if(mode==='crash'){
    assert(sameProcess(browserIdentity));
    const killed=spawnSync('C:/Windows/System32/taskkill.exe',['/PID',String(state.browser_pid),'/F','/T'],{encoding:'utf8',windowsHide:true});assert.equal(killed.status,0,killed.stderr);
   }else await page.close();
   await until(()=>read().closed_at&&read().browser_pid===state.browser_pid);
   await until(async()=>!(await portOpen(state.port))&&!(await portOpen(Number(port))));
   await until(()=>child.exitCode!==null);assert.equal(child.exitCode,0);
   await until(()=>!sameProcess(serverIdentity)&&!sameProcess(browserIdentity));
   results.push({mode,exit_reason:read().exit_reason,listener_closed:true,supervisor_closed:true,browser_closed:true,sha256:state.sha256});
  }catch(error){
   const diagnostic={mode,error:String(error),state};
   if(page){diagnostic.url=page.url();try{diagnostic.visibleStatus=await page.locator('#status').textContent();diagnostic.runtime=await page.evaluate(()=>({state:window.__modelViewerState,errors:window.__modelViewerTest?.errors}));await page.screenshot({path:path.join(out,'failure-'+mode+'.png')})}catch(e){diagnostic.captureError=String(e)}}
   fs.writeFileSync(path.join(out,'failure-'+mode+'.json'),JSON.stringify(diagnostic,null,2));throw error;
  }finally{
   if(browser)try{await browser.close()}catch{}
   if(state&&browserIdentity&&!read().closed_at&&sameProcess(browserIdentity))spawnSync('C:/Windows/System32/taskkill.exe',['/PID',String(state.browser_pid),'/F','/T'],{windowsHide:true});
  }
 }
 const report={models:ids,orbit:true,zoom:true,complete_model_framing:true,render_errors:[],results};
 fs.writeFileSync(path.join(out,'browser-validation.json'),JSON.stringify(report,null,2));console.log(JSON.stringify(report));
})().catch(e=>{console.error(e);process.exitCode=1});