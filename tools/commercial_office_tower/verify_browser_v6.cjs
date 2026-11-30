/* Real launcher/browser acceptance; owns only its isolated Edge window. */
const {chromium}=require('./qa_deps/node_modules/playwright');
const fs=require('fs'),path=require('path'),assert=require('assert'),net=require('net');
const {spawn,spawnSync}=require('child_process');
const root=path.resolve(__dirname,'../..'),out=path.join(root,'output/commercial-office-tower/revision-06');
const receipt=path.join(out,process.argv[2]||'browser-qa-01');fs.mkdirSync(receipt,{recursive:false});
const wait=ms=>new Promise(r=>setTimeout(r,ms));
async function until(fn,ms=90000){const end=Date.now()+ms;while(Date.now()<end){let v=await fn();if(v)return v;await wait(120)}throw Error('Timeout waiting for owned viewer')}
const statePath=path.join(out,'review-session.json');const read=()=>JSON.parse(fs.readFileSync(statePath,'utf8'));
const portOpen=port=>new Promise(r=>{const s=net.connect({host:'127.0.0.1',port});s.on('connect',()=>{s.destroy();r(true)});s.on('error',()=>r(false))});
const pointer=JSON.parse(fs.readFileSync(path.join(__dirname,'current-v6.json'),'utf8'));
const meta=JSON.parse(fs.readFileSync(path.join(root,pointer.metadata),'utf8'));
const results=[];
(async()=>{
 for(const mode of ['close','crash','unchanged-reopen']){
  const before=Date.now()/1000;console.log('LAUNCH',mode);
  const child=spawn('C:/Windows/System32/cscript.exe',['//nologo',process.env.TOWER_V6_PRIMARY==='1'?path.join(root,'Abrir edificio comercial.vbs'):path.join(out,'Revisar vidro da fachada.vbs')],{cwd:root,windowsHide:true,env:{...process.env,G19_REVIEW_QA:'1'},stdio:'ignore'});
  let browser,state;
  try{
   state=await until(()=>{if(!fs.existsSync(statePath))return false;const s=read();return s.opened_at>=before&&!s.closed_at&&s});
   assert.equal(state.sha256,pointer.sha256);
   const endpoint=path.join(state.profile,'DevToolsActivePort');
   const port=await until(async()=>{if(!fs.existsSync(endpoint))return false;const p=Number(fs.readFileSync(endpoint,'utf8').trim().split(/\r?\n/)[0]);return await portOpen(p)&&p});
   browser=await chromium.connectOverCDP('http://127.0.0.1:'+port);
   const page=await until(()=>browser.contexts().flatMap(c=>c.pages()).find(p=>p.url().includes('127.0.0.1:'+state.port)));
   const errors=[];page.on('pageerror',e=>errors.push(String(e)));page.on('console',m=>{if(m.type()==='error')errors.push(m.text())});
   await page.waitForFunction(()=>window.__modelViewerState?.loaded,null,{timeout:90000});
   const initialCanvas=await page.evaluate(()=>{const b=__modelViewerTest.renderer.domElement.getBoundingClientRect();return {width:b.width,height:b.height,w:innerWidth,h:innerHeight}});assert.equal(Math.round(initialCanvas.width),initialCanvas.w);assert.equal(Math.round(initialCanvas.height),initialCanvas.h);
   assert.equal(await page.evaluate(()=>__modelViewerState.floors),10);assert.equal(await page.evaluate(()=>__modelViewerState.meshes),meta.nodes);
   const fits=await page.locator('header button,header select').evaluateAll(nodes=>nodes.every(n=>{const b=n.getBoundingClientRect();return b.left>=0&&b.right<=innerWidth&&b.top>=0&&b.bottom<=innerHeight}));assert(fits,'Controls clipped at actual launch size');
   if(mode==='close'){
    await page.setViewportSize({width:1440,height:1000});
    for(const view of ['overview','entrance','corner','material','glass','lobby','office','stairs','roof']){
     await page.locator(`[data-view="${view}"]`).click();await wait(300);
     assert.equal(await page.evaluate(()=>__modelViewerTest.mode),view);
     await page.screenshot({path:path.join(receipt,view+'.png')});
    }
    assert.equal(await page.evaluate(()=>__modelViewerTest.glassRecords.length),20);
    await page.locator('[data-view="glass"]').click();await wait(200);
    await page.locator('#glass-before').click();await wait(200);assert.equal(await page.evaluate(()=>__modelViewerTest.glassMode),'baseline');
    assert(await page.evaluate(()=>__modelViewerTest.glassRecords.every(g=>g.node.material===g.original)));
    await page.screenshot({path:path.join(receipt,'glass-before-button.png')});
    await page.locator('#glass-before').click();await wait(200);assert.equal(await page.evaluate(()=>__modelViewerTest.glassMode),'sheet');
    assert(await page.evaluate(()=>__modelViewerTest.glassRecords.every(g=>g.node.material===g.sheet&&g.sheet.userData.optical.transmission.value===.45)));
    await page.locator('[data-view="office"]').click();await wait(100);
    await page.locator('#glass-before').click();await page.locator('#glass-before').click();
    assert(await page.evaluate(()=>__modelViewerTest.glassRecords.every(g=>!g.node.visible)),'Glass compare revealed cutaway exterior');
    for(let cycle=0;cycle<2;cycle++)for(const preset of ['material','overview']){
     await page.locator(`[data-view="${preset}"]`).click();await wait(150);
     const shadow=await page.evaluate(()=>{const s=__modelViewerTest.scene.children.find(n=>n.isDirectionalLight&&n.castShadow);return {size:s.shadow.mapSize.x,normalBias:s.shadow.normalBias,left:s.shadow.camera.left}});
     assert.deepEqual(shadow,preset==='material'?{size:4096,normalBias:.0025,left:-3}:{size:2048,normalBias:.035,left:-43});
    }
    for(let i=0;i<10;i++){await page.selectOption('#floor',String(i));await wait(30);assert.equal(await page.locator('#floor').inputValue(),String(i));}
    // Actual exported geometry sampled independently of the generator. Finite samples, no certification.
    const geometry=await page.evaluate(()=>{
     const {THREE,model}=__modelViewerTest;model.updateMatrixWorld(true);const mesh=[];model.traverse(n=>{if(n.isMesh)mesh.push(n)});
     const ray=new THREE.Raycaster();let support=0,headroom=0,openings=0;const failures=[];
     function cast(origin,dir,far){ray.set(new THREE.Vector3(...origin),new THREE.Vector3(...dir));ray.near=.0001;ray.far=far;return ray.intersectObjects(mesh,false)}
     function supportAt(x,y,z,label){const hit=cast([x,z+.035,-y],[0,-1,0],.075);if(!hit.length||Math.abs(hit[0].point.y-z)>.006)failures.push('support '+label);support++}
     for(let f=0;f<10;f++){
      const base=f===0?0:6+(f-1)*3.6,h=f===0?6:3.6,n=f===0?20:12,run=4.5/n,rise=h/(2*n);
      for(let i=0;i<n;i++)for(const [x,y,z]of [[-10.45,5.45+(i+.5)*run,base+(i+1)*rise],[-7.55,9.95-(i+.5)*run,base+h/2+(i+1)*rise]]){
       supportAt(x,y,z,f+'/'+i);
       const hits=cast([x,z+.06,-y],[0,1,0],1.94);if(hits.length)failures.push('headroom '+f+'/'+i);headroom++;
      }
      for(const x of [-10.45,-9,-7.55])supportAt(x,10.65,base+h/2,'middle '+f);
      supportAt(-9,5.1,base,'landing '+f);
      if(cast([-9,base+1.25,-3.1],[0,0,-1],2.0).length)failures.push('door aperture '+f);openings++;
      if(cast([7.8,base+1.25,-5.8],[0,0,-1],1.4).length)failures.push('service aperture '+f);openings++;
      for(const sx of [-1,1])for(const sy of [-1,1]){
       supportAt(sx*12.6,sy*10.5,base,'corner side '+f);
       supportAt(sx*10.5,sy*12.6,base,'corner front '+f);
      }
     }
     supportAt(-7.55,5.30,38.4,'roof arrival');supportAt(-9,5.10,38.4,'roof landing');
     for(const sx of [-1,1])for(const sy of [-1,1]){
      supportAt(sx*12.6,sy*10.5,38.4,'corner roof side');supportAt(sx*10.5,sy*12.6,38.4,'corner roof front');
     }
     for(const x of [-4,-2,0,2,4])if(cast([x,3.7,13.15],[0,-1,0],.85).length)failures.push('canopy remains '+x);
     const blocker=new THREE.Mesh(new THREE.BoxGeometry(2.2,2.5,.12),new THREE.MeshBasicMaterial({side:THREE.DoubleSide}));
     blocker.position.set(-9,7.25,-4);blocker.updateMatrixWorld(true);mesh.push(blocker);
     const blockedDoorDetected=cast([-9,7.25,-3.1],[0,0,-1],2).length>0;mesh.pop();blocker.geometry.dispose();blocker.material.dispose();
     const missing=mesh.findIndex(m=>m.name==='Floor_01_Concrete');const removed=mesh.splice(missing,1)[0];
     const missingStairDetected=cast([-10.45,6.185,-5.6375],[0,-1,0],.075).length===0;mesh.splice(missing,0,removed);
     return {support,headroom,openings,failures,negative_controls:{blockedDoorDetected,missingStairDetected}};
    });
    fs.writeFileSync(path.join(receipt,'geometry-samples.json'),JSON.stringify(geometry,null,2));assert.deepEqual(geometry.failures,[]);assert(Object.values(geometry.negative_controls).every(Boolean));
    await page.locator('[data-view="overview"]').click();await wait(150);
    const pos=await page.evaluate(()=>__modelViewerTest.camera.position.toArray());
    await page.mouse.move(780,470);await page.mouse.down();await page.mouse.move(980,560,{steps:12});await page.mouse.up();await wait(150);
    assert.notDeepEqual(await page.evaluate(()=>__modelViewerTest.camera.position.toArray()),pos);
    const distance=await page.evaluate(()=>__modelViewerTest.camera.position.distanceTo(__modelViewerTest.controls.target));
    await page.mouse.wheel(0,-200);await wait(150);assert(await page.evaluate(()=>__modelViewerTest.camera.position.distanceTo(__modelViewerTest.controls.target))<distance);
    await page.locator('[data-view="lobby"]').click();await page.locator('#fly').click();
    const start=await page.evaluate(()=>__modelViewerTest.camera.position.toArray());await page.keyboard.down('KeyW');await wait(250);await page.keyboard.up('KeyW');
    assert.notDeepEqual(await page.evaluate(()=>__modelViewerTest.camera.position.toArray()),start);assert.deepEqual(await page.evaluate(()=>__modelViewerTest.keys),[]);
    await page.keyboard.press('Escape');assert.equal(await page.evaluate(()=>__modelViewerTest.fly),false);
    assert.deepEqual(errors,[]);assert.deepEqual(await page.evaluate(()=>__modelViewerTest.errors),[]);
    results.push({geometry,orbit:true,zoom:true,freefly:true,selectable_floor_count:10,views:9});
   }
   if(mode==='crash'){
    const killed=spawnSync('C:/Windows/System32/taskkill.exe',['/PID',String(state.browser_pid),'/F','/T'],{windowsHide:true});assert.equal(killed.status,0);
   }else await page.close();
   await until(()=>read().closed_at&&read().browser_pid===state.browser_pid);
   await until(async()=>!await portOpen(state.port));await until(async()=>!await portOpen(port));await until(()=>child.exitCode!==null);assert.equal(child.exitCode,0);
   results.push({mode,sha256:state.sha256,listener_closed:true,launcher_exit:child.exitCode,server_pid:state.server_pid,browser_pid:state.browser_pid});
  }finally{
   if(state&&(!read().closed_at||read().browser_pid!==state.browser_pid))spawnSync('C:/Windows/System32/taskkill.exe',['/PID',String(state.browser_pid),'/F','/T'],{windowsHide:true});
   if(browser)try{await browser.close()}catch{}
  }
 }
 const report={sha256:pointer.sha256,results};fs.writeFileSync(path.join(receipt,'report.json'),JSON.stringify(report,null,2));console.log(JSON.stringify(report));
})().catch(e=>{fs.writeFileSync(path.join(receipt,'failure.txt'),String(e.stack||e));console.error(e);process.exitCode=1});
