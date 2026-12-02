/* First close: exact candidate versus exact retained04, same renderer/camera/light. */
const {chromium}=require('./qa_deps/node_modules/playwright');
const fs=require('fs'),path=require('path'),assert=require('assert'),net=require('net'),crypto=require('crypto');
const {spawn,spawnSync}=require('child_process');
const root=path.resolve(__dirname,'../..'),out=path.join(root,'output/commercial-office-tower/revision-05');
const target=path.join(out,process.argv[2]||'first-close');fs.mkdirSync(target,{recursive:false});
const sleep=ms=>new Promise(r=>setTimeout(r,ms));
async function until(fn){const end=Date.now()+90000;while(Date.now()<end){const x=await fn();if(x)return x;await sleep(120)}throw Error('Viewer timeout')}
const read=()=>JSON.parse(fs.readFileSync(path.join(out,'review-session.json'),'utf8'));
const opened=port=>new Promise(resolve=>{const c=net.connect({host:'127.0.0.1',port});c.on('connect',()=>{c.destroy();resolve(true)});c.on('error',()=>resolve(false))});
const digest=b=>crypto.createHash('sha256').update(b).digest('hex');
(async()=>{
 const before=Date.now()/1000;let browser,state,child;
 try{
  child=spawn('C:/Windows/System32/cscript.exe',['//nologo',path.join(out,'Revisar contatos dos frisos.vbs')],{cwd:root,windowsHide:true,env:{...process.env,G19_REVIEW_QA:'1'},stdio:'ignore'});
  state=await until(()=>{try{const s=read();return s.opened_at>=before&&!s.closed_at&&s}catch{return false}});
  const ep=path.join(state.profile,'DevToolsActivePort');const port=await until(async()=>{if(!fs.existsSync(ep))return false;const p=Number(fs.readFileSync(ep,'utf8').split(/\r?\n/)[0]);return await opened(p)&&p});
  browser=await chromium.connectOverCDP('http://127.0.0.1:'+port);
  const page=await until(()=>browser.contexts().flatMap(c=>c.pages()).find(p=>p.url().includes('127.0.0.1:'+state.port)));
  const errors=[];page.on('pageerror',e=>errors.push(String(e)));page.on('console',m=>{if(m.type()==='error')errors.push(m.text())});
  await page.setViewportSize({width:1440,height:1000});await page.waitForFunction(()=>window.__modelViewerState?.loaded);
  const candidate=await page.evaluate(()=>__modelViewerState.sha256);assert.equal(candidate,state.sha256);
  await page.locator('[data-view="material"]').click();await sleep(500);
  const afterCamera=await page.evaluate(()=>({position:__modelViewerTest.camera.position.toArray(),quaternion:__modelViewerTest.camera.quaternion.toArray(),target:__modelViewerTest.controls.target.toArray()}));
  await page.screenshot({path:path.join(target,'after.png')});
  const oldPath=path.join(root,'assets/environment_3d/commercial_office_tower/edificio_comercial_10_acabamento04.glb');const old=fs.readFileSync(oldPath);
  assert.equal(digest(old),'9bedbb5efc380fb67a1aa74ae611f4b4dc693136cdea5ee629e4e06e4b5cd2fa');
  let served=0;await page.route('**/asset.glb',route=>{served++;return route.fulfill({status:200,contentType:'model/gltf-binary',body:old})});
  await page.reload();await page.waitForFunction(()=>window.__modelViewerState?.loaded);await page.locator('[data-view="material"]').click();await sleep(500);
  const beforeCamera=await page.evaluate(()=>({position:__modelViewerTest.camera.position.toArray(),quaternion:__modelViewerTest.camera.quaternion.toArray(),target:__modelViewerTest.controls.target.toArray()}));
  assert.equal(served,1);assert.deepEqual(beforeCamera,afterCamera);await page.screenshot({path:path.join(target,'before.png')});
  const shadowDiagnostic=await page.evaluate(()=>{
   const t=__modelViewerTest;const sun=t.scene.children.find(n=>n.isDirectionalLight&&n.castShadow);if(!sun)throw Error('No shadow light');
   const original={resolution:sun.shadow.mapSize.toArray(),normalBias:sun.shadow.normalBias,bias:sun.shadow.bias,left:sun.shadow.camera.left,right:sun.shadow.camera.right};
   sun.shadow.map?.dispose();sun.shadow.map=null;sun.shadow.mapSize.set(4096,4096);sun.shadow.normalBias=.0025;sun.shadow.bias=-.00002;
   sun.shadow.camera.left=-3;sun.shadow.camera.right=3;sun.shadow.camera.top=3;sun.shadow.camera.bottom=-3;sun.shadow.camera.updateProjectionMatrix();sun.shadow.needsUpdate=true;t.renderer.render(t.scene,t.camera);
   return {source_model:'retained04',original,trial:{resolution:sun.shadow.mapSize.toArray(),normalBias:sun.shadow.normalBias,bias:sun.shadow.bias,left:sun.shadow.camera.left,right:sun.shadow.camera.right}};
  });
  await sleep(500);await page.screenshot({path:path.join(target,'shadow-after.png')});
  fs.writeFileSync(path.join(target,'shadow-diagnostic.json'),JSON.stringify(shadowDiagnostic,null,2));

  assert.deepEqual(errors,[]);assert.deepEqual(await page.evaluate(()=>__modelViewerTest.errors),[]);
  await page.close();await until(()=>read().closed_at);await until(async()=>!await opened(state.port));await until(()=>child.exitCode!==null);assert.equal(child.exitCode,0);
  fs.writeFileSync(path.join(target,'report.json'),JSON.stringify({candidate_sha256:candidate,baseline_sha256:digest(old),baseline_route_served:served,same_camera:true,lighting_runtime_sha256:digest(fs.readFileSync(path.join(__dirname,'viewer_v5.js'))),camera:afterCamera,errors,listener_closed:true,capture_hashes:{before:digest(fs.readFileSync(path.join(target,'before.png'))),after:digest(fs.readFileSync(path.join(target,'after.png')))}},null,2));
  console.log('PAIRED_CLOSE_OK',target);
 }finally{if(state&&!read().closed_at)spawnSync('C:/Windows/System32/taskkill.exe',['/PID',String(state.browser_pid),'/F','/T'],{windowsHide:true});if(browser)try{await browser.close()}catch{}}
})().catch(e=>{fs.writeFileSync(path.join(target,'failure.txt'),String(e.stack||e));console.error(e);process.exitCode=1});
