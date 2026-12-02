/* Reuse inspected prior acceptance, with new canonical model and actual buttons. */
const fs=require('fs'),path=require('path');
let source=fs.readFileSync(path.join(__dirname,'../industrial_gantry_crane/verify_browser.cjs'),'utf8');
const mappings=[['output/industrial-gantry-crane','output/arched-metal-shelter'],['assets/environment_3d/industrial_gantry_crane/guindaste_portico.asset.json','assets/environment_3d/arched_metal_shelter/abrigo_metalico_curvo.asset.json'],['Abrir modelo Guindaste portico.vbs','Abrir modelo Abrigo metalico curvo.vbs'],['Gantry acceptance timeout','Curved shelter acceptance timeout']];
for(const [from,to] of mappings){if(!source.includes(from))throw Error('Acceptance helper changed: '+from);source=source.split(from).join(to)}
const old="await page.evaluate(v=>__modelViewerTest.setView(v),view);await wait(350);await page.screenshot";
const replacement=`await page.locator('button[data-view="'+(view==='three-quarter'?'reset':view)+'"]').click();await wait(700);
const framing=await page.evaluate(()=>{const test=window.__modelViewerTest,cam=test.camera;const Vector=cam.position.constructor;let count=0,max=0,bad=0;test.scene.updateMatrixWorld(true);cam.updateMatrixWorld(true);test.scene.traverse(n=>{if(!n.isMesh||!n.name)return;const a=n.geometry.attributes.position;if(!a)return;for(let i=0;i<a.count;i++){const p=new Vector(a.getX(i),a.getY(i),a.getZ(i));n.localToWorld(p);p.project(cam);count++;max=Math.max(max,Math.abs(p.x),Math.abs(p.y));if(Math.abs(p.x)>1.001||Math.abs(p.y)>1.001||p.z< -1||p.z>1)bad++}});return{count,max,bad}});assert(framing.count>0);assert.equal(framing.bad,0,JSON.stringify(framing));await page.screenshot`;
if(!source.includes(old))throw Error('View API helper changed');source=source.replace(old,replacement);
// Trusted local executable test source only; all substitutions above are fixed
// literals. No page content, secret, arbitrary path or user text is evaluated.
new Function('require','__dirname',source)(require,__dirname);
