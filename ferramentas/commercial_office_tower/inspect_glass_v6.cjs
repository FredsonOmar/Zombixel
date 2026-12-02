/* First real-input load and paired optical controls for facade glass. */
const {chromium}=require('./qa_deps/node_modules/playwright');
const fs=require('fs'),path=require('path'),assert=require('assert'),net=require('net'),crypto=require('crypto');
const {spawn,spawnSync}=require('child_process');
const root=path.resolve(__dirname,'../..'),out=path.join(root,'output/commercial-office-tower/revision-06');
const target=path.join(out,process.argv[2]||'first-glass');fs.mkdirSync(target,{recursive:false});
const wait=ms=>new Promise(r=>setTimeout(r,ms));const digest=p=>crypto.createHash('sha256').update(fs.readFileSync(p)).digest('hex');
async function until(fn){const end=Date.now()+90000;while(Date.now()<end){const r=await fn();if(r)return r;await wait(120)}throw Error('Viewer timeout')}
const read=()=>JSON.parse(fs.readFileSync(path.join(out,'review-session.json'),'utf8'));
const portOpen=p=>new Promise(resolve=>{const s=net.connect({host:'127.0.0.1',port:p});s.on('connect',()=>{s.destroy();resolve(true)});s.on('error',()=>resolve(false))});
(async()=>{
 let browser,state,child;const before=Date.now()/1000;
 try{
  child=spawn('C:/Windows/System32/cscript.exe',['//nologo',path.join(out,'Revisar vidro da fachada.vbs')],{cwd:root,windowsHide:true,env:{...process.env,G19_REVIEW_QA:'1'},stdio:'ignore'});
  state=await until(()=>{try{const s=read();return s.opened_at>=before&&!s.closed_at&&s}catch{return false}});
  const ep=path.join(state.profile,'DevToolsActivePort');const port=await until(async()=>{if(!fs.existsSync(ep))return false;const p=Number(fs.readFileSync(ep,'utf8').split(/\r?\n/)[0]);return await portOpen(p)&&p});
  browser=await chromium.connectOverCDP('http://127.0.0.1:'+port);const page=await until(()=>browser.contexts().flatMap(c=>c.pages()).find(p=>p.url().includes('127.0.0.1:'+state.port)));
  const errors=[];page.on('pageerror',e=>errors.push(String(e)));page.on('console',m=>{if(m.type()==='error')errors.push(m.text())});
  await page.setViewportSize({width:1440,height:1000});await page.waitForFunction(()=>window.__modelViewerState?.loaded,null,{timeout:90000});
  const fit=await page.evaluate(()=>{const t=__modelViewerTest,b=t.renderer.domElement.getBoundingClientRect();return {width:b.width,height:b.height,viewport:[innerWidth,innerHeight],aspect:t.camera.aspect}});
  // Chromium CSS rectangles may have subpixel FLOAT drift under Windows DPI.
  assert.equal(Math.round(fit.width),fit.viewport[0]);assert.equal(Math.round(fit.height),fit.viewport[1]);assert.equal(fit.aspect,fit.viewport[0]/fit.viewport[1]);
  const selection=await page.evaluate(()=>{
   const t=__modelViewerTest;const all=[];t.model.traverse(n=>{if(n.isMesh)all.push({name:n.name,geometry:n.geometry.uuid,material:n.material.uuid})});
   window.__glassBaseline=all;return {glass:t.glassRecords.map(g=>g.node.name),meshCount:all.length};
  });assert(selection.glass.length>0);
  const captures={};
  for(const view of ['glass','corner']){
   await page.locator(`[data-view="${view}"]`).click();
   const camera=await page.evaluate(()=>({position:__modelViewerTest.camera.position.toArray(),quaternion:__modelViewerTest.camera.quaternion.toArray(),target:__modelViewerTest.controls.target.toArray()}));
   for(const mode of ['baseline','sheet','zero','hidden','sheet']){
    await page.evaluate(mode=>__modelViewerTest.setGlass(mode),mode);await wait(500);
    const current=await page.evaluate(()=>({position:__modelViewerTest.camera.position.toArray(),quaternion:__modelViewerTest.camera.quaternion.toArray(),target:__modelViewerTest.controls.target.toArray()}));assert.deepEqual(current,camera);
    const file=path.join(target,view+'-'+mode+'.png');
    if(fs.existsSync(file)){const temp=path.join(target,view+'-restored.png');await page.screenshot({path:temp});assert.equal(digest(temp),digest(file));}
    else{await page.screenshot({path:file});captures[view+'-'+mode]={path:file,sha256:digest(file)};}
   }
  }
  const preservation=await page.evaluate(()=>{
   const t=__modelViewerTest;const protectedBefore=window.__glassBaseline.filter(n=>!t.glassRecords.some(g=>g.node.name===n.name));const current=[];
   t.model.traverse(n=>{if(n.isMesh&&!t.glassRecords.some(g=>g.node===n))current.push({name:n.name,geometry:n.geometry.uuid,material:n.material.uuid})});
   const allGeometrySame=t.glassRecords.every(g=>window.__glassBaseline.find(n=>n.name===g.node.name).geometry===g.node.geometry.uuid);
   return {protectedBefore,current,allGeometrySame};
  });assert.deepEqual(preservation.current,preservation.protectedBefore);assert(preservation.allGeometrySame);
  assert.deepEqual(errors,[]);assert.deepEqual(await page.evaluate(()=>__modelViewerTest.errors),[]);
  await page.close();await until(()=>read().closed_at);await until(async()=>!await portOpen(state.port));await until(()=>child.exitCode!==null);assert.equal(child.exitCode,0);
  fs.writeFileSync(path.join(target,'report.json'),JSON.stringify({model_sha256:state.sha256,selection,captures,geometry_identity_preserved:true,other_material_identity_preserved:true,same_camera_per_pair:true,errors,listener_closed:true,shader_sha256:digest(path.join(__dirname,'facade_glass_v6.js')),runtime_sha256:digest(path.join(__dirname,'viewer_v6.js'))},null,2));console.log('OPTICAL_CONTROLS_OK',target);
 }finally{if(state&&!read().closed_at)spawnSync('C:/Windows/System32/taskkill.exe',['/PID',String(state.browser_pid),'/F','/T'],{windowsHide:true});if(browser)try{await browser.close()}catch{}}
})().catch(e=>{fs.writeFileSync(path.join(target,'failure.txt'),String(e.stack||e));console.error(e);process.exitCode=1});
