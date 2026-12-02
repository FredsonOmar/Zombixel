/* Exercise the pavilion VBS launcher, original GLB and owned-window lifecycle. */
const {chromium}=require('C:/Users/Freds/AppData/Local/hermes/hermes-agent/node_modules/playwright');
const fs=require('fs'),path=require('path'),assert=require('assert'),net=require('net'),crypto=require('crypto');
const {spawn,spawnSync}=require('child_process');
const root=path.resolve(__dirname,'../..'),out=path.join(root,'output/covered-market-pavilion/viewer');
const stateFile=path.join(out,'review-session.json');
const delay=ms=>new Promise(resolve=>setTimeout(resolve,ms));
const read=()=>JSON.parse(fs.readFileSync(stateFile,'utf8'));
async function until(fn,timeout=60000){const end=Date.now()+timeout;while(Date.now()<end){const value=await fn();if(value)return value;await delay(180)}throw Error('Timed out waiting for pavilion review state')}
function snapshot(file){try{const s=fs.statSync(file);return JSON.stringify([s.ino,s.birthtimeMs,s.mtimeMs,s.size,fs.readFileSync(file,'utf8')])}catch(e){if(e.code==='ENOENT')return null;throw e}}
function endpoint(file,before){const current=snapshot(file);if(!current||current===before)return null;const lines=JSON.parse(current)[4].trim().split(/\r?\n/),port=Number(lines[0]);return Number.isInteger(port)&&port>0&&port<65536&&/^\/devtools\/browser\/[^/]+$/.test(lines[1]||'')?port:null}
async function portOpen(port){return new Promise(resolve=>{const s=net.connect({host:'127.0.0.1',port});s.on('connect',()=>{s.destroy();resolve(true)});s.on('error',()=>resolve(false))})}
function alive(pid){return spawnSync('powershell.exe',['-NoProfile','-Command',`if(Get-Process -Id ${Number(pid)} -ErrorAction SilentlyContinue){exit 0}else{exit 1}`],{windowsHide:true}).status===0}
function fresh(before){if(!fs.existsSync(stateFile))return false;const state=read();return state.opened_at>=before&&!state.closed_at&&state}
function hash(file){return crypto.createHash('sha256').update(fs.readFileSync(file)).digest('hex')}
function endpointTests(){
 const scratch=process.env.TMPDIR||'C:/Users/Freds/AppData/Local/hermes/cache/scratch';
 const dir=fs.mkdtempSync(path.join(scratch,'pavilion-cdp-tests-')),file=path.join(dir,'endpoint');
 try{
  assert.equal(endpoint(file,null),null);
  fs.writeFileSync(file,'12345\n');assert.equal(endpoint(file,null),null);
  fs.writeFileSync(file,'12345\n/devtools/browser/old\n');const old=snapshot(file);assert.equal(endpoint(file,old),null);
  fs.writeFileSync(file,'12346\n/devtools/browser/new\n');assert.equal(endpoint(file,old),12346);
  console.log('CDP endpoint freshness controls passed: missing, incomplete, unchanged, fresh');
 }finally{fs.rmSync(dir,{recursive:true,force:true})}
}
async function main(){
 endpointTests();
 const model=path.join(root,'assets/environment_3d/covered_market_pavilion/pavilhao_feira.glb');
 const expected=JSON.parse(fs.readFileSync(model.replace('.glb','.asset.json'),'utf8'));
 assert.equal(hash(model),expected.sha256);
 fs.mkdirSync(out,{recursive:true});
 const results=[];
 for(const mode of ['close','crash','unchanged-reopen']){
  const endpointFile=path.join(out,'browser-profile','DevToolsActivePort'),prior=snapshot(endpointFile);
  const before=Date.now()/1000;
  console.log('LAUNCH',mode,before);
  const child=spawn('C:/Windows/System32/cscript.exe',['//nologo',path.join(root,'Abrir modelo Pavilhao de feira.vbs')],{cwd:root,windowsHide:true,env:{...process.env,G19_REVIEW_QA:'1'},stdio:'ignore'});
  let browser,state,page;
  const errors=[];
  try{
   state=await until(()=>fresh(before));console.log('SESSION',JSON.stringify(state));
   const port=await until(async()=>{const p=endpoint(endpointFile,prior);return p&&await portOpen(p)&&p});
   browser=await chromium.connectOverCDP('http://127.0.0.1:'+port);
   page=await until(()=>browser.contexts().flatMap(c=>c.pages()).find(p=>p.url().includes('127.0.0.1:'+state.port+'/')));
   page.on('pageerror',e=>errors.push(String(e)));page.on('console',message=>{if(message.type()==='error')errors.push(message.text())});
   await page.waitForFunction(()=>window.__modelViewerState?.loaded,null,{timeout:60000});
   assert.equal(await page.evaluate(()=>__modelViewerState.meshes),expected.meshes);
   assert.equal(state.sha256,expected.sha256);
   if(mode==='close'){
    await page.setViewportSize({width:1200,height:820});
    let previous;
    for(const [name,view] of [['front','front'],['reverse','reverse'],['top','top'],['hero','reset']]){
     await page.locator(`[data-view="${view}"]`).click();await delay(400);
     const position=await page.evaluate(()=>__modelViewerTest.camera.position.toArray());
     if(previous)assert.notDeepEqual(position,previous,'View button did not change camera: '+view);
     previous=position;
     const framing=await page.evaluate(()=>{
      const {scene,camera}=__modelViewerTest;let tested=0,outside=0;
      scene.updateMatrixWorld(true);camera.updateMatrixWorld(true);
      scene.traverse(n=>{if(!n.isMesh||n.geometry.type==='PlaneGeometry')return;n.geometry.computeBoundingBox();const b=n.geometry.boundingBox;
       for(const x of [b.min.x,b.max.x])for(const y of [b.min.y,b.max.y])for(const z of [b.min.z,b.max.z]){
        const p=camera.position.clone().set(x,y,z).applyMatrix4(n.matrixWorld).project(camera);tested++;
        if(Math.abs(p.x)>.99||Math.abs(p.y)>.99||p.z< -1||p.z>1)outside++;
       }
      });return {tested,outside};
     });
     assert(framing.tested>=expected.meshes*8);assert.equal(framing.outside,0,'Clipped model in '+view);
     await page.screenshot({path:path.join(out,'browser-'+name+'.png')});
    }
    await page.locator('[data-view="front"]').click();await delay(400);
     const front=await page.evaluate(()=>__modelViewerTest.camera.position.toArray());
     await page.locator('[data-view="reverse"]').click();await delay(400);
     assert.notDeepEqual(await page.evaluate(()=>__modelViewerTest.camera.position.toArray()),front,'View buttons did not change camera');
     await page.locator('[data-view="front"]').click();await delay(400);
     const original=await page.evaluate(()=>__modelViewerTest.camera.position.toArray());
    await page.mouse.move(400,400);await page.mouse.down();await page.mouse.move(660,460,{steps:12});await page.mouse.up();await delay(500);
    assert.notDeepEqual(await page.evaluate(()=>__modelViewerTest.camera.position.toArray()),original);
    const distance=await page.evaluate(()=>__modelViewerTest.camera.position.distanceTo(__modelViewerTest.controls.target));
    await page.mouse.wheel(0,-250);await delay(500);
    assert(await page.evaluate(()=>__modelViewerTest.camera.position.distanceTo(__modelViewerTest.controls.target))<distance);
   }
   assert.deepEqual(errors,[]);assert.deepEqual(await page.evaluate(()=>__modelViewerTest.errors),[]);
   if(mode==='crash')assert.equal(spawnSync('C:/Windows/System32/taskkill.exe',['/PID',String(state.browser_pid),'/F','/T'],{windowsHide:true}).status,0);
   else await page.close();
   await until(()=>read().closed_at&&read().browser_pid===state.browser_pid);
   await until(async()=>!(await portOpen(state.port)));
   await until(async()=>!(await portOpen(port)));
   await until(()=>child.exitCode!==null);
   assert.equal(child.exitCode,0);
   assert(!alive(state.server_pid),'Owned supervisor still running');assert(!alive(state.browser_pid),'Owned browser still running');
   results.push({mode,exit_reason:read().exit_reason,listener_closed:true,supervisor_closed:true,browser_closed:true,launcher_exit:child.exitCode,sha256:state.sha256});
  }catch(error){
   const evidence={mode,error:String(error),state,errors};
   if(page&&!page.isClosed()){
    evidence.page=await page.evaluate(()=>({url:location.href,status:document.querySelector('#status')?.textContent,state:window.__modelViewerState,errors:window.__modelViewerTest?.errors})).catch(String);
    await page.screenshot({path:path.join(out,'failed-'+mode+'-'+Date.now()+'.png')}).catch(()=>{});
   }
   fs.writeFileSync(path.join(out,'failed-'+mode+'-'+Date.now()+'.json'),JSON.stringify(evidence,null,2));throw error;
  }finally{
   if(browser)try{await browser.close()}catch{}
   if(state&&!read().closed_at)spawnSync('C:/Windows/System32/taskkill.exe',['/PID',String(state.browser_pid),'/F','/T'],{windowsHide:true});
  }
 }
 assert.equal(hash(model),expected.sha256);
 const report={model:'covered-market-pavilion',sha256:expected.sha256,triangles:expected.triangles,meshes:expected.meshes,orbit:true,zoom:true,render_errors:[],results};
 fs.writeFileSync(path.join(out,'browser-validation.json'),JSON.stringify(report,null,2));console.log(JSON.stringify(report));
}
if(require.main===module){if(process.argv.includes('--endpoint-tests'))endpointTests();else main().catch(error=>{console.error(error);process.exitCode=1})}
module.exports={snapshot,endpoint};
