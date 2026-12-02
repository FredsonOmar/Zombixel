/* Actual VBS launcher, real renderer, and exclusive browser lifecycle. */
const fs=require('fs'),path=require('path'),assert=require('assert'),net=require('net');
const {spawn,spawnSync}=require('child_process');
const root=path.resolve(__dirname,'../..'),out=path.join(root,'output/agricultural-grain-silo'),runtime=path.join(out,'viewer');
const delay=ms=>new Promise(r=>setTimeout(r,ms));
const read=()=>JSON.parse(fs.readFileSync(path.join(runtime,'review-session.json'),'utf8'));
async function until(fn,timeout=60000){const end=Date.now()+timeout;while(Date.now()<end){const v=await fn();if(v)return v;await delay(150)}throw Error('Timed out waiting for silo review state')}
async function portOpen(port){return new Promise(r=>{const s=net.connect({host:'127.0.0.1',port});s.on('connect',()=>{s.destroy();r(true)});s.on('error',()=>r(false))})}
function alive(pid){return spawnSync('powershell.exe',['-NoProfile','-Command',`if(Get-Process -Id ${Number(pid)} -ErrorAction SilentlyContinue){exit 0}else{exit 1}`],{windowsHide:true}).status===0}
function fresh(before){if(!fs.existsSync(path.join(runtime,'review-session.json')))return false;const s=read();return s.opened_at>=before&&!s.closed_at&&s}
// Never unlink Chromium's endpoint: another owner may still use this profile.
function endpointSnapshot(file){
 try{
  const stat=fs.statSync(file,{bigint:true});
  return {identity:[stat.ino,stat.size,stat.mtimeNs,stat.ctimeNs].join(':'),text:fs.readFileSync(file,'utf8')};
 }catch(e){if(e.code==='ENOENT')return null;throw e}
}
function freshEndpoint(file,previous){
 const current=endpointSnapshot(file);
 if(!current||(previous&&current.identity===previous.identity&&current.text===previous.text))return null;
 const lines=current.text.trim().split(/\r?\n/),port=Number(lines[0]);
 if(!/^\d+$/.test(lines[0])||!Number.isInteger(port)||port<1||port>65535||!/^\/devtools\/browser\//.test(lines[1]||''))return null;
 return port;
}
module.exports={endpointSnapshot,freshEndpoint};
async function main(){
 const {chromium}=require('C:/Users/Freds/AppData/Local/hermes/hermes-agent/node_modules/playwright');
 const expected=JSON.parse(fs.readFileSync(path.join(root,'assets/environment_3d/agricultural_grain_silo/silo_agricola.asset.json'),'utf8'));
 const results=[];
 for(const mode of ['close','crash','unchanged-reopen']){
  const staleEndpoint=path.join(runtime,'browser-profile','DevToolsActivePort');
  const previousEndpoint=endpointSnapshot(staleEndpoint);
  const before=Date.now()/1000;console.log('LAUNCH',mode);
  const child=spawn('C:/Windows/System32/cscript.exe',['//nologo',path.join(root,'Abrir modelo Silo agricola.vbs')],{cwd:root,windowsHide:true,env:{...process.env,G19_REVIEW_QA:'1'},stdio:'ignore'});
  let browser,state;
  try{
   state=await until(()=>fresh(before));
   const endpointFile=path.join(state.profile,'DevToolsActivePort');
   assert.equal(path.resolve(endpointFile),path.resolve(staleEndpoint),'Unexpected browser profile');
   const port=await until(async()=>{const p=freshEndpoint(endpointFile,previousEndpoint);return p&&await portOpen(p)&&p});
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
    const pos=await page.evaluate(()=>__modelViewerTest.camera.position.toArray());
    await page.mouse.move(400,400);await page.mouse.down();await page.mouse.move(660,460,{steps:12});await page.mouse.up();await delay(400);
    assert.notDeepEqual(await page.evaluate(()=>__modelViewerTest.camera.position.toArray()),pos);
    const d=await page.evaluate(()=>__modelViewerTest.camera.position.distanceTo(__modelViewerTest.controls.target));
    await page.mouse.wheel(0,-250);await delay(400);
    assert(await page.evaluate(()=>__modelViewerTest.camera.position.distanceTo(__modelViewerTest.controls.target))<d);
   }
   assert.deepEqual(errors,[]);assert.deepEqual(await page.evaluate(()=>__modelViewerTest.errors),[]);
   if(mode==='crash')assert.equal(spawnSync('C:/Windows/System32/taskkill.exe',['/PID',String(state.browser_pid),'/F','/T'],{windowsHide:true}).status,0);
   else await page.close();
   await until(()=>read().closed_at&&read().browser_pid===state.browser_pid);
   await until(async()=>!(await portOpen(state.port)));
   await until(async()=>!(await portOpen(Number(port))));
   await until(()=>child.exitCode!==null);
   assert.equal(child.exitCode,0);
   assert(!alive(state.server_pid),'Owned supervisor still running');
   assert(!alive(state.browser_pid),'Owned browser still running');
   results.push({mode,exit_reason:read().exit_reason,listener_closed:true,supervisor_closed:true,browser_closed:true,launcher_exit:child.exitCode,sha256:state.sha256});
  }finally{
   if(browser)try{await browser.close()}catch{}
   if(state&&!read().closed_at)spawnSync('C:/Windows/System32/taskkill.exe',['/PID',String(state.browser_pid),'/F','/T'],{windowsHide:true});
  }
 }
 const report={model:'agricultural-grain-silo',triangles:expected.triangles,meshes:expected.meshes,orbit:true,zoom:true,render_errors:[],results};
 fs.writeFileSync(path.join(out,'browser-validation.json'),JSON.stringify(report,null,2));console.log(JSON.stringify(report));
}
if(require.main===module)main().catch(e=>{console.error(e);process.exitCode=1});
