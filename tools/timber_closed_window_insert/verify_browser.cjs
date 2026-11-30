/* Real VBS, final hash, fresh CDP endpoint, input and owned lifetime. */
const {chromium}=require('C:/Users/Freds/AppData/Local/hermes/hermes-agent/node_modules/playwright');
const fs=require('fs'),path=require('path'),assert=require('assert'),net=require('net');
const {spawn,spawnSync}=require('child_process');
const root=path.resolve(__dirname,'../..'),out=path.join(root,'output/timber-closed-window-insert/viewer');
const delay=ms=>new Promise(r=>setTimeout(r,ms));
function read(){return JSON.parse(fs.readFileSync(path.join(out,'review-session.json'),'utf8'))}
async function until(fn,timeout=60000){const end=Date.now()+timeout;while(Date.now()<end){const v=await fn();if(v)return v;await delay(200)}throw Error('Timeout waiting for static closed opaque two-leaf window insert review')}
function endpoint(file){try{const stat=fs.statSync(file),text=fs.readFileSync(file,'utf8');return {key:JSON.stringify([stat.ino,stat.mtimeMs,stat.ctimeMs,stat.size,text]),lines:text.trim().split(/\r?\n/)}}catch(e){if(e.code==='ENOENT')return null;throw e}}
function fresh(before,after){return !!after&&(!before||after.key!==before.key)&&/^\d+$/.test(after.lines[0])&&/^\/devtools\/browser\/.+/.test(after.lines[1]||'')}
async function portOpen(port){return new Promise(r=>{const s=net.connect({host:'127.0.0.1',port:Number(port)});s.on('connect',()=>{s.destroy();r(true)});s.on('error',()=>r(false))})}
function processInfo(pid){
 if(!Number.isInteger(pid))return null;
 const command=`$ErrorActionPreference='Stop';$p=Get-CimInstance Win32_Process -Filter 'ProcessId = ${pid}';if($p){@{pid=[int]$p.ProcessId;name=$p.Name;command=$p.CommandLine;started=([DateTimeOffset]$p.CreationDate).ToUnixTimeMilliseconds()/1000}|ConvertTo-Json -Compress}`;
 const result=spawnSync('powershell.exe',['-NoProfile','-Command',command],{windowsHide:true,encoding:'utf8',timeout:15000});
 if(result.error)throw result.error;
 assert.equal(result.status,0,'Process identity query failed: '+result.stderr);
 return result.stdout.trim()?JSON.parse(result.stdout):null;
}
function alive(pid,session,role){
 const info=processInfo(pid);if(!info)return false;
 const normalized=s=>String(s||'').toLowerCase().replaceAll('\\','/');
 if(info.started<session.opened_at-60||info.started>(session.closed_at||Date.now()/1000))return false;
 const expected=session.owned_processes?.[role];
 if(expected&&(info.started!==expected.started||info.command!==expected.command||info.name!==expected.name))return false;
 if(role==='browser_pid')return normalized(info.name)==='msedge.exe'&&normalized(info.command).includes(normalized(session.profile));
 return role==='server_pid'&&/^python(?:w)?\.exe$/i.test(info.name)&&normalized(info.command).includes(normalized(path.join(root,'tools/timber_closed_window_insert/review.py')));
}
function endpointTests(){const a={key:'stale',lines:['1234','/devtools/browser/old']};assert(!fresh(a,a));assert(!fresh(a,null));assert(!fresh(a,{key:'new',lines:['1234']}));assert(fresh(a,{key:'new',lines:['1235','/devtools/browser/new']}));assert(fresh(null,a))}
async function assertFraming(page,expected,label){
 const framing=await page.evaluate(()=>{const {scene,camera}=__modelViewerTest;scene.updateMatrixWorld(true);camera.updateMatrixWorld(true);let tested=0,outside=0;scene.traverse(n=>{if(!n.isMesh||n.geometry.type==='PlaneGeometry')return;n.geometry.computeBoundingBox();const b=n.geometry.boundingBox;for(const x of [b.min.x,b.max.x])for(const y of [b.min.y,b.max.y])for(const z of [b.min.z,b.max.z]){const p=camera.position.clone().set(x,y,z).applyMatrix4(n.matrixWorld).project(camera);tested++;if(Math.abs(p.x)>.99||Math.abs(p.y)>.99||p.z< -1||p.z>1)outside++}});return {tested,outside}});
 assert(framing.tested>=expected.render_meshes*8);assert.equal(framing.outside,0,'clipped '+label);
}
(async()=>{
 endpointTests();fs.mkdirSync(out,{recursive:true});
 const expected=JSON.parse(fs.readFileSync(path.join(root,'assets/environment_3d/timber_closed_window_insert/janela_madeira_fechada.asset.json'),'utf8'));
 const raw=fs.readFileSync(path.join(root,'assets/environment_3d/timber_closed_window_insert/janela_madeira_fechada.glb'));
 assert.equal(require('crypto').createHash('sha256').update(raw).digest('hex'),expected.sha256);
 const doc=JSON.parse(raw.subarray(20,20+raw.readUInt32LE(12)).toString('utf8').trim());
 assert.equal(doc.meshes.length,expected.meshes);
 expected.render_meshes=0;
 function countNode(index){const node=doc.nodes[index];if(node.mesh!==undefined)expected.render_meshes+=doc.meshes[node.mesh].primitives.length;for(const child of node.children||[])countNode(child)}
 for(const index of doc.scenes[doc.scene||0].nodes)countNode(index);
 assert(expected.render_meshes>=expected.meshes);
 const results=[];
 for(const mode of ['close','crash','unchanged-reopen']){
  const stateFile=path.join(out,'review-session.json');
  if(fs.existsSync(stateFile)){const old=read();assert(!alive(old.server_pid,old,'server_pid')&&!alive(old.browser_pid,old,'browser_pid'),'Owned review already running; do not interfere')}
  const epFile=path.join(out,'browser-profile','DevToolsActivePort'),beforeEndpoint=endpoint(epFile),before=Date.now()/1000;
  const child=spawn('C:/Windows/System32/cscript.exe',['//nologo',path.join(root,'Abrir modelo Janela de madeira fechada.vbs')],{cwd:root,windowsHide:true,env:{...process.env,G19_REVIEW_QA:'1'},stdio:'ignore'});
  let browser,state,page;const errors=[];
  try{
   state=await until(()=>{if(!fs.existsSync(stateFile))return false;const s=read();return s.opened_at>=before&&!s.closed_at&&s});
   assert.equal(state.sha256,expected.sha256);
   state.owned_processes={server_pid:processInfo(state.server_pid),browser_pid:processInfo(state.browser_pid)};
   assert(state.owned_processes.server_pid&&state.owned_processes.browser_pid,'Missing owned process identities');
   assert(alive(state.server_pid,state,'server_pid')&&alive(state.browser_pid,state,'browser_pid'),'Session process identity mismatch');
   const ep=await until(async()=>{const e=endpoint(epFile);return fresh(beforeEndpoint,e)&&await portOpen(e.lines[0])&&e});
   browser=await chromium.connectOverCDP('http://127.0.0.1:'+ep.lines[0]);
   page=await until(()=>browser.contexts().flatMap(c=>c.pages()).find(p=>p.url().includes('127.0.0.1:'+state.port)));
   page.on('pageerror',e=>errors.push(String(e)));page.on('console',m=>{if(m.type()==='error')errors.push(m.text())});
   await page.waitForFunction(()=>window.__modelViewerState?.loaded,null,{timeout:60000});
   assert.equal(await page.evaluate(()=>__modelViewerState.meshes),expected.render_meshes);
   assert.equal(await page.evaluate(()=>__modelViewerState.slug),'timber-closed-window-insert');
   if(mode==='close'){
    await page.setViewportSize({width:1200,height:820});
    for(const [name,view] of [['hero','three-quarter'],['front','front'],['reverse','reverse'],['top','top']]){
     await page.locator('[data-view=\"'+(view==='three-quarter'?'reset':view)+'\"]').click();await delay(400);
     await assertFraming(page,expected,view);
     await page.screenshot({path:path.join(out,'browser-'+name+'.png')});
    }
    await page.evaluate(()=>__modelViewerTest.setView('front'));
    const p=await page.evaluate(()=>__modelViewerTest.camera.position.toArray());await page.mouse.move(400,400);await page.mouse.down();await page.mouse.move(650,460,{steps:12});await page.mouse.up();await delay(500);assert.notDeepEqual(await page.evaluate(()=>__modelViewerTest.camera.position.toArray()),p);
    const d=await page.evaluate(()=>__modelViewerTest.camera.position.distanceTo(__modelViewerTest.controls.target));await page.mouse.wheel(0,-250);await delay(500);assert(await page.evaluate(()=>__modelViewerTest.camera.position.distanceTo(__modelViewerTest.controls.target))<d);
    for(const view of ['reset','front','reverse','top']){
     await page.locator('[data-view="'+view+'"]').click();await delay(600);
     await assertFraming(page,expected,'after-input '+view);
    }
   }
   assert.deepEqual(errors,[]);assert.deepEqual(await page.evaluate(()=>__modelViewerTest.errors),[]);
   if(mode==='crash'){assert(alive(state.browser_pid,state,'browser_pid'),'Browser identity changed before crash test');assert.equal(spawnSync('C:/Windows/System32/taskkill.exe',['/PID',String(state.browser_pid),'/F','/T'],{windowsHide:true}).status,0)}else await page.close();
   await until(()=>read().closed_at&&read().browser_pid===state.browser_pid);await until(async()=>!await portOpen(state.port));await until(async()=>!await portOpen(ep.lines[0]));await until(()=>child.exitCode!==null);assert.equal(child.exitCode,0);await until(()=>!alive(state.server_pid,state,'server_pid')&&!alive(state.browser_pid,state,'browser_pid'));
   results.push({mode,sha256:state.sha256,launcher_exit:child.exitCode,fresh_endpoint:true,listener_closed:true,supervisor_closed:true,browser_closed:true});
  }catch(e){
   const record={mode,error:String(e),state,errors};if(page)try{record.url=page.url();record.runtime=await page.evaluate(()=>({state:window.__modelViewerState,errors:window.__modelViewerTest?.errors,status:document.body.innerText}));await page.screenshot({path:path.join(out,'failure-'+mode+'.png')})}catch{}
   fs.writeFileSync(path.join(out,'failure-'+mode+'.json'),JSON.stringify(record,null,2));throw e;
  }finally{if(browser)try{await browser.close()}catch{};if(state&&!read().closed_at&&alive(state.browser_pid,state,'browser_pid'))spawnSync('C:/Windows/System32/taskkill.exe',['/PID',String(state.browser_pid),'/F','/T'],{windowsHide:true})}
 }
 const report={model:'timber-closed-window-insert',meshes:expected.meshes,render_meshes:expected.render_meshes,mesh_count_note:'GLTFLoader expected render mesh count derived from reachable glTF mesh primitives',sha256:expected.sha256,endpoint_controls:true,orbit:true,zoom:true,framing_after_input:true,render_errors:[],results};fs.writeFileSync(path.join(out,'browser-validation.json'),JSON.stringify(report,null,2));console.log(JSON.stringify(report));
})().catch(e=>{console.error(e);process.exitCode=1});
