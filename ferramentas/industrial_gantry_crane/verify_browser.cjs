/* Real VBS launcher and owned-browser lifecycle acceptance; no profile deletion. */
const {chromium}=require('C:/Users/Freds/AppData/Local/hermes/hermes-agent/node_modules/playwright');
const fs=require('fs'),path=require('path'),assert=require('assert'),net=require('net');
const {spawn,spawnSync}=require('child_process');
const root=path.resolve(__dirname,'../..'),out=path.join(root,'output/industrial-gantry-crane');
const wait=ms=>new Promise(r=>setTimeout(r,ms));
async function until(fn,ms=60000){let end=Date.now()+ms;while(Date.now()<end){let v=await fn();if(v)return v;await wait(150)}throw Error('Gantry acceptance timeout')}
function snapshot(file){try{const s=fs.statSync(file);return {text:fs.readFileSync(file,'utf8'),mtime:s.mtimeMs,ctime:s.ctimeMs,ino:s.ino}}catch(e){if(e.code==='ENOENT')return null;throw e}}
function freshEndpoint(before,after){if(!after||JSON.stringify(before)===JSON.stringify(after))return false;const lines=after.text.trim().split(/\r?\n/);const port=Number(lines[0]);return Number.isInteger(port)&&port>0&&port<65536&&/^\/devtools\/browser\/.+/.test(lines[1]||'')&&port}
async function portOpen(port){return new Promise(r=>{const s=net.connect({host:'127.0.0.1',port});s.on('connect',()=>{s.destroy();r(true)});s.on('error',()=>r(false))})}
function alive(pid){return spawnSync('powershell.exe',['-NoProfile','-Command',`if(Get-Process -Id ${Number(pid)} -ErrorAction SilentlyContinue){exit 0}else{exit 1}`],{windowsHide:true}).status===0}
function read(){return JSON.parse(fs.readFileSync(path.join(out,'review-session.json'),'utf8'))}
// Freshness observer controls include stale-but-well-formed (even if live) data.
const prior={text:'1234\n/devtools/browser/old',mtime:1,ctime:1,ino:1};
assert.equal(freshEndpoint(prior,prior),false);assert.equal(freshEndpoint(null,null),false);assert.equal(freshEndpoint(prior,{text:'1234',mtime:2}),false);assert.equal(freshEndpoint(prior,{text:'4321\n/devtools/browser/new',mtime:2}),4321);
(async()=>{
 const meta=JSON.parse(fs.readFileSync(path.join(root,'assets/environment_3d/industrial_gantry_crane/guindaste_portico.asset.json'),'utf8'));const results=[];
 for(const mode of ['close','crash','unchanged-reopen']){
  const endpointFile=path.join(out,'browser-profile/DevToolsActivePort'),prior=snapshot(endpointFile),started=Date.now()/1000;
  const child=spawn('C:/Windows/System32/cscript.exe',['//nologo',path.join(root,'Abrir modelo Guindaste portico.vbs')],{cwd:root,windowsHide:true,env:{...process.env,G19_REVIEW_QA:'1'},stdio:'ignore'});
  let state,browser,page;const errors=[];
  try{
   state=await until(()=>{try{const s=read();return s.opened_at>=started&&!s.closed_at&&s}catch(e){if(e.code==='ENOENT'||e instanceof SyntaxError)return false;throw e}});
   const port=await until(async()=>{const p=freshEndpoint(prior,snapshot(endpointFile));return p&&await portOpen(p)&&p});
   browser=await chromium.connectOverCDP('http://127.0.0.1:'+port);
   page=await until(()=>browser.contexts().flatMap(c=>c.pages()).find(p=>p.url().includes('127.0.0.1:'+state.port)));
   page.on('pageerror',e=>errors.push(String(e)));page.on('console',m=>{if(m.type()==='error')errors.push(m.text())});
   await page.waitForFunction(()=>window.__modelViewerState?.loaded,null,{timeout:60000});
   assert.equal(state.sha256,meta.sha256);assert.equal(await page.evaluate(()=>__modelViewerState.meshes),meta.meshes);
   if(mode==='close'){
    await page.setViewportSize({width:1200,height:820});
    for(const view of ['three-quarter','front','reverse','top']){await page.evaluate(v=>__modelViewerTest.setView(v),view);await wait(350);await page.screenshot({path:path.join(out,'browser-'+view+'.png')})}
    await page.evaluate(()=>__modelViewerTest.setView('front'));
    const pos=await page.evaluate(()=>__modelViewerTest.camera.position.toArray());await page.mouse.move(400,400);await page.mouse.down();await page.mouse.move(650,460,{steps:12});await page.mouse.up();await wait(350);assert.notDeepEqual(await page.evaluate(()=>__modelViewerTest.camera.position.toArray()),pos);
    const d=await page.evaluate(()=>__modelViewerTest.camera.position.distanceTo(__modelViewerTest.controls.target));await page.mouse.wheel(0,-250);await wait(350);assert(await page.evaluate(()=>__modelViewerTest.camera.position.distanceTo(__modelViewerTest.controls.target))<d);
   }
   assert.deepEqual(errors,[]);assert.deepEqual(await page.evaluate(()=>__modelViewerTest.errors),[]);
   if(mode==='crash')assert.equal(spawnSync('C:/Windows/System32/taskkill.exe',['/PID',String(state.browser_pid),'/F','/T'],{windowsHide:true}).status,0);else await page.close();
   await until(()=>read().closed_at&&read().browser_pid===state.browser_pid);await until(async()=>!await portOpen(state.port));await until(async()=>!await portOpen(port));await until(()=>child.exitCode!==null);await until(()=>!alive(state.server_pid)&&!alive(state.browser_pid));assert.equal(child.exitCode,0);
   results.push({mode,sha256:state.sha256,listener_closed:true,supervisor_closed:true,browser_closed:true,fresh_cdp:true});
  }catch(e){
   const evidence={mode,error:String(e),errors,state,url:page?.url()};if(page){try{evidence.runtime=await page.evaluate(()=>({status:document.querySelector('#status')?.textContent,state:window.__modelViewerState,errors:window.__modelViewerTest?.errors}));await page.screenshot({path:path.join(out,'failed-'+mode+'.png')})}catch{}}
   fs.writeFileSync(path.join(out,'failed-'+mode+'.json'),JSON.stringify(evidence,null,2));throw e;
  }finally{
   if(browser)try{await browser.close()}catch{}
   if(state&&!read().closed_at)spawnSync('C:/Windows/System32/taskkill.exe',['/PID',String(state.browser_pid),'/F','/T'],{windowsHide:true});
  }
 }
 const report={sha256:meta.sha256,meshes:meta.meshes,triangles:meta.triangles,orbit:true,zoom:true,render_errors:[],results};fs.writeFileSync(path.join(out,'browser-validation.json'),JSON.stringify(report,null,2));console.log(JSON.stringify(report));
})().catch(e=>{console.error(e);process.exitCode=1});
