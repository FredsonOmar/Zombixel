/* Standalone offline review acceptance, not gameplay validation. */
const {chromium}=require('C:/Users/Freds/AppData/Local/hermes/hermes-agent/node_modules/playwright');
const fs=require('fs'),path=require('path'),assert=require('assert');
const root=path.resolve(__dirname,'..'), out=path.join(root,'output/scar-reference');
(async()=>{
 const browser=await chromium.launch({headless:true,channel:'msedge',args:['--disable-gpu-sandbox']});
 try{
 const context=await browser.newContext({viewport:{width:850,height:950},deviceScaleFactor:1});
 await context.setOffline(true);
 const page=await context.newPage(); const errors=[];
 page.on('pageerror',e=>errors.push(String(e)));
 page.on('console',m=>{if(m.type()==='error')errors.push(m.text())});
 await page.goto('file:///'+path.join(root,'docs/main/previews/scar-animation-review.html').replaceAll('\\','/'));
 await page.waitForFunction(()=>window.__modelViewerState?.loaded,{},{timeout:60000});
 await page.evaluate(()=>{__weaponAnimation.pause();__weaponAnimation.seek(0)});
 const inventory=await page.evaluate(()=>({model:__modelViewerState,clips:__weaponAnimation.clips,errors:__modelViewerTest.errors}));
 const expected=JSON.parse(fs.readFileSync(path.join(root,'assets/weapons/scar_reference_animated.asset.json'),'utf8'));
 assert.equal(inventory.clips.length,7);assert.equal(inventory.model.meshes,expected.meshes);
 await page.screenshot({path:path.join(out,'browser-overview.png')});
 await page.locator('canvas').screenshot({path:path.join(out,'browser-hero.png')});
 const clipResults=[];
 for(const clip of inventory.clips){
  await page.locator(`[data-clip="${clip.name}"]`).click();
  const states=[];
  for(const f of [0,.15,.33,.6,1]){
   states.push(await page.evaluate(({name,time})=>{__weaponAnimation.play(name);__weaponAnimation.seek(time);const names=['WeaponMotion','MagazineModule','ChargingHandleModule','TriggerPivot','StockPivot','EjectedCasing'];return Object.fromEntries(names.map(n=>{const o=__weaponAnimation.getNode(n);return [n,{p:o.position.toArray(),q:o.quaternion.toArray(),s:o.scale.toArray()}]}));},{name:clip.name,time:clip.duration*f}));
  }
  assert.notEqual(JSON.stringify(states[0]),JSON.stringify(states[2]),clip.name+' has no movement');
  const delta=(a,b)=>Array.isArray(a)?Math.max(...a.map((v,i)=>delta(v,b[i]))):typeof a==='object'?Math.max(...Object.keys(a).map(k=>delta(a[k],b[k]))):Math.abs(a-b);
  assert(delta(states[0],states.at(-1))<1e-5,clip.name+' fails reset');
  clipResults.push({clip:clip.name,changed:true,reset:true});
 }
 await page.evaluate(()=>{__weaponAnimation.play('idle');__weaponAnimation.seek(0);__modelViewerTest.setView('front')});
 await page.locator('canvas').screenshot({path:path.join(out,'browser-side.png')});
 const before=await page.evaluate(()=>__modelViewerTest.camera.position.toArray());
 const canvas=page.locator('canvas');const box=await canvas.boundingBox();
 await page.mouse.move(box.x+box.width*.45,box.y+box.height*.5);await page.mouse.down();await page.mouse.move(box.x+box.width*.7,box.y+box.height*.55,{steps:12});await page.mouse.up();
 await page.waitForTimeout(350);
 const orbit=await page.evaluate(()=>__modelViewerTest.camera.position.toArray());assert.notDeepEqual(orbit,before);
 const distance=await page.evaluate(()=>__modelViewerTest.camera.position.distanceTo(__modelViewerTest.controls.target));
 await page.mouse.wheel(0,-240);await page.waitForTimeout(350);
 const zoom=await page.evaluate(()=>__modelViewerTest.camera.position.distanceTo(__modelViewerTest.controls.target));assert(zoom<distance);
 await page.evaluate(()=>__modelViewerTest.setView('three-quarter'));
 for(const [clip,time] of [['reload',1.3],['fold_stock',1.7],['fire',.20],['rack',.6]]){
  await page.evaluate(({clip,time})=>{__weaponAnimation.play(clip);__weaponAnimation.seek(time)},{clip,time});
  await canvas.screenshot({path:path.join(out,'browser-'+clip+'.png')});
 }
 await page.evaluate(()=>{__weaponAnimation.play('idle');__weaponAnimation.seek(0)});
 assert.deepEqual(errors,[]);assert.deepEqual(await page.evaluate(()=>__modelViewerTest.errors),[]);
 const report={offline:true,inventory,clipResults,orbit:true,zoom:true,errors};
 fs.writeFileSync(path.join(out,'browser-validation.json'),JSON.stringify(report,null,2));
 console.log(JSON.stringify(report));
 }finally{await browser.close()}
})().catch(e=>{console.error(e);process.exitCode=1});
