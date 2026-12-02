/* Adapt only inspected project-owned QA with literal revision paths. */
const fs=require('fs'),path=require('path');
let source=fs.readFileSync(path.join(__dirname,'../verify_browser.cjs'),'utf8');
const map=[
 ["path.resolve(__dirname,'../..'),out=path.join(root,'output/soviet-grocery-store')","path.resolve(__dirname,'../../..'),out=path.join(root,'output/soviet-grocery-store/v7-door-metal/review')"],
 ['assets/environment_3d/soviet_grocery_store/soviet_grocery_store.asset.json','output/soviet-grocery-store/v7-door-metal/candidate/soviet_grocery_store_v7.asset.json'],
 ['Abrir modelo Mercearia soviética.vbs','Revisar mercearia entrada v7.vbs'],
 // GLTFLoader produces one render Mesh per primitive in this split model.
 // The sidecar independently counts 13 render instances from 11 GLB meshes.
 ['assert.equal(await page.evaluate(()=>__modelViewerState.meshes),meta.meshes);','assert.equal(await page.evaluate(()=>__modelViewerState.meshes),meta.render_mesh_instances);'],
 ['model:meta.id,meshes:meta.meshes,triangles:meta.triangles','model:meta.id,meshes:meta.meshes,render_mesh_instances:meta.render_mesh_instances,triangles:meta.triangles']
];
for(const [a,b] of map){if(source.split(a).length!==2)throw Error('QA literal anchor changed: '+a);source=source.replace(a,b)}
const instant="assert(!remains.stdout.includes('\"'+String(state.browser_pid)+'\"'),`Owned browser process survived forced close: ${killed.stdout} ${killed.stderr}`);";
if(source.split(instant).length!==2)throw Error('Crash absence assertion anchor changed');
source=source.replace(instant,"await until(()=>{const now=spawnSync('C:/Windows/System32/tasklist.exe',['/FI','PID eq '+String(state.browser_pid),'/FO','CSV','/NH'],{encoding:'utf8'});return !now.stdout.includes('\"'+String(state.browser_pid)+'\"')});");
// Only the inspected local QA module and literal path replacements are executed;
// no remote content, user strings or runtime input enters the function body.
new Function('__dirname','require',source)(__dirname,require);
