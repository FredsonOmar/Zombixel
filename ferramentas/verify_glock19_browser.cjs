/* Exercise the real VBS, own window, orbit/zoom, close and crash cleanup. */
const {chromium}=require('C:/Users/Freds/AppData/Local/hermes/hermes-agent/node_modules/playwright');
const fs=require('fs'),path=require('path'),assert=require('assert'),net=require('net');
const {spawn,spawnSync}=require('child_process');
const fabarm=process.argv.includes('--fabarm');
const hk416=process.argv.includes('--hk416');
const root=path.resolve(__dirname,'..'),out=path.join(root,hk416?'output/hk416-reference':fabarm?'output/fabarm-reference':'output/glock19-reference');
const delay=ms=>new Promise(r=>setTimeout(r,ms));
const read=()=>JSON.parse(fs.readFileSync(path.join(out,'review-session.json'),'utf8'));
async function until(fn,timeout=60000){const end=Date.now()+timeout;while(Date.now()<end){try{const v=await fn();if(v)return v}catch{}await delay(150)}throw Error('Timed out waiting for review state')}
async function portOpen(port){return new Promise(r=>{const s=net.connect({host:'127.0.0.1',port});s.on('connect',()=>{s.destroy();r(true)});s.on('error',()=>r(false))})}
(async()=>{
 const expected=JSON.parse(fs.readFileSync(path.join(root,hk416?'assets/weapons/hk416_a5.asset.json':fabarm?'assets/weapons/fabarm_stf12.asset.json':'assets/weapons/glock19_gen5.asset.json'),'utf8'));
 const results=[];
 for(const mode of ['close','crash']){
  const before=Date.now()/1000;
  const child=spawn('C:/Windows/System32/cscript.exe',['//nologo',path.join(root,hk416?'Abrir modelo HK416 A5.vbs':fabarm?'Abrir modelo Fabarm STF12.vbs':'Abrir modelo Glock 19.vbs')],{cwd:root,env:{...process.env,G19_REVIEW_QA:'1'},stdio:'ignore'});
  let browser,state;
  try{
   state=await until(()=>{const s=read();return s.opened_at>=before&&!s.closed_at&&s});
   const endpointFile=path.join(state.profile,'DevToolsActivePort');
   const port=await until(async()=>{if(!fs.existsSync(endpointFile))return false;const p=fs.readFileSync(endpointFile,'utf8').trim().split(/\r?\n/)[0];return await portOpen(Number(p))&&p});
   browser=await chromium.connectOverCDP('http://127.0.0.1:'+port);
   const page=await until(()=>browser.contexts().flatMap(c=>c.pages()).find(p=>p.url().includes('127.0.0.1:'+state.port)));
   const errors=[];page.on('pageerror',e=>errors.push(String(e)));page.on('console',m=>{if(m.type()==='error')errors.push(m.text())});
   await page.waitForFunction(()=>window.__modelViewerState?.loaded,null,{timeout:60000});
   assert.equal(await page.evaluate(()=>__modelViewerState.meshes),expected.meshes);
   assert.equal(state.sha256,expected.sha256);
   if(mode==='close'){
    await page.setViewportSize({width:1050,height:850});
    for(const [name,view] of [['hero','three-quarter'],['side','front'],['reverse','reverse'],['top','top']]){
     await page.evaluate(v=>__modelViewerTest.setView(v),view);await delay(350);
     await page.screenshot({path:path.join(out,'browser-'+name+'.png')});
    }
    await page.evaluate(()=>__modelViewerTest.setView('front'));
    const beforeOrbit=await page.evaluate(()=>__modelViewerTest.camera.position.toArray());
    await page.mouse.move(400,400);await page.mouse.down();await page.mouse.move(660,460,{steps:12});await page.mouse.up();await delay(400);
    assert.notDeepEqual(await page.evaluate(()=>__modelViewerTest.camera.position.toArray()),beforeOrbit);
    const d=await page.evaluate(()=>__modelViewerTest.camera.position.distanceTo(__modelViewerTest.controls.target));
    await page.mouse.wheel(0,-250);await delay(400);
    assert(await page.evaluate(()=>__modelViewerTest.camera.position.distanceTo(__modelViewerTest.controls.target))<d);
    const requests=await page.evaluate(async()=>({write:(await fetch('/asset.glb',{method:'POST'})).status,traversal:(await fetch('/not-allowed')).status}));
    assert.deepEqual(requests,{write:405,traversal:404});
    // Expected policy-probe HTTP errors are not rendering failures.
    const renderErrors=errors.filter(e=>!e.includes('405')&&!e.includes('404'));
    assert.deepEqual(renderErrors,[]);assert.deepEqual(await page.evaluate(()=>__modelViewerTest.errors),[]);
    await page.close();
   }else{
    const killed=spawnSync('C:/Windows/System32/taskkill.exe',['/PID',String(state.browser_pid),'/F','/T'],{encoding:'utf8'});
    assert.equal(killed.status,0,killed.stderr);
   }
   await until(()=>read().closed_at&&read().browser_pid===state.browser_pid);
   await until(async()=>!(await portOpen(state.port)));
   await until(async()=>!(await portOpen(Number(port))));
   await until(()=>child.exitCode!==null);
   results.push({mode,exit_reason:read().exit_reason,listener_closed:true,launcher_exit:child.exitCode,sha256:state.sha256});
  }finally{
   if(browser)try{await browser.close()}catch{}
   if(state&&!read().closed_at)spawnSync('C:/Windows/System32/taskkill.exe',['/PID',String(state.browser_pid),'/F','/T']);
  }
 }
 const report={model:expected.id,triangles:expected.triangles,meshes:expected.meshes,orbit:true,zoom:true,render_errors:[],results};
 fs.writeFileSync(path.join(out,'browser-validation.json'),JSON.stringify(report,null,2));console.log(JSON.stringify(report));
})().catch(e=>{console.error(e);process.exitCode=1});
