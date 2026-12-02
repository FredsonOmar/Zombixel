/* Actual launcher / four-model render / orbit / zoom / close / crash audit. */
const {chromium}=require('C:/Users/Freds/AppData/Local/hermes/hermes-agent/node_modules/playwright');
const fs=require('fs'),path=require('path'),assert=require('assert'),net=require('net');
const {spawn,spawnSync}=require('child_process');
const root=path.resolve(__dirname,'../..'),out=path.join(root,'output/urban-street-kit');
const session=path.join(out,'review-session.json');
const pause=ms=>new Promise(r=>setTimeout(r,ms));
const read=()=>JSON.parse(fs.readFileSync(session,'utf8'));
async function until(fn,timeout=60000){const end=Date.now()+timeout;while(Date.now()<end){const value=await fn();if(value)return value;await pause(150)}throw Error('Street review audit timed out')}
async function portOpen(port){return new Promise(resolve=>{const s=net.connect({host:'127.0.0.1',port});s.on('connect',()=>{s.destroy();resolve(true)});s.on('error',()=>resolve(false))})}
function alive(pid){return spawnSync('powershell.exe',['-NoProfile','-Command',`if(Get-Process -Id ${Number(pid)} -ErrorAction SilentlyContinue){exit 0}else{exit 1}`],{windowsHide:true}).status===0}
(async()=>{
 const modules=['straight','corner','crossroads','alley'];
 const hashes=Object.fromEntries(modules.map(name=>[name,JSON.parse(fs.readFileSync(path.join(root,'assets/environment_3d/urban_street_kit',name,'metadata.json'),'utf8')).sha256]));
 const results=[];
 for(const mode of ['close','crash','unchanged-reopen']){
  const start=Date.now()/1000;
  const child=spawn('C:/Windows/System32/cscript.exe',['//nologo',path.join(root,'Abrir modelos Ruas e calcadas.vbs')],{cwd:root,windowsHide:true,env:{...process.env,URBAN_REVIEW_QA:'1'},stdio:'ignore'});
  let browser,state;
  try{
   state=await until(()=>{if(!fs.existsSync(session))return false;const s=read();return s.opened_at>=start&&!s.closed_at&&s});
   assert.deepEqual(state.sha256,hashes);
   const active=path.join(state.profile,'DevToolsActivePort');
   const port=await until(async()=>{if(!fs.existsSync(active))return false;const p=Number(fs.readFileSync(active,'utf8').trim().split(/\r?\n/)[0]);return await portOpen(p)&&p});
   browser=await chromium.connectOverCDP('http://127.0.0.1:'+port);
   const page=await until(()=>browser.contexts().flatMap(c=>c.pages()).find(p=>p.url().includes('127.0.0.1:'+state.port)));
   const errors=[];page.on('pageerror',e=>errors.push(String(e)));page.on('console',m=>{if(m.type()==='error')errors.push(m.text())});
   await page.waitForFunction(()=>window.__modelViewerState?.loaded,null,{timeout:60000});
   if(mode==='close'){
    await page.setViewportSize({width:1100,height:800});
    for(const name of modules){
     await page.click(`button[data-model="${name}"]`);
     await page.waitForFunction(n=>window.__modelViewerState?.slug===n&&window.__modelViewerState.loaded,name);
     assert.equal(await page.evaluate(()=>__modelViewerState.meshes),3);
     await pause(300);
     await page.screenshot({path:path.join(out,'browser-'+name+'.png')});
     const before=await page.evaluate(()=>__modelViewerTest.camera.position.toArray());
     await page.mouse.move(430,390);await page.mouse.down();await page.mouse.move(650,450,{steps:12});await page.mouse.up();await pause(350);
     assert.notDeepEqual(await page.evaluate(()=>__modelViewerTest.camera.position.toArray()),before);
     const distance=await page.evaluate(()=>__modelViewerTest.camera.position.distanceTo(__modelViewerTest.controls.target));
     await page.mouse.wheel(0,-180);await pause(350);
     assert(await page.evaluate(()=>__modelViewerTest.camera.position.distanceTo(__modelViewerTest.controls.target))<distance);
    }
    assert.deepEqual(errors,[]);assert.deepEqual(await page.evaluate(()=>__modelViewerTest.errors),[]);
   }
   if(mode==='crash')assert.equal(spawnSync('C:/Windows/System32/taskkill.exe',['/PID',String(state.browser_pid),'/F','/T'],{windowsHide:true}).status,0);
   else await page.close();
   await until(()=>read().browser_pid===state.browser_pid&&read().closed_at);
   await until(async()=>!(await portOpen(state.port)));
   await until(async()=>!(await portOpen(port)));
   await until(()=>child.exitCode!==null);
   assert.equal(child.exitCode,0);assert(!alive(state.server_pid));assert(!alive(state.browser_pid));
   results.push({mode,exit_reason:read().exit_reason,listener_closed:true,browser_closed:true,supervisor_closed:true,hashes});
  }finally{
   if(browser)try{await browser.close()}catch{}
   if(state&&fs.existsSync(session)&&!read().closed_at)spawnSync('C:/Windows/System32/taskkill.exe',['/PID',String(state.browser_pid),'/F','/T'],{windowsHide:true});
  }
 }
 const report={status:'passed',modules,orbit_each:true,zoom_each:true,errors:[],results};
 fs.writeFileSync(path.join(out,'browser-validation.json'),JSON.stringify(report,null,2));console.log(JSON.stringify(report,null,2));
})().catch(error=>{console.error(error);process.exitCode=1});
