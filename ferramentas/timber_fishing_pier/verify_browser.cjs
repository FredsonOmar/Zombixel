/* Actual pier launcher; own browser only. Never delete or switch profiles. */
const {chromium}=require('C:/Users/Freds/AppData/Local/hermes/hermes-agent/node_modules/playwright');
const fs=require('fs'),path=require('path'),assert=require('assert'),net=require('net');
const {spawn,spawnSync}=require('child_process');
const root=path.resolve(__dirname,'../..'),out=path.join(root,'output/timber-fishing-pier');
const pause=ms=>new Promise(r=>setTimeout(r,ms));
async function until(fn,ms=60000){const end=Date.now()+ms;while(Date.now()<end){const result=await fn();if(result)return result;await pause(200)}throw Error('Pier acceptance timeout')}
function snapshot(file){try{const s=fs.statSync(file);return{text:fs.readFileSync(file,'utf8'),mtime:s.mtimeMs,ctime:s.ctimeMs,ino:s.ino}}catch(e){if(e.code==='ENOENT')return null;throw e}}
function fresh(before,after){if(!after||JSON.stringify(before)===JSON.stringify(after))return false;const lines=after.text.trim().split(/\r?\n/),port=Number(lines[0]);return Number.isInteger(port)&&port>0&&port<65536&&/^\/devtools\/browser\/.+/.test(lines[1]||'')&&port}
async function portOpen(port){return new Promise(r=>{const socket=net.connect({host:'127.0.0.1',port});socket.on('connect',()=>{socket.destroy();r(true)});socket.on('error',()=>r(false))})}
function alive(pid){return spawnSync('powershell.exe',['-NoProfile','-Command',`if(Get-Process -Id ${Number(pid)} -ErrorAction SilentlyContinue){exit 0}else{exit 1}`],{windowsHide:true}).status===0}
function read(){return JSON.parse(fs.readFileSync(path.join(out,'review-session.json'),'utf8'))}
const prior={text:'1234\n/devtools/browser/old',mtime:1,ctime:1,ino:1};
assert.equal(fresh(prior,prior),false);assert.equal(fresh(null,null),false);assert.equal(fresh(prior,{text:'1234',mtime:2}),false);assert.equal(fresh(prior,{text:'4321\n/devtools/browser/new',mtime:2}),4321);
(async()=>{
 const model=path.join(root,'assets/environment_3d/timber_fishing_pier/pier_madeira.glb'),meta=JSON.parse(fs.readFileSync(model.replace('.glb','.asset.json'),'utf8')),baseline=fs.statSync(model),results=[];
 for(const mode of ['close','crash','unchanged-reopen']){
  const endpointFile=path.join(out,'browser-profile/DevToolsActivePort'),before=snapshot(endpointFile),started=Date.now()/1000;
  const child=spawn('C:/Windows/System32/cscript.exe',['//nologo',path.join(root,'Abrir modelo Pier de madeira.vbs')],{cwd:root,windowsHide:true,env:{...process.env,G19_REVIEW_QA:'1'},stdio:'ignore'});
  let state,browser,page;const errors=[];
  try{
   state=await until(()=>{try{const s=read();return s.opened_at>=started&&!s.closed_at&&s}catch(e){if(e.code==='ENOENT'||e instanceof SyntaxError)return false;throw e}});
   const port=await until(async()=>{const p=fresh(before,snapshot(endpointFile));return p&&await portOpen(p)&&p});
   browser=await chromium.connectOverCDP('http://127.0.0.1:'+port);
   page=await until(()=>browser.contexts().flatMap(c=>c.pages()).find(p=>p.url().includes('127.0.0.1:'+state.port)));
   page.on('pageerror',e=>errors.push(String(e)));page.on('console',m=>{if(m.type()==='error')errors.push(m.text())});
   await page.route('**/*',route=>{const host=new URL(route.request().url()).hostname;return host==='127.0.0.1'?route.continue():route.abort()});
   await page.waitForFunction(()=>window.__modelViewerState?.loaded,null,{timeout:60000});
   assert.equal(state.sha256,meta.sha256);assert.equal(await page.evaluate(()=>__modelViewerState.meshes),meta.meshes);
   if(mode==='close'){
    await page.setViewportSize({width:1200,height:820});
    for(const view of ['three-quarter','front','reverse','top']){
     await page.locator('button[data-view="'+(view==='three-quarter'?'reset':view)+'"]').click();await pause(700);
     const framing=await page.evaluate(()=>{const t=window.__modelViewerTest,c=t.camera,V=c.position.constructor;let count=0,bad=0;c.updateMatrixWorld(true);t.scene.updateMatrixWorld(true);t.scene.traverse(n=>{if(!n.isMesh||!n.name)return;const a=n.geometry.attributes.position;if(!a)return;for(let i=0;i<a.count;i++){const p=new V(a.getX(i),a.getY(i),a.getZ(i));n.localToWorld(p);p.project(c);count++;if(Math.abs(p.x)>1.001||Math.abs(p.y)>1.001||Math.abs(p.z)>1.001)bad++}});return{count,bad}});
     assert(framing.count>0);assert.equal(framing.bad,0,JSON.stringify(framing));await page.screenshot({path:path.join(out,'browser-'+view+'.png')});
    }
    await page.locator('button[data-view="front"]').click();await pause(400);
    const position=await page.evaluate(()=>__modelViewerTest.camera.position.toArray());await page.mouse.move(400,400);await page.mouse.down();await page.mouse.move(650,460,{steps:12});await page.mouse.up();await pause(400);assert.notDeepEqual(await page.evaluate(()=>__modelViewerTest.camera.position.toArray()),position);
    const distance=await page.evaluate(()=>__modelViewerTest.camera.position.distanceTo(__modelViewerTest.controls.target));await page.mouse.wheel(0,-250);await pause(400);assert(await page.evaluate(()=>__modelViewerTest.camera.position.distanceTo(__modelViewerTest.controls.target))<distance);
   }
   assert.deepEqual(errors,[]);assert.deepEqual(await page.evaluate(()=>__modelViewerTest.errors),[]);
   if(mode==='crash')assert.equal(spawnSync('C:/Windows/System32/taskkill.exe',['/PID',String(state.browser_pid),'/F','/T'],{windowsHide:true}).status,0);else await page.close();
   await until(()=>read().closed_at&&read().browser_pid===state.browser_pid);await until(async()=>!await portOpen(state.port));await until(async()=>!await portOpen(port));await until(()=>child.exitCode!==null);await until(()=>!alive(state.server_pid)&&!alive(state.browser_pid));assert.equal(child.exitCode,0);
   assert.equal(fs.statSync(model).mtimeMs,baseline.mtimeMs);results.push({mode,sha256:state.sha256,listener_closed:true,supervisor_closed:true,browser_closed:true,fresh_cdp:true,model_unchanged:true});
  }catch(e){
   const evidence={mode,error:String(e),errors,state,url:page?.url()};if(page)try{evidence.runtime=await page.evaluate(()=>({status:document.querySelector('#status')?.textContent,state:window.__modelViewerState,errors:window.__modelViewerTest?.errors}));await page.screenshot({path:path.join(out,'failed-'+mode+'.png')})}catch{}
   fs.writeFileSync(path.join(out,'failed-'+mode+'.json'),JSON.stringify(evidence,null,2));throw e;
  }finally{if(browser)try{await browser.close()}catch{};if(state&&!read().closed_at)spawnSync('C:/Windows/System32/taskkill.exe',['/PID',String(state.browser_pid),'/F','/T'],{windowsHide:true})}
 }
 const report={sha256:meta.sha256,meshes:meta.meshes,triangles:meta.triangles,orbit:true,zoom:true,render_errors:[],results};fs.writeFileSync(path.join(out,'browser-validation.json'),JSON.stringify(report,null,2));console.log(JSON.stringify(report));
})().catch(e=>{console.error(e);process.exitCode=1});
