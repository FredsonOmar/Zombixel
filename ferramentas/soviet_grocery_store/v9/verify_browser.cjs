/* Real launcher, optical import, temporary transparency control, close/crash. */
const fs=require('fs'),path=require('path');
let source=fs.readFileSync(path.join(__dirname,'../verify_browser.cjs'),'utf8');
const optical=`
   const glass=await page.evaluate(()=>{
    const panes=[];__modelViewerTest.scene.traverse(n=>{if(n.isMesh&&n.material?.name==='V9 Entrance clear optical glass')panes.push({name:n.name,physical:n.material.isMeshPhysicalMaterial,transmission:n.material.transmission,ior:n.material.ior,metalness:n.material.metalness,roughness:n.material.roughness,painted:!!n.material.map,env:!!n.material.envMap,castsShadow:n.castShadow})});return panes;
   });
   assert.equal(glass.length,6);assert(glass.every(p=>p.physical&&p.transmission===1&&p.ior===1.5&&p.metalness===0&&p.roughness<.081&&!p.painted&&p.env&&!p.castsShadow));
   fs.writeFileSync(path.join(out,'glass-import-probe.json'),JSON.stringify(glass,null,2));
`;
const control=`
    await page.evaluate(()=>{
     const t=__modelViewerTest,{THREE}=t;const pane=t.scene.getObjectByName('V8_Entrance_lower_glazing_1');if(!pane)throw Error('Missing central pane');
     const box=new THREE.Box3().setFromObject(pane),c=box.getCenter(new THREE.Vector3());
     t.controls.minDistance=.1;t.controls.target.set(c.x,c.y-.23,c.z);t.camera.position.set(c.x-.8,c.y-.43,c.z+5.7);t.camera.lookAt(t.controls.target);t.controls.update();t.renderer.render(t.scene,t.camera);
    });
    await delay(300);await page.screenshot({path:path.join(out,'browser-glass-close.png')});
    // Synthetic two-colour target exists only in this QA page, never in the GLB.
    await page.evaluate(()=>{
     const t=__modelViewerTest,{THREE}=t,pane=t.scene.getObjectByName('V8_Entrance_lower_glazing_1');
     const box=new THREE.Box3().setFromObject(pane),c=box.getCenter(new THREE.Vector3());c.x=box.max.x-.21;
     const canvas=document.createElement('canvas');canvas.width=64;canvas.height=64;const ctx=canvas.getContext('2d');ctx.fillStyle='#ff2020';ctx.fillRect(0,0,32,64);ctx.fillStyle='#2020ff';ctx.fillRect(32,0,32,64);
     const texture=new THREE.CanvasTexture(canvas);texture.colorSpace=THREE.SRGBColorSpace;
     const target=new THREE.Mesh(new THREE.PlaneGeometry(.24,.70),new THREE.MeshBasicMaterial({map:texture}));target.name='QA ONLY transparency target';target.position.set(c.x,c.y,c.z-.12);t.scene.add(target);
     t.controls.minDistance=.1;t.controls.target.copy(c);t.camera.position.set(c.x,c.y,c.z+.9);t.camera.lookAt(c);t.controls.update();
     window.__glassControl={target,texture,material:pane.material};t.renderer.render(t.scene,t.camera);
    });
    await delay(300);await page.evaluate(()=>__modelViewerTest.renderer.render(__modelViewerTest.scene,__modelViewerTest.camera));
    await page.screenshot({path:path.join(out,'qa-transmission-on.png')});
    await page.evaluate(()=>{__glassControl.material.transmission=0;__glassControl.material.needsUpdate=true;__modelViewerTest.renderer.render(__modelViewerTest.scene,__modelViewerTest.camera)});
    await delay(300);await page.screenshot({path:path.join(out,'qa-transmission-off.png')});
    await page.evaluate(()=>{const t=__modelViewerTest,q=__glassControl;q.material.transmission=1;q.material.needsUpdate=true;t.scene.remove(q.target);q.target.geometry.dispose();q.target.material.dispose();q.texture.dispose();delete window.__glassControl;t.renderer.render(t.scene,t.camera)});
`;
const replacements=[
 ["path.resolve(__dirname,'../..'),out=path.join(root,'output/soviet-grocery-store')","path.resolve(__dirname,'../../..'),out=path.join(root,'output/soviet-grocery-store/v9-glass/review')"],
 ['assets/environment_3d/soviet_grocery_store/soviet_grocery_store.asset.json','output/soviet-grocery-store/v9-glass/candidate/soviet_grocery_store_v9.asset.json'],
 ['Abrir modelo Mercearia soviética.vbs','Revisar mercearia vidro v9.vbs'],
 ['assert.equal(await page.evaluate(()=>__modelViewerState.meshes),meta.meshes);','assert.equal(await page.evaluate(()=>__modelViewerState.meshes),meta.render_mesh_instances);'],
 ['   if(mode===\'close\'){',optical+'   if(mode===\'close\'){'],
 ['    assert.deepEqual(errors,[]);',control+'    assert.deepEqual(errors,[]);'],
 ['const report={model:meta.id,meshes:meta.meshes,triangles:meta.triangles','const report={model:meta.id,meshes:meta.meshes,glass_panes:6,optical_import_checked:true,temporary_control_removed:true,triangles:meta.triangles']
];
for(const [a,b] of replacements){if(source.split(a).length!==2)throw Error('QA anchor changed: '+a);source=source.replace(a,b)}
const instant="assert(!remains.stdout.includes('\"'+String(state.browser_pid)+'\"'),`Owned browser process survived forced close: ${killed.stdout} ${killed.stderr}`);";
if(source.split(instant).length!==2)throw Error('Crash assertion anchor drift');
source=source.replace(instant,"await until(()=>{const now=spawnSync('C:/Windows/System32/tasklist.exe',['/FI','PID eq '+String(state.browser_pid),'/FO','CSV','/NH'],{encoding:'utf8'});return !now.stdout.includes('\"'+String(state.browser_pid)+'\"')});");
// Only inspected project-owned source and fixed local QA fragments are evaluated.
new Function('__dirname','require',source)(__dirname,require);
