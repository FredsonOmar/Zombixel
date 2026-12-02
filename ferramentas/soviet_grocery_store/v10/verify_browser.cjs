/* Reuse optical/lifecycle QA and exercise both new glass-side controls. */
const fs=require('fs'),path=require('path');
let source=fs.readFileSync(path.join(__dirname,'../v9/verify_browser.cjs'),'utf8');
const views=`
    await page.click('button[data-view="glass-outside"]');await delay(300);
    await page.screenshot({path:path.join(out,'glass-outside.png')});
    const outside=await page.evaluate(()=>__modelViewerTest.camera.position.toArray());
    await page.click('button[data-view="glass-inside"]');await delay(300);
    await page.screenshot({path:path.join(out,'glass-inside.png')});
    const inside=await page.evaluate(()=>__modelViewerTest.camera.position.toArray());
    assert(inside[2]<outside[2]);
    const imported=await page.evaluate(()=>{
      const t=__modelViewerTest,p=t.scene.getObjectByName('V8_Entrance_left_vertical_pull'),f=t.scene.getObjectByName('V8_Entrance_leaf_raised_vertical_0');
      const a=new t.THREE.Box3().setFromObject(p),b=new t.THREE.Box3().setFromObject(f);
      return {pull:[a.min.toArray(),a.max.toArray()],frame:[b.min.toArray(),b.max.toArray()]};
    });
    assert(imported.pull[0][0]>=imported.frame[0][0]&&imported.pull[1][0]<=imported.frame[1][0]);
    fs.writeFileSync(path.join(out,'both-sides-and-mount.json'),JSON.stringify({outside,inside,imported},null,2));
    await page.click('button[data-view="glass-outside"]');await delay(200);
`;
const replacements=[
 ['output/soviet-grocery-store/v9-glass/review','output/soviet-grocery-store/v10-pull-metal/review'],
 ['output/soviet-grocery-store/v9-glass/candidate/soviet_grocery_store_v9.asset.json','output/soviet-grocery-store/v10-pull-metal/candidate/soviet_grocery_store_v10.asset.json'],
 ['Revisar mercearia vidro v9.vbs','Revisar mercearia puxador v10.vbs'],
 ['    // Synthetic two-colour target exists only in this QA page, never in the GLB.',views+'    // Synthetic two-colour target exists only in this QA page, never in the GLB.']
];
for(const [a,b] of replacements){if(source.split(a).length!==2)throw Error('QA anchor drift: '+a);source=source.replace(a,b)}
// Fixed inspected project QA and literal local adapters, not remote/user code.
new Function('__dirname','require',source)(__dirname,require);
