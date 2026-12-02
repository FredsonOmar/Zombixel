/* Inherited entry optical/mount QA plus every newly transparent window class. */
const fs=require('fs'),path=require('path');
let source=fs.readFileSync(path.join(__dirname,'../v10/verify_browser.cjs'),'utf8');
const maps=[
 ['output/soviet-grocery-store/v10-pull-metal/review','output/soviet-grocery-store/v11-all-glass/review'],
 ['output/soviet-grocery-store/v10-pull-metal/candidate/soviet_grocery_store_v10.asset.json','output/soviet-grocery-store/v11-all-glass/candidate/soviet_grocery_store_v11.asset.json'],
 ['Revisar mercearia puxador v10.vbs','Revisar mercearia todos vidros v11.vbs']
];
for(const [a,b] of maps){if(source.split(a).length!==2)throw Error('All-glass path anchor drift: '+a);source=source.replace(a,b)}
const allViews=`
    const classViews=[];
    for(const view of ['display-outside','display-inside','side-outside','side-inside']){
     await page.click('button[data-view="'+view+'"]');await delay(350);
     await page.screenshot({path:path.join(out,view+'.png')});
     classViews.push({view,camera:await page.evaluate(()=>__modelViewerTest.camera.position.toArray())});
    }
    fs.writeFileSync(path.join(out,'window-class-views.json'),JSON.stringify(classViews,null,2));
    for(const spec of [
     {id:'front-1',point:[.20,2.40,3.415],axis:2,sign:1},
     {id:'front-2',point:[2.35,2.40,3.415],axis:2,sign:1},
     {id:'front-3',point:[4.60,2.40,3.415],axis:2,sign:1},
     {id:'side',point:[-6.55,2.40,-1.50],axis:0,sign:-1}
    ]){
     await page.evaluate(spec=>{
      const t=__modelViewerTest,{THREE}=t,pane=t.scene.getObjectByName('V8_Entrance_lower_glazing_1');
      const box=new THREE.Box3().setFromObject(pane),offset=new THREE.Vector3(box.min.x+3.38,box.min.y-1.69,box.min.z-3.315),center=new THREE.Vector3(...spec.point).add(offset);
      const canvas=document.createElement('canvas');canvas.width=64;canvas.height=64;const ctx=canvas.getContext('2d');ctx.fillStyle='#ff2020';ctx.fillRect(0,0,32,64);ctx.fillStyle='#2020ff';ctx.fillRect(32,0,32,64);
      const texture=new THREE.CanvasTexture(canvas);texture.colorSpace=THREE.SRGBColorSpace;
      const target=new THREE.Mesh(new THREE.PlaneGeometry(.30,.70),new THREE.MeshBasicMaterial({map:texture,side:THREE.DoubleSide}));target.name='QA ONLY all-window optical target';target.position.copy(center);target.position.setComponent(spec.axis,center.getComponent(spec.axis)-spec.sign*.13);
      if(spec.axis===0)target.rotation.y=-Math.PI/2;
      t.scene.add(target);t.controls.minDistance=.1;t.controls.target.copy(center);t.camera.position.copy(center);t.camera.position.setComponent(spec.axis,center.getComponent(spec.axis)+spec.sign*.9);t.camera.lookAt(center);t.controls.update();
      window.__allGlassControl={target,texture,material:pane.material};t.renderer.render(t.scene,t.camera);
     },spec);
     await delay(300);await page.screenshot({path:path.join(out,'qa-'+spec.id+'-on.png')});
     await page.evaluate(()=>{__allGlassControl.material.transmission=0;__allGlassControl.material.needsUpdate=true;__modelViewerTest.renderer.render(__modelViewerTest.scene,__modelViewerTest.camera)});
     await delay(300);await page.screenshot({path:path.join(out,'qa-'+spec.id+'-off.png')});
     await page.evaluate(()=>{const t=__modelViewerTest,q=__allGlassControl;q.material.transmission=1;q.material.needsUpdate=true;t.scene.remove(q.target);q.target.geometry.dispose();q.target.material.dispose();q.texture.dispose();delete window.__allGlassControl;t.renderer.render(t.scene,t.camera)});
    }
`;
const injection=`
for(const [a,b] of [
 ['assert.equal(glass.length,6);','assert.equal(glass.length,7);'],
 ['castsShadow:n.castShadow','castsShadow:n.castShadow,triangles:n.geometry.index?n.geometry.index.count/3:n.geometry.attributes.position.count/3'],
 ['fs.writeFileSync(path.join(out,','assert.equal(glass.reduce((s,p)=>s+p.triangles,0),20);fs.writeFileSync(path.join(out,'],
 ['glass_panes:6','glass_sheets:10,glass_mesh_users:7'],
 ['    // Synthetic two-colour target exists only in this QA page, never in the GLB.',${JSON.stringify(allViews)}+'    // Synthetic two-colour target exists only in this QA page, never in the GLB.']
]){if(source.split(a).length!==2)throw Error('Optical inventory anchor drift: '+a);source=source.replace(a,b)}
`;
const anchor='const replacements=[';
if(source.split(anchor).length!==2)throw Error('Inherited adapter anchor drift');source=source.replace(anchor,injection+'\n'+anchor);
// Only inspected local QA and fixed literal adapters are evaluated.
new Function('__dirname','require',source)(__dirname,require);
